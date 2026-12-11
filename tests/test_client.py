import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import gemini


class ClientTests(unittest.TestCase):
    def test_local_does_not_call_cloud(self):
        with patch('gemini.local', return_value=('ok', {}, 'stop')) as local, patch('gemini.cloud') as cloud:
            self.assertEqual(gemini.run('hi', None, None, 'gemma', 20, 'local')[0], 'local')
            cloud.assert_not_called()
            local.assert_called_once()

    def test_fallback_is_opt_in(self):
        error = HTTPError('https://example.com', 429, 'quota', {}, None)
        with patch('gemini.cloud', side_effect=error), patch('gemini.local', return_value=('ok', {}, 'stop')) as local:
            with self.assertRaises(HTTPError):
                gemini.run('hi', 'model', 'key', 'gemma', 20, 'cloud')
            local.assert_not_called()
            self.assertEqual(gemini.run('hi', 'model', 'key', 'gemma', 20, 'cloud', True)[0], 'local')

    def test_auth_error_does_not_trigger_fallback(self):
        with patch('gemini.cloud', side_effect=HTTPError('https://example.com', 403, 'forbidden', {}, None)), patch('gemini.local') as local:
            with self.assertRaises(HTTPError):
                gemini.run('hi', 'model', 'key', 'gemma', 20, 'cloud', True)
            local.assert_not_called()

    def test_cloud_parses_text_and_usage(self):
        data = {'candidates': [{'content': {'parts': [{'thought': True, 'text': 'hidden'}, {'text': 'answer'}]}, 'finishReason': 'STOP'}], 'usageMetadata': {'totalTokenCount': 12}}
        with patch('gemini.post', return_value=data):
            self.assertEqual(gemini.cloud('hi', 'model', 'key', 10), ('answer', {'totalTokenCount': 12}, 'STOP'))

    def test_no_candidate_is_not_fallback(self):
        with patch('gemini.post', return_value={}), patch('gemini.local') as local:
            with self.assertRaises(ValueError):
                gemini.run('hi', 'model', 'key', 'gemma', 20, 'cloud', True)
            local.assert_not_called()

if __name__ == '__main__':
    unittest.main()
