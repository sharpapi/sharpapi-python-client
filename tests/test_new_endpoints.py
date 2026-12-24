import json
import os
import tempfile
import unittest
from unittest.mock import patch

import requests

from sharpapi import (
    BankStatementResultExpiredError,
    SharpApiJob,
    SharpApiService,
    TranslatedFileDownloadError,
)

BASE_URL = 'https://sharpapi.com/api/v1'
STATUS_URL = 'https://sharpapi.com/api/v1/job/status/1'


def make_response(status_code, body):
    response = requests.Response()
    response.status_code = status_code
    response._content = body if isinstance(body, bytes) else json.dumps(body).encode()
    response._content_consumed = True
    response.url = 'https://example.com'
    return response


def status_body(job_type, status, result=None):
    return {'data': {'id': '1', 'attributes': {'type': job_type, 'status': status, 'result': result}}}


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')
        handle, self.upload = tempfile.mkstemp(suffix='.pdf')
        os.write(handle, b'file')
        os.close(handle)
        self.addCleanup(os.remove, self.upload)

        patcher = patch('sharpapi.sharp_api_service.requests.post')
        self.mock_post = patcher.start()
        self.addCleanup(patcher.stop)
        self.mock_post.return_value = make_response(200, {'status_url': STATUS_URL})

    def assert_json_post(self, path, payload):
        self.mock_post.assert_called_once_with(
            f'{BASE_URL}{path}', headers=self.service.get_headers(), json=payload, timeout=30,
        )

    def assert_multipart_post(self, path, data):
        args, kwargs = self.mock_post.call_args
        self.assertEqual(args[0], f'{BASE_URL}{path}')
        self.assertEqual(kwargs['data'], data)
        self.assertEqual(kwargs['files']['file'].name, self.upload)
        self.assertEqual(kwargs['timeout'], 30)


class TestMissingEndpoints(ServiceTestCase):
    def test_resume_job_match_score(self):
        status_url = self.service.resume_job_match_score(self.upload, 'Senior PHP Developer', language='English', context='Remote')

        self.assertEqual(status_url, STATUS_URL)
        self.assert_multipart_post('/hr/resume_job_match_score', {'content': 'Senior PHP Developer', 'language': 'English', 'context': 'Remote'})

    def test_parse_invoice(self):
        self.assertEqual(self.service.parse_invoice(self.upload), STATUS_URL)
        self.assert_multipart_post('/finance/parse_invoice', {})

    def test_product_description(self):
        self.service.product_description('Running shoes', language='German', max_length=300, voice_tone='friendly', context='Summer sale')

        self.assert_json_post('/ecommerce/product_description', {
            'content': 'Running shoes', 'language': 'German', 'max_length': 300, 'voice_tone': 'friendly', 'context': 'Summer sale',
        })

    def test_product_description_sends_only_the_given_fields(self):
        self.service.product_description('Running shoes')

        self.assert_json_post('/ecommerce/product_description', {'content': 'Running shoes'})

    def test_detect_ai(self):
        self.service.detect_ai('Some text')

        self.assert_json_post('/content/detect_ai', {'content': 'Some text'})

    def test_detect_address(self):
        self.service.detect_address('Send it to 10 Downing Street, London')

        self.assert_json_post('/content/detect_address', {'content': 'Send it to 10 Downing Street, London'})


class TestTranslateGlossary(ServiceTestCase):
    def test_without_glossary_the_request_is_unchanged(self):
        self.service.translate('Hello', 'German')

        self.assert_json_post('/content/translate', {'content': 'Hello', 'language': 'German'})

    def test_a_glossary_dict_is_sent_as_pairs(self):
        self.service.translate('Hello', 'German', glossary={'invoice': 'Rechnung'}, do_not_translate=['SharpAPI'])

        self.assert_json_post('/content/translate', {
            'content': 'Hello',
            'language': 'German',
            'glossary': [{'source': 'invoice', 'target': 'Rechnung'}],
            'do_not_translate': ['SharpAPI'],
        })

    def test_a_glossary_list_of_pairs_is_sent_as_given(self):
        self.service.translate('Hello', 'German', glossary=[{'source': 'invoice', 'target': 'Rechnung'}, ('quote', 'Angebot')])

        self.assertEqual(self.mock_post.call_args.kwargs['json']['glossary'], [
            {'source': 'invoice', 'target': 'Rechnung'},
            {'source': 'quote', 'target': 'Angebot'},
        ])


class TestTranslateDocument(ServiceTestCase):
    def test_sends_the_file_and_json_encoded_lists(self):
        status_url = self.service.translate_document(
            self.upload, 'German', context='Pricing page', voice_tone='professional',
            glossary={'invoice': 'Rechnung'}, do_not_translate=['SharpAPI'],
        )

        self.assertEqual(status_url, STATUS_URL)
        self.assert_multipart_post('/content/translate_document', {
            'language': 'German',
            'context': 'Pricing page',
            'voice_tone': 'professional',
            'glossary': '[{"source": "invoice", "target": "Rechnung"}]',
            'do_not_translate': '["SharpAPI"]',
        })

    def test_sends_only_the_language_by_default(self):
        self.service.translate_document(self.upload, 'German')

        self.assert_multipart_post('/content/translate_document', {'language': 'German'})


