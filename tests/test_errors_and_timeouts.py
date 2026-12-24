import json
import socket
import time
import unittest
import warnings
from unittest.mock import patch

import requests

from datetime import datetime, timezone

from sharpapi import SharpApiError, SharpApiJob, SharpApiService, SharpApiSubscriptionInfo


def make_response(status_code, body, url='https://sharpapi.com/api/v1/test'):
    response = requests.Response()
    response.status_code = status_code
    response._content = body.encode() if isinstance(body, str) else json.dumps(body).encode()
    response.url = url
    return response


class TestRequestTimeout(unittest.TestCase):
    def test_default_timeout_is_30_seconds(self):
        self.assertEqual(SharpApiService('key').request_timeout, 30)

    def test_a_hanging_request_times_out(self):
        # The server accepts the connection but never answers.
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        self.addCleanup(server.close)
        port = server.getsockname()[1]

        service = SharpApiService('key', api_base_url=f'http://127.0.0.1:{port}', request_timeout=0.5)

        started = time.monotonic()
        with self.assertRaises(requests.exceptions.Timeout):
            service.ping()
        self.assertLess(time.monotonic() - started, 5)

    @patch('sharpapi.sharp_api_service.requests.get')
    def test_status_polling_passes_the_timeout(self, mock_get):
        mock_get.return_value = make_response(200, {
            'data': {'id': '1', 'attributes': {'type': 'content_summarize', 'status': 'success', 'result': '{}'}},
        })
        service = SharpApiService('key', request_timeout=7)

        service.fetch_results('https://sharpapi.com/api/v1/job/status/1')

        self.assertEqual(mock_get.call_args.kwargs['timeout'], 7)


