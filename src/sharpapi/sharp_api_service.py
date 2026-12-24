import json
import time
import warnings

import requests

from ._version import __version__
from .dto.job_description_parameters import JobDescriptionParameters
from .dto.sharp_api_job import SharpApiJob
from .dto.sharp_api_subscription_info import SharpApiSubscriptionInfo
from .enums.sharp_api_job_status_enum import SharpApiJobStatusEnum
from .enums.sharp_api_job_type_enum import SharpApiJobTypeEnum
from .exceptions import BankStatementResultExpiredError, SharpApiError, TranslatedFileDownloadError

SUNSET_DATE = '2027-06-16'

# Document translation and bank statement parsing can take 10+ minutes.
LONG_RUNNING_JOB_TYPES = (
    SharpApiJobTypeEnum.CONTENT_TRANSLATE_DOCUMENT['value'],
    SharpApiJobTypeEnum.FINANCE_PARSE_BANK_STATEMENT['value'],
)


class SharpApiService:
    def __init__(self, api_key, api_base_url='https://sharpapi.com/api/v1', user_agent=f'SharpAPIPythonClient/{__version__}', request_timeout=30):
        if not api_key:
            raise ValueError('API key is required.')
        self.api_key = api_key
        self.api_base_url = api_base_url
        self.user_agent = user_agent
        self.request_timeout = request_timeout  # seconds, for each HTTP request
        self.api_job_status_polling_interval = 10  # seconds
        self.use_custom_interval = False
        self.api_job_status_polling_wait = 180  # seconds
        self.long_job_polling_wait = 900  # seconds, for document translation and bank statements

    def get_headers(self):
        return {
            'Authorization': f'Bearer {self.api_key}',
            'Accept': 'application/json',
            'User-Agent': self.user_agent,
        }

    def make_request(self, method, url, data=None, file_path=None):
        full_url = f'{self.api_base_url}{url}'
        headers = self.get_headers()

        if method == 'POST':
            if file_path:
                with open(file_path, 'rb') as file:
                    response = requests.post(full_url, headers=headers, data=data, files={'file': file}, timeout=self.request_timeout)
            else:
                response = requests.post(full_url, headers=headers, json=data, timeout=self.request_timeout)
        else:
            response = requests.get(full_url, headers=headers, params=data, timeout=self.request_timeout)

        self._raise_for_status(response)
        return response.json()

    @staticmethod
    def _raise_for_status(response):
        try:
            response.raise_for_status()
        except requests.HTTPError as error:
            raise SharpApiError.from_http_error(error) from error

    def parse_status_url(self, response):
        return response.get('status_url')

    def fetch_results(self, status_url, max_wait=None):
        """Poll the job until it finishes or the wait runs out.

        A failed or still-running job is returned, not raised: check ``job.get_status()``.
        ``max_wait`` defaults to ``api_job_status_polling_wait`` (180 s), or to
        ``long_job_polling_wait`` (900 s) for document translation and bank statements.
        """
        waiting_time = 0

        while True:
            response = requests.get(status_url, headers=self.get_headers(), timeout=self.request_timeout)
            self._raise_for_status(response)
            response_data = response.json()
            job_status = response_data['data']['attributes']

            if job_status['status'] in [SharpApiJobStatusEnum.SUCCESS.value, SharpApiJobStatusEnum.FAILED.value]:
                break

            retry_after = int(response.headers.get('Retry-After', self.api_job_status_polling_interval))
            if self.use_custom_interval:
                retry_after = self.api_job_status_polling_interval

            wait_limit = max_wait
            if wait_limit is None:
                wait_limit = self.long_job_polling_wait if job_status.get('type') in LONG_RUNNING_JOB_TYPES else self.api_job_status_polling_wait

            waiting_time += retry_after
            if waiting_time >= wait_limit:
                break

            time.sleep(retry_after)

        data = response_data['data']
        job = SharpApiJob(
            id=data['id'],
            type=data['attributes']['type'],
            status=data['attributes']['status'],
            result=data['attributes'].get('result') or None
        )

        if job.get_type() == SharpApiJobTypeEnum.FINANCE_PARSE_BANK_STATEMENT['value'] and job.get_status() == SharpApiJobStatusEnum.SUCCESS.value:
            result = job.get_result_dict()
            if isinstance(result, dict) and result.get('expired') is True:
                raise BankStatementResultExpiredError(job)

        return job

    @staticmethod
    def _warn_deprecated(method_name, endpoint_url):
        warnings.warn(
            f'{method_name}() is deprecated: the SharpAPI {endpoint_url} endpoint stops working on {SUNSET_DATE}.',
            DeprecationWarning,
            stacklevel=3,
        )

    @staticmethod
    def _glossary_pairs(glossary):
        """Accept a {source: target} dict or a list of {"source", "target"} dicts or (source, target) pairs."""
        if isinstance(glossary, dict):
            return [{'source': source, 'target': target} for source, target in glossary.items()]
        return [pair if isinstance(pair, dict) else {'source': pair[0], 'target': pair[1]} for pair in glossary]

    def ping(self):
        response = self.make_request('GET', '/ping')
        return response

    def quota(self):
        response = self.make_request('GET', '/quota')
        if 'timestamp' not in response:
            return None
        return SharpApiSubscriptionInfo(response)

    # Include all API methods here, following the structure:

    def parse_resume(self, file_path, language=None):
        data = {}
        if language:
            data['language'] = language
        response = self.make_request('POST', SharpApiJobTypeEnum.HR_PARSE_RESUME['url'], data, file_path)
        return self.parse_status_url(response)

    def generate_job_description(self, job_description_parameters):
        data = job_description_parameters.to_dict()
        response = self.make_request('POST', SharpApiJobTypeEnum.HR_JOB_DESCRIPTION['url'], data)
        return self.parse_status_url(response)

    def related_skills(self, skill_name, language=None, max_quantity=None):
        data = {'content': skill_name}
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        response = self.make_request('POST', SharpApiJobTypeEnum.HR_RELATED_SKILLS['url'], data)
        return self.parse_status_url(response)

    def related_job_positions(self, job_position_name, language=None, max_quantity=None):
        data = {'content': job_position_name}
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        response = self.make_request('POST', SharpApiJobTypeEnum.HR_RELATED_JOB_POSITIONS['url'], data)
        return self.parse_status_url(response)

    def product_review_sentiment(self, review):
        data = {'content': review}
        response = self.make_request('POST', SharpApiJobTypeEnum.ECOMMERCE_REVIEW_SENTIMENT['url'], data)
        return self.parse_status_url(response)

    def product_categories(self, product_name, language=None, max_quantity=None, voice_tone=None, context=None):
        data = {'content': product_name}
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.ECOMMERCE_PRODUCT_CATEGORIES['url'], data)
        return self.parse_status_url(response)

    def generate_product_intro(self, product_data, language=None, max_length=None, voice_tone=None):
        self._warn_deprecated('generate_product_intro', SharpApiJobTypeEnum.ECOMMERCE_PRODUCT_INTRO['url'])
        data = {'content': product_data}
        if language:
            data['language'] = language
        if max_length:
            data['max_length'] = max_length
        if voice_tone:
            data['voice_tone'] = voice_tone
        response = self.make_request('POST', SharpApiJobTypeEnum.ECOMMERCE_PRODUCT_INTRO['url'], data)
        return self.parse_status_url(response)

    def generate_thank_you_email(self, product_name, language=None, max_length=None, voice_tone=None, context=None):
        self._warn_deprecated('generate_thank_you_email', SharpApiJobTypeEnum.ECOMMERCE_THANK_YOU_EMAIL['url'])
        data = {'content': product_name}
        if language:
            data['language'] = language
        if max_length:
            data['max_length'] = max_length
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.ECOMMERCE_THANK_YOU_EMAIL['url'], data)
        return self.parse_status_url(response)

    def detect_phones(self, text):
        self._warn_deprecated('detect_phones', SharpApiJobTypeEnum.CONTENT_DETECT_PHONES['url'])
        data = {'content': text}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_DETECT_PHONES['url'], data)
        return self.parse_status_url(response)

    def detect_emails(self, text):
        self._warn_deprecated('detect_emails', SharpApiJobTypeEnum.CONTENT_DETECT_EMAILS['url'])
        data = {'content': text}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_DETECT_EMAILS['url'], data)
        return self.parse_status_url(response)

    def detect_spam(self, text):
        data = {'content': text}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_DETECT_SPAM['url'], data)
        return self.parse_status_url(response)

    def summarize_text(self, text, language=None, max_length=None, voice_tone=None, context=None):
        data = {'content': text}
        if language:
            data['language'] = language
        if max_length:
            data['max_length'] = max_length
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_SUMMARIZE['url'], data)
        return self.parse_status_url(response)

    def generate_keywords(self, text, language=None, max_quantity=None, voice_tone=None, context=None):
        data = {'content': text}
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_KEYWORDS['url'], data)
        return self.parse_status_url(response)

    def translate(self, text, language, voice_tone=None, context=None, glossary=None, do_not_translate=None):
        data = {'content': text, 'language': language}
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        if glossary:
            data['glossary'] = self._glossary_pairs(glossary)
        if do_not_translate:
            data['do_not_translate'] = list(do_not_translate)
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_TRANSLATE['url'], data)
        return self.parse_status_url(response)

    def paraphrase(self, text, language=None, max_length=None, voice_tone=None, context=None):
        data = {'content': text}
        if language:
            data['language'] = language
        if max_length:
            data['max_length'] = max_length
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_PARAPHRASE['url'], data)
        return self.parse_status_url(response)

    def proofread(self, text):
        data = {'content': text}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_PROOFREAD['url'], data)
        return self.parse_status_url(response)

    def generate_seo_tags(self, text, language=None, voice_tone=None):
        data = {'content': text}
        if language:
            data['language'] = language
        if voice_tone:
            data['voice_tone'] = voice_tone
        response = self.make_request('POST', SharpApiJobTypeEnum.SEO_GENERATE_TAGS['url'], data)
        return self.parse_status_url(response)

    def travel_review_sentiment(self, text):
        self._warn_deprecated('travel_review_sentiment', SharpApiJobTypeEnum.TTH_REVIEW_SENTIMENT['url'])
        data = {'content': text}
        response = self.make_request('POST', SharpApiJobTypeEnum.TTH_REVIEW_SENTIMENT['url'], data)
        return self.parse_status_url(response)

    def tours_and_activities_product_categories(self, product_name, city=None, country=None, language=None, max_quantity=None, voice_tone=None, context=None):
        self._warn_deprecated('tours_and_activities_product_categories', SharpApiJobTypeEnum.TTH_TA_PRODUCT_CATEGORIES['url'])
        data = {'content': product_name}
        if city:
            data['city'] = city
        if country:
            data['country'] = country
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.TTH_TA_PRODUCT_CATEGORIES['url'], data)
        return self.parse_status_url(response)

    def hospitality_product_categories(self, product_name, city=None, country=None, language=None, max_quantity=None, voice_tone=None, context=None):
        self._warn_deprecated('hospitality_product_categories', SharpApiJobTypeEnum.TTH_HOSPITALITY_PRODUCT_CATEGORIES['url'])
        data = {'content': product_name}
        if city:
            data['city'] = city
        if country:
            data['country'] = country
        if language:
            data['language'] = language
        if max_quantity:
            data['max_quantity'] = max_quantity
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.TTH_HOSPITALITY_PRODUCT_CATEGORIES['url'], data)
        return self.parse_status_url(response)

    def resume_job_match_score(self, file_path, content, language=None, context=None):
        data = {'content': content}
        if language:
            data['language'] = language
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.HR_RESUME_JOB_MATCH_SCORE['url'], data, file_path)
        return self.parse_status_url(response)

    def parse_invoice(self, file_path):
        response = self.make_request('POST', SharpApiJobTypeEnum.INVOICE_PARSE['url'], {}, file_path)
        return self.parse_status_url(response)

    def product_description(self, content, language=None, max_length=None, voice_tone=None, context=None):
        data = {'content': content}
        if language:
            data['language'] = language
        if max_length:
            data['max_length'] = max_length
        if voice_tone:
            data['voice_tone'] = voice_tone
        if context:
            data['context'] = context
        response = self.make_request('POST', SharpApiJobTypeEnum.ECOMMERCE_PRODUCT_DESCRIPTION['url'], data)
        return self.parse_status_url(response)

    def detect_ai(self, content):
        data = {'content': content}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_DETECT_AI['url'], data)
        return self.parse_status_url(response)

    def detect_address(self, content):
        data = {'content': content}
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_DETECT_ADDRESS['url'], data)
        return self.parse_status_url(response)

    def translate_document(self, file_path, language, context=None, voice_tone=None, glossary=None, do_not_translate=None):
        """Translate a DOCX, XLSX, JSON, YAML or PO file. Returns the status URL.

        Raises SharpApiError when the API refuses the file before a job exists
        (422 unsupported file or too many words, 402 not enough words left).
        """
        data = {'language': language}
        if context:
            data['context'] = context
        if voice_tone:
            data['voice_tone'] = voice_tone
        if glossary:
            data['glossary'] = json.dumps(self._glossary_pairs(glossary))
        if do_not_translate:
            data['do_not_translate'] = json.dumps(list(do_not_translate))
        response = self.make_request('POST', SharpApiJobTypeEnum.CONTENT_TRANSLATE_DOCUMENT['url'], data, file_path)
        return self.parse_status_url(response)

    def download_translated_file(self, job, target_path):
        """Save the translated file of a finished translate_document job to target_path.

        The file link is a pre-signed S3 URL, so it is fetched without the SharpAPI
        Authorization header. Returns target_path.
        """
        if job.get_status() != SharpApiJobStatusEnum.SUCCESS.value:
            raise TranslatedFileDownloadError(f'The translation job {job.get_id()} ended as {job.get_status()}, there is no file to download.')

        result = job.get_result_dict()
        file_url = result.get('file_url') if isinstance(result, dict) else None
        if not file_url:
            raise TranslatedFileDownloadError('The translated file was deleted 7 days after the job was created. Run the job again.')

        response = requests.get(file_url, timeout=self.request_timeout, stream=True)
        if not 200 <= response.status_code < 300:
            message = f'Downloading the translated file failed with HTTP {response.status_code}.'
            if response.status_code == 403:
                message += ' The link is valid for 24 hours: call fetch_results() again for a fresh one.'
            elif response.status_code == 404:
                message += ' The file is deleted 7 days after the job was created: run the job again.'
            raise TranslatedFileDownloadError(message, response.status_code)

        with open(target_path, 'wb') as file:
            for chunk in response.iter_content(chunk_size=65536):
                file.write(chunk)

        return target_path

    def parse_bank_statement(self, file_path, categories=None):
        """Parse a bank statement (PDF, JPG, PNG, TIFF or CSV). Returns the status URL.

        A statement that does not add up still succeeds: check
        ``reconciliation.balanced`` and ``suspect_pages`` in the result.
        """
        data = {}
        if categories:
            data['categories'] = json.dumps(list(categories))
        response = self.make_request('POST', SharpApiJobTypeEnum.FINANCE_PARSE_BANK_STATEMENT['url'], data, file_path)
        return self.parse_status_url(response)
