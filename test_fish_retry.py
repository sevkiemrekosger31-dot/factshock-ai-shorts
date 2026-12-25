import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import requests

from fish_retry import request_voice


def reply(code):
    return Mock(status_code=code, ok=code == 200, headers={'Retry-After': '3'})


@patch('fish_retry.time.sleep')
@patch('fish_retry.requests.post')
class VoiceRetryTests(unittest.TestCase):
    def speak(self):
        return request_voice('offline', headers={'model': 's3-pro-free'})

    def directed(self):
        return request_voice('offline', headers={'model': 's3-pro-free'},
                             json={'reference_id': 'narrator', 'format': 'mp3',
                                   'text': '[emphasis] Same words.', 'normalize': True,
                                   'prosody': {'speed': .95, 'volume': 0}, 'mp3_bitrate': 192},
                             plain_text='Same words.', timeout=120)

    def test_bad_parameters_keep_narrator_without_new_script(self, post, sleep):
        for code in (400, 422):
            with self.subTest(status=code):
                post.reset_mock()
                bad = reply(code)
                bad.json.return_value = {'message': 'invalid prosody'}
                post.side_effect = [bad, reply(200)]
                self.assertTrue(self.directed().ok)
                first, second = post.call_args_list
                self.assertIn('prosody', first.kwargs['json'])
                self.assertEqual(second.kwargs['json'], {'reference_id': 'narrator',
                                                        'format': 'mp3', 'text': 'Same words.'})
                self.assertEqual(second.kwargs['headers']['model'], 's3-pro-free')
                self.assertEqual(second.kwargs['timeout'], 120)
        sleep.assert_not_called()

    def test_repeated_rejection_and_total_cap(self, post, sleep):
        bad = reply(400)
        bad.json.side_effect = ValueError('not JSON')
        post.return_value = bad
        with self.assertRaisesRegex(RuntimeError, 'HTTP 400'):
            self.directed()
        self.assertEqual(post.call_count, 2)
        post.reset_mock()
        post.side_effect = [reply(503), bad, reply(503)]
        with self.assertRaisesRegex(RuntimeError, 'HTTP 503'):
            self.directed()
        self.assertEqual(post.call_count, 3)

    def test_episode_reuses_every_word_after_rejection(self, post, sleep):
        import generate_short as g
        from episodes import TOPICS
        fact = next(f for f in TOPICS if f['id'] == 'goosebumps')
        bad, good = reply(400), reply(200)
        bad.json.return_value = {}
        good.content = b'fixture'
        post.side_effect = [bad, good]
        with TemporaryDirectory() as tmp, patch.object(g, 'OUT', Path(tmp)), \
             patch.object(g, 'CLIENT', Mock()) as client, patch.object(g, 'duration', return_value=35), \
             patch.dict('os.environ', FISH_API_KEY='test', FISH_VOICE_ID='narrator'):
            item, _ = g.generate_story_and_voice(fact)
            first, second = post.call_args_list
            self.assertIn('[emphasis]', first.kwargs['json']['text'])
            self.assertEqual(second.kwargs['json']['text'], ' '.join(s['narration'] for s in item['scenes']))
            self.assertEqual(second.kwargs['json']['reference_id'], 'narrator')
            self.assertEqual((g.OUT / 'voice.mp3').read_bytes(), good.content)
            client.responses.create.assert_not_called()
            client.images.generate.assert_not_called()

    def test_refusals_are_terminal_and_do_not_log_response(self, post, sleep):
        for reason in ('content_filter', 'invalid_api_key', 'reference_not_found'):
            with self.subTest(reason=reason):
                post.reset_mock()
                bad = reply(400)
                bad.json.return_value = {'reason': reason, 'message': 'private data'}
                post.return_value = bad
                with self.assertRaises(RuntimeError) as error:
                    self.directed()
                self.assertNotIn('private data', str(error.exception))
                post.assert_called_once()
        sleep.assert_not_called()

    def test_transient_failure(self, post, sleep):
        post.side_effect = [requests.ConnectionError(), reply(429), reply(200)]
        self.assertTrue(self.speak().ok)
        self.assertEqual(post.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_stop_at_cap(self, post, sleep):
        post.return_value = reply(503)
        with self.assertRaises(RuntimeError):
            self.speak()
        self.assertEqual(post.call_count, 3)
        self.assertEqual(sleep.call_args_list[0].args, (3,))

    def test_permanent_error_or_paid_model(self, post, sleep):
        post.return_value = reply(401)
        with self.assertRaises(RuntimeError):
            self.speak()
        with self.assertRaises(ValueError):
            request_voice('offline', headers={'model': 'other'})
        post.assert_called_once()
        sleep.assert_not_called()