class TestDownloadTranslatedFile(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')
        self.target = os.path.join(tempfile.mkdtemp(), 'translated.docx')

    def job(self, status='success', file_url='https://bucket.s3.amazonaws.com/file.docx?X-Amz-Signature=abc'):
        return SharpApiJob(id='1', type='content_translate_document', status=status, result=json.dumps({'file_url': file_url}))

    @patch('sharpapi.sharp_api_service.requests.get')
    def test_saves_the_file_without_the_api_key(self, mock_get):
        mock_get.return_value = make_response(200, b'translated bytes')

        self.assertEqual(self.service.download_translated_file(self.job(), self.target), self.target)

        with open(self.target, 'rb') as file:
            self.assertEqual(file.read(), b'translated bytes')
        args, kwargs = mock_get.call_args
        self.assertEqual(args[0], 'https://bucket.s3.amazonaws.com/file.docx?X-Amz-Signature=abc')
        self.assertNotIn('headers', kwargs)
        self.assertEqual(kwargs['timeout'], 30)

    def test_a_deleted_file_raises(self):
        with self.assertRaisesRegex(TranslatedFileDownloadError, 'deleted 7 days after'):
            self.service.download_translated_file(self.job(file_url=None), self.target)

    def test_a_failed_job_raises(self):
        with self.assertRaisesRegex(TranslatedFileDownloadError, 'ended as failed'):
            self.service.download_translated_file(self.job(status='failed'), self.target)

    @patch('sharpapi.sharp_api_service.requests.get')
    def test_an_expired_link_says_how_to_get_a_new_one(self, mock_get):
        mock_get.return_value = make_response(403, b'<Error>AccessDenied</Error>')

        with self.assertRaisesRegex(TranslatedFileDownloadError, 'fetch_results\\(\\) again') as caught:
            self.service.download_translated_file(self.job(), self.target)

        self.assertEqual(caught.exception.status_code, 403)
        self.assertFalse(os.path.exists(self.target))


class TestParseBankStatement(ServiceTestCase):
    def test_sends_categories_as_a_json_string(self):
        status_url = self.service.parse_bank_statement(self.upload, categories=['Rent', 'Payroll'])

        self.assertEqual(status_url, STATUS_URL)
        self.assert_multipart_post('/finance/parse_bank_statement', {'categories': '["Rent", "Payroll"]'})

    def test_sends_no_categories_by_default(self):
        self.service.parse_bank_statement(self.upload)

        self.assert_multipart_post('/finance/parse_bank_statement', {})


@patch('sharpapi.sharp_api_service.requests.get')
class TestBankStatementResults(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')

    def test_an_expired_result_raises(self, mock_get):
        mock_get.return_value = make_response(200, status_body(
            'finance_parse_bank_statement', 'success',
            '{"expired":true,"message":"This result was deleted after the retention period of this endpoint."}',
        ))

        with self.assertRaisesRegex(BankStatementResultExpiredError, 'deleted 7 days after') as caught:
            self.service.fetch_results(STATUS_URL)

        self.assertEqual(caught.exception.job.get_id(), '1')

    def test_an_unbalanced_statement_is_still_a_success(self, mock_get):
        result = {'transactions': [], 'reconciliation': {'balanced': False, 'difference': 12.5, 'suspect_pages': [2]}}
        mock_get.return_value = make_response(200, status_body('finance_parse_bank_statement', 'success', json.dumps(result)))

        job = self.service.fetch_results(STATUS_URL)

        self.assertEqual(job.get_status(), 'success')
        self.assertFalse(job.get_result_dict()['reconciliation']['balanced'])

    def test_a_failed_job_is_returned(self, mock_get):
        mock_get.return_value = make_response(200, status_body('finance_parse_bank_statement', 'failed'))

        job = self.service.fetch_results(STATUS_URL)

        self.assertEqual(job.get_status(), 'failed')
        self.assertIsNone(job.get_result_dict())


@patch('sharpapi.sharp_api_service.time.sleep')
@patch('sharpapi.sharp_api_service.requests.get')
class TestPollingWait(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')
        self.service.use_custom_interval = True
        self.service.api_job_status_polling_interval = 100

    def poll_count(self, mock_get, job_type, **kwargs):
        mock_get.return_value = make_response(200, status_body(job_type, 'pending'))
        job = self.service.fetch_results(STATUS_URL, **kwargs)
        self.assertEqual(job.get_status(), 'pending')
        return mock_get.call_count

    def test_regular_jobs_wait_180_seconds(self, mock_get, mock_sleep):
        self.assertEqual(self.poll_count(mock_get, 'content_summarize'), 2)

    def test_document_translation_waits_900_seconds(self, mock_get, mock_sleep):
        self.assertEqual(self.poll_count(mock_get, 'content_translate_document'), 9)

    def test_bank_statements_wait_900_seconds(self, mock_get, mock_sleep):
        self.assertEqual(self.poll_count(mock_get, 'finance_parse_bank_statement'), 9)

    def test_the_long_wait_can_be_changed(self, mock_get, mock_sleep):
        self.service.long_job_polling_wait = 300

        self.assertEqual(self.poll_count(mock_get, 'finance_parse_bank_statement'), 3)

    def test_max_wait_overrides_the_default(self, mock_get, mock_sleep):
        self.assertEqual(self.poll_count(mock_get, 'content_translate_document', max_wait=400), 4)


if __name__ == '__main__':
    unittest.main()