class TestSharpApiError(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')

    @patch('sharpapi.sharp_api_service.requests.post')
    def test_402_exposes_the_word_numbers(self, mock_post):
        mock_post.return_value = make_response(402, {
            'code': 'PAYMENT_REQUIRED',
            'message': 'Parsing this statement needs about 5000 words, but only 1200 words are left.',
            'reason': 'insufficient_quota',
            'estimated_words': 5000,
            'remaining_words': 1200,
        })

        with self.assertRaises(SharpApiError) as caught:
            self.service.summarize_text('text')

        error = caught.exception
        self.assertEqual(error.status_code, 402)
        self.assertEqual(str(error), 'Parsing this statement needs about 5000 words, but only 1200 words are left.')
        self.assertEqual(error.reason, 'insufficient_quota')
        self.assertEqual(error.estimated_words, 5000)
        self.assertEqual(error.remaining_words, 1200)

    @patch('sharpapi.sharp_api_service.requests.post')
    def test_422_exposes_the_message_and_errors(self, mock_post):
        mock_post.return_value = make_response(422, {
            'message': 'The file must be one of: docx, xlsx, json, yaml, yml, po, pot.',
            'errors': {'file': ['The file must be one of: docx, xlsx, json, yaml, yml, po, pot.']},
        })

        with self.assertRaises(SharpApiError) as caught:
            self.service.summarize_text('text')

        self.assertEqual(caught.exception.status_code, 422)
        self.assertEqual(caught.exception.message, 'The file must be one of: docx, xlsx, json, yaml, yml, po, pot.')
        self.assertIn('file', caught.exception.errors)

    @patch('sharpapi.sharp_api_service.requests.post')
    def test_existing_http_error_handlers_still_catch_it(self, mock_post):
        mock_post.return_value = make_response(401, {'message': 'Unauthenticated.'})

        with self.assertRaises(requests.HTTPError):
            self.service.summarize_text('text')

    @patch('sharpapi.sharp_api_service.requests.post')
    def test_a_non_json_body_keeps_the_http_message(self, mock_post):
        mock_post.return_value = make_response(502, '<html>Bad Gateway</html>')

        with self.assertRaises(SharpApiError) as caught:
            self.service.summarize_text('text')

        self.assertIn('502', str(caught.exception))
        self.assertEqual(caught.exception.response_data, {})

    @patch('sharpapi.sharp_api_service.requests.get')
    def test_fetch_results_raises_it_on_a_client_error(self, mock_get):
        mock_get.return_value = make_response(404, {'message': 'Not found.'})

        with self.assertRaises(SharpApiError) as caught:
            self.service.fetch_results('https://sharpapi.com/api/v1/job/status/1')

        self.assertEqual(caught.exception.status_code, 404)


class TestDeprecatedMethods(unittest.TestCase):
    def setUp(self):
        self.service = SharpApiService('key')
        patcher = patch('sharpapi.sharp_api_service.requests.post')
        mock_post = patcher.start()
        self.addCleanup(patcher.stop)
        mock_post.return_value = make_response(200, {'status_url': 'https://sharpapi.com/api/v1/job/status/1'})

    def test_each_retired_method_warns_with_the_sunset_date(self):
        calls = {
            'generate_product_intro': ('/ecommerce/product_intro', lambda: self.service.generate_product_intro('x')),
            'generate_thank_you_email': ('/ecommerce/thank_you_email', lambda: self.service.generate_thank_you_email('x')),
            'detect_phones': ('/content/detect_phones', lambda: self.service.detect_phones('x')),
            'detect_emails': ('/content/detect_emails', lambda: self.service.detect_emails('x')),
            'travel_review_sentiment': ('/tth/review_sentiment', lambda: self.service.travel_review_sentiment('x')),
            'tours_and_activities_product_categories': ('/tth/ta_product_categories', lambda: self.service.tours_and_activities_product_categories('x')),
            'hospitality_product_categories': ('/tth/hospitality_product_categories', lambda: self.service.hospitality_product_categories('x')),
        }
        for method, (path, call) in calls.items():
            with self.subTest(method=method):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    self.assertEqual(call(), 'https://sharpapi.com/api/v1/job/status/1')

                self.assertEqual(len(caught), 1)
                self.assertIs(caught[0].category, DeprecationWarning)
                self.assertEqual(str(caught[0].message), f'{method}() is deprecated: the SharpAPI {path} endpoint stops working on 2027-06-16.')
                self.assertEqual(caught[0].filename, __file__)

    def test_a_current_method_does_not_warn(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            self.service.detect_spam('x')

        self.assertEqual(caught, [])


class TestResultHelpers(unittest.TestCase):
    def test_a_json_string_result_is_decoded(self):
        job = SharpApiJob(id='1', type='content_summarize', status='success', result='{"summary": "Short."}')

        self.assertEqual(job.get_result_dict(), {'summary': 'Short.'})
        self.assertEqual(json.loads(job.get_result_json()), {'summary': 'Short.'})
        self.assertEqual(job.get_result_object(), '{"summary": "Short."}')

    def test_an_already_decoded_result_is_returned_as_is(self):
        job = SharpApiJob(id='1', type='content_summarize', status='success', result={'summary': 'Short.'})

        self.assertEqual(job.get_result_dict(), {'summary': 'Short.'})
        self.assertEqual(json.loads(job.get_result_json()), {'summary': 'Short.'})

    def test_no_result(self):
        job = SharpApiJob(id='1', type='content_summarize', status='failed', result=None)

        self.assertIsNone(job.get_result_dict())
        self.assertIsNone(job.get_result_json())



class TestSubscriptionInfo(unittest.TestCase):
    def test_a_subscriber_without_a_trial_end_date(self):
        info = SharpApiSubscriptionInfo({
            'timestamp': '2026-06-15T12:00:00.000000Z',
            'on_trial': False,
            'trial_ends': None,
            'subscribed': True,
            'current_subscription_start': '2026-06-01T00:00:00.000000Z',
            'current_subscription_end': '2026-07-01T00:00:00.000000Z',
            'current_subscription_reset': '2026-07-01T00:00:00.000000Z',
            'subscription_words_quota': 100000,
            'subscription_words_used': 25000,
            'subscription_words_used_percentage': 25,
            'requests_per_minute': 60,
        })

        self.assertIsNone(info.trial_ends)
        self.assertEqual(info.timestamp, datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(info.current_subscription_reset, datetime(2026, 7, 1, tzinfo=timezone.utc))
        self.assertEqual(info.requests_per_minute, 60)


if __name__ == '__main__':
    unittest.main()
