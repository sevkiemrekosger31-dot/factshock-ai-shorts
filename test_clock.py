"""Run offline with python -m unittest test_clock."""
from datetime import datetime, timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import os
import re
import tempfile

import release_clock as c


class ReleaseClock(TestCase):
    def test_all_probes_and_seasons(self):
        source = (Path(__file__).resolve().parent / '.github/workflows/factshock.yml').read_text(encoding='utf-8')
        self.assertEqual(re.findall("cron: '([^']+)'", source), list(c.PROBES))
        self.assertIn('PLANNED_RELEASE: ${{ needs.window.outputs.slot }}', source)
        for date in ('2026-07-04', '2026-12-24', '2027-03-14', '2027-11-07'):
            for hour in range(24):
                t = datetime.fromisoformat(date).replace(tzinfo=c.TZ, hour=hour, minute=20).astimezone(c.UTC)
                keys = c.upcoming(t)
                self.assertEqual(keys, sorted(set(keys)))
                self.assertEqual(keys[0], c.current(t))
                self.assertIn(len(keys), (3, 4))          # the open release and at least a full day after it
                self.assertTrue(all(t < c.target(k) <= t + c.LEAD for k in keys[1:]))
                for done, key in enumerate(keys):
                    for cron in c.PROBES:
                        self.assertEqual(c.choose(cron, t, t, keys[:done].__contains__), key)
                    with patch.dict(os.environ, PLANNED_RELEASE=key, GITHUB_EVENT_NAME='schedule'):
                        plan = c.delivery('public', t)
                        if done:
                            self.assertEqual(plan['privacyStatus'], 'private')
                            self.assertEqual(c.parse(plan['publishAt']), c.target(key))
                            self.assertFalse(c.verified(plan, {'privacyStatus': 'private'}, t))
                            self.assertFalse(c.verified(plan, {'privacyStatus': 'public'}, t))
                            self.assertFalse(c.verified(plan, dict(plan, publishAt='2026-01-01T00:00:00Z'), t))
                        else:
                            self.assertEqual(plan, {'privacyStatus': 'public'})
                        self.assertTrue(c.verified(plan, plan, t))
                        self.assertFalse(c.verified(plan, dict(plan, uploadStatus='rejected'), t))
                        self.assertEqual(c.delivery('private', t), {'privacyStatus': 'private'})
                self.assertIsNone(c.choose(c.PROBES[0], t, t, keys.__contains__))
                self.assertIsNone(c.choose(c.PROBES[0], t, t + timedelta(days=1)))

    def test_ledger_decides(self):
        """The real start times of 28 to 30 December 2026. Every later release must be staged before its hour."""
        starts = ['2026-12-28T19:48', '2026-12-29T01:15', '2026-12-29T03:14', '2026-12-29T04:02', '2026-12-29T04:37',
                  '2026-12-29T11:38', '2026-12-29T14:01', '2026-12-29T15:51', '2026-12-29T17:11', '2026-12-29T18:45',
                  '2026-12-29T20:26', '2026-12-29T21:15', '2026-12-29T21:49', '2026-12-29T21:55', '2026-12-29T22:21',
                  '2026-12-29T22:51', '2026-12-30T00:48', '2026-12-30T01:38', '2026-12-30T02:17', '2026-12-30T03:28',
                  '2026-12-30T11:15', '2026-12-30T13:13', '2026-12-30T15:19', '2026-12-30T16:57', '2026-12-30T18:24',
                  '2026-12-30T19:52']
        sent = {}
        for start in starts:
            t = datetime.fromisoformat(start).replace(tzinfo=c.UTC)
            key = c.choose(c.PROBES[0], t, t, sent.__contains__)
            if key:
                self.assertNotIn(key, sent)
                sent[key] = t
        self.assertEqual(sorted(sent), ['2026-12-28-15', '2026-12-28-23', '2026-12-29-15', '2026-12-29-23',
                                        '2026-12-30-15', '2026-12-30-23', '2026-12-31-15', '2026-12-31-23'])
        for key in sorted(sent)[3:]:                  # from the second day on, half a day of silence costs nothing
            self.assertGreater(c.target(key) - sent[key], timedelta(hours=12))

    def test_reserved_release_is_never_made_twice(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, 'LEDGER', Path(tmp) / 'ledger.json'):
            with self.assertRaises(FileNotFoundError):
                c.taken('2026-12-28-23')
            for status in ('pending', 'scheduled', 'uploaded'):
                c.LEDGER.write_text(json.dumps({'9': {'slot': '2026-12-28-23', 'status': status, 'topic': 'x'}}))
                self.assertTrue(c.taken('2026-12-28-23'))
                self.assertFalse(c.taken('2026-12-29-15'))
                now = c.target('2026-12-28-23') + timedelta(minutes=5)
                run = dict(created_at=now.isoformat())
                env = dict(GITHUB_EVENT_NAME='schedule', GITHUB_RUN_ID='1', SCHEDULE=c.PROBES[0])
                with patch.object(c, 'api', return_value=run):
                    self.assertEqual(c.decide(env, now)[:2], (True, '2026-12-29-15'))
                    env.update(GITHUB_EVENT_NAME='workflow_dispatch', RECOVER='2026-12-28-23', CONFIRMED='true')
                    self.assertEqual(c.decide(env, now)[:2], (False, '2026-12-28-23'))
        flow = (Path(__file__).resolve().parent / '.github/workflows/factshock.yml').read_text(encoding='utf-8')
        window = flow.split('  window:')[1].split('release_clock.py\n\n')[0]
        self.assertIn('ref: main', window)
        self.assertIn('/' + str(c.LEDGER), window)

    def test_manual_and_expired(self):
        key='2026-12-24-%02d' % c.HOURS[0]
        t=c.target(key)
        with patch.dict(os.environ,PLANNED_RELEASE=key,GITHUB_EVENT_NAME='workflow_dispatch'):
            with self.assertRaises(RuntimeError):
                c.delivery('public',t-timedelta(minutes=1))
            with self.assertRaises(RuntimeError):
                c.delivery('public',t+timedelta(days=1))
        self.assertIsNone(c.choose('unknown',t,t))

    def test_recovery_matches_current_slot_and_requires_opt_in(self):
        now=c.parse('2026-12-23T19:41:00Z')
        run={'id':42,'workflow_id':1,'created_at':now.isoformat()}
        env=dict(GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_RUN_ID='42')
        with patch.object(c,'api',return_value=run),patch.object(c,'taken',return_value=False):
            self.assertEqual(c.decide(env,now)[:2],(True,''))
            for key,confirmed,ok in [('2026-12-23-23','true',False),
                                     ('2026-12-23-15','false',False),
                                     ('2026-12-23-15','true',True)]:
                env.update(RECOVER=key,CONFIRMED=confirmed)
                self.assertEqual(c.decide(env,now)[0],ok)
            self.assertFalse(c.decide(env,now+timedelta(hours=4))[0])
        with patch.object(c,'api',return_value=run),patch.object(c,'taken',return_value=True):
            self.assertFalse(c.decide(env,now)[0])
