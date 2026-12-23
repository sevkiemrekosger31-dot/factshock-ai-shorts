"""Use a disposable local Git remote. No uploads or external services."""
from contextlib import chdir
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import publication as p

ROOT = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], text=True, stderr=subprocess.PIPE)


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(chdir(tmp))
        self.enterContext(patch.dict(os.environ, GITHUB_REF='refs/heads/main',
                                    GITHUB_RUN_ID='47', RELEASE_SLOT='2026-12-22-15',
                                    PLANNED_RELEASE='', GIT_CONFIG_GLOBAL=os.devnull))
        git('init', '--bare', '-b', 'main', 'local.git')
        git('init', '-b', 'main', 'work')
        os.chdir('work')
        git('remote', 'add', 'origin', str(tmp / 'local.git'))
        p.HISTORY.write_text('[]')
        git('add', 'fact_history.json')
        git('-c', 'user.name=test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'test')
        git('push', 'origin', 'main')
        p.OUTPUT.mkdir(exist_ok=True)
        self.topic = p.choose_fact([])['id']
        (p.OUTPUT / 'fact_check.json').write_text(json.dumps({'id': self.topic}))
        (p.OUTPUT / 'next_fact_history.json').write_text(json.dumps([self.topic]))

    def remote(self, file):
        return json.loads(git('--git-dir=../local.git', 'show', 'main:' + str(file)))

    def test_lost_receipt_blocks_replay_and_advances_history(self):
        p.main('reserve')
        self.assertEqual(self.remote(p.LEDGER)['47']['status'], 'pending')
        self.assertNotEqual(p.choose_fact(self.remote(p.HISTORY))['id'], self.topic)
        with self.assertRaises(FileNotFoundError):
            p.main('confirm')
        with self.assertRaises(RuntimeError):
            p.main('check')
        with patch.dict(os.environ, GITHUB_RUN_ID='48'), self.assertRaises(RuntimeError):
            p.main('reserve')
        with patch.dict(os.environ, GITHUB_RUN_ID='48', RELEASE_SLOT='2026-12-22-23'):
            p.main('check')

    def receipt(self, **kwargs):
        data = dict(video_id='demo', slot=os.environ['RELEASE_SLOT'], privacy='public',
                    verified=True, publish_at=None)
        data.update(kwargs)
        (p.OUTPUT / 'uploaded_id.txt').write_text('demo')
        (p.OUTPUT / 'delivery.json').write_text(json.dumps(data))

    def test_unverified_receipt_stays_pending(self):
        p.main('reserve')
        for change in (dict(verified=False), dict(video_id='other'), dict(slot='other'),
                       dict(privacy='unlisted'), dict(privacy='private'),
                       dict(privacy='private', publish_at='2026-12-22T15:00:01Z')):
            self.receipt(**change)
            with self.assertRaises(RuntimeError):
                p.main('confirm')
        self.assertEqual(self.remote(p.LEDGER)['47']['status'], 'pending')

    def test_scheduled_is_not_public_and_cannot_be_repeated(self):
        p.main('reserve')
        self.receipt(privacy='private', publish_at='2026-12-22T15:00:00Z')
        p.main('confirm')
        entry = self.remote(p.LEDGER)['47']
        self.assertEqual((entry['status'], entry['video_id']), ('scheduled','demo'))
        self.assertEqual(entry['publish_at'], '2026-12-22T15:00:00Z')
        with patch.dict(os.environ,GITHUB_RUN_ID='48'), self.assertRaises(RuntimeError):
            p.main('check')

    def test_manual_release_with_its_own_reservation(self):
        with patch.dict(os.environ,RELEASE_SLOT=''):
            p.main('reserve')
            self.receipt(slot='manual-47')
            p.main('confirm')
            self.assertEqual(self.remote(p.LEDGER)['47']['status'], 'uploaded')

    def test_expired_before_generation(self):
        with patch.dict(os.environ,RELEASE_SLOT='2001-12-22-15',PLANNED_RELEASE='2001-12-22-15'):
            with self.assertRaises(RuntimeError):
                p.main('check')
            with self.assertRaises(RuntimeError):
                p.main('reserve')
            self.assertEqual(p.read_ledger(), {})

    def test_confirmation_keeps_one_entry_and_video_id(self):
        p.main('reserve')
        self.receipt()
        p.main('confirm')
        entry = self.remote(p.LEDGER)['47']
        self.assertEqual((entry['status'], entry['video_id']), ('uploaded', 'demo'))
        self.assertEqual(self.remote(p.HISTORY), [self.topic])
        with self.assertRaises(RuntimeError):
            p.main('confirm')

    def test_rejected_push_stops_before_upload(self):
        git('remote', 'set-url', 'origin', '../nonexistent.git')
        with self.assertRaises(subprocess.CalledProcessError):
            p.main('reserve')
        self.assertEqual(self.remote(p.HISTORY), [])

    def test_stale_output(self):
        (p.OUTPUT / 'next_fact_history.json').write_text('[]')
        with self.assertRaises(RuntimeError):
            p.main('reserve')
        self.assertEqual(p.read_ledger(), {})

    def test_workflow_contract(self):
        flow = (ROOT / '.github/workflows/factshock.yml').read_text()
        stages = ['publication.py check', 'python generate_short.py', 'publication.py reserve',
                  'python upload_youtube.py', 'publication.py confirm']
        self.assertEqual(sorted(stages, key=flow.index), stages)
        for stage in (stages[0], stages[2], stages[3], stages[4]):
            self.assertIn("github.event_name == 'schedule' || inputs.publish == true",
                          flow.split('run: python ' + stage.removeprefix('python '))[0].rsplit('- name:', 1)[1])
        self.assertNotIn('2026-12-21-15', flow)
        src = (ROOT / 'upload_youtube.py').read_text()
        self.assertIn('next_chunk(num_retries=3)', src)
        self.assertIn('"containsSyntheticMedia": True', src)
        self.assertEqual(src.count('videos().insert('), 1)
