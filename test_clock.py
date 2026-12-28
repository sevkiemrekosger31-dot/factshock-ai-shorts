"""Run offline with python -m unittest test_clock."""
from datetime import datetime, timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import os
import re

import release_clock as c


class ReleaseClock(TestCase):
    def test_all_probes_and_seasons(self):
        source = (Path(__file__).resolve().parent / '.github/workflows/factshock.yml').read_text()
        self.assertEqual(set(re.findall("cron: '([^']+)'", source)), set(c.PROBES))
        self.assertIn('PLANNED_RELEASE: ${{ needs.window.outputs.slot }}', source)
        for date in ('2026-07-04', '2026-12-24', '2027-03-14', '2027-11-07'):
            for cron,(hour,lead) in c.PROBES.items():
                minute,probe = map(int,cron.split()[:2])
                start = datetime.fromisoformat(date).replace(tzinfo=c.TZ,hour=probe,minute=minute).astimezone(c.UTC)
                due = start.astimezone(c.TZ).replace(hour=hour,minute=0)
                if probe > hour:
                    due += timedelta(days=1)
                key = due.strftime('%Y-%m-%d-%H')
                for lag in (0, 45, 180, 330, 360):
                    t = start + timedelta(minutes=lag)
                    got = c.choose(cron, t, t)
                    self.assertEqual(got,key,(t,cron))
                    with patch.dict(os.environ, PLANNED_RELEASE=key, GITHUB_EVENT_NAME='schedule'):
                        plan = c.delivery('public', t)
                        if c.target(key) > t:
                            self.assertTrue(lead)
                            self.assertEqual(plan['privacyStatus'],'private')
                            self.assertEqual(c.parse(plan['publishAt']), c.target(key))
                            self.assertFalse(c.verified(plan, {'privacyStatus':'private'},t))
                            self.assertFalse(c.verified(plan, {'privacyStatus':'public'},t))
                            self.assertFalse(c.verified(plan, dict(plan,publishAt='2026-01-01T00:00:00Z'),t))
                        else:
                            self.assertEqual(plan,{'privacyStatus':'public'})
                        self.assertTrue(c.verified(plan,plan,t))
                        self.assertFalse(c.verified(plan,dict(plan,uploadStatus='rejected'),t))
                        self.assertEqual(c.delivery('private',t),{'privacyStatus':'private'})
                self.assertIsNone(c.choose(cron,start,start+timedelta(days=1)))

    def test_first_checks_survive_very_late_starts(self):
        # On 2026-12-28 GitHub started scheduled runs 9 to 11 hours late.
        for hour in c.HOURS:
            leads = [cron for cron,(h,lead) in c.PROBES.items() if h == hour and lead]
            self.assertGreaterEqual(len(leads), 5)
            first = min(leads, key=lambda v: int(v.split()[1]))
            minute,probe = map(int, first.split()[:2])
            start = datetime(2026,12,28,probe,minute,tzinfo=c.UTC)
            key = '2026-12-28-%02d' % hour
            self.assertLess(c.target(key) - start, c.EARLY)
            for lag in (0, 240, 540, 660, 780, 900):
                t = start + timedelta(minutes=lag)
                self.assertEqual(c.choose(first, t, t), key, (first, lag))

    def test_early_upload_stops_every_later_check(self):
        key = '2026-12-28-%02d' % c.HOURS[0]
        run = dict(id=51, workflow_id=12)
        record = dict(run, id=49, head_branch='main', event='schedule',
                      created_at=(c.target(key) - timedelta(hours=11)).isoformat())
        job = dict(name=c.JOB + ' / ' + key, conclusion='success')
        with patch.object(c, 'api', side_effect=[dict(workflow_runs=[record]), dict(jobs=[job])]):
            self.assertEqual(c.previous(run, key), 49)

    def test_manual_and_expired(self):
        key='2026-12-24-%02d' % c.HOURS[0]
        t=c.target(key)
        with patch.dict(os.environ,PLANNED_RELEASE=key,GITHUB_EVENT_NAME='workflow_dispatch'):
            with self.assertRaises(RuntimeError):
                c.delivery('public',t-timedelta(minutes=1))
            with self.assertRaises(RuntimeError):
                c.delivery('public',t+timedelta(days=1))
        self.assertIsNone(c.choose('unknown',t,t))

    def test_duplicate_or_unconfirmed_production(self):
        if not hasattr(c, 'previous'):
            return  # This channel has an existing transactional upload ledger.
        key='2026-12-24-%02d' % c.HOURS[0]
        run=dict(id=51,workflow_id=12)
        record=dict(run,id=49,head_branch='main',event='schedule',
                    created_at=(c.target(key)-timedelta(hours=4)).isoformat())
        for status in ('skipped', 'success','failure','cancelled',None):
            job=dict(name=c.JOB+' / '+key,conclusion=status)
            with patch.object(c,'api',side_effect=[dict(workflow_runs=[record]),dict(jobs=[job])]):
                self.assertEqual(c.previous(run,key),None if status=='skipped' else 49)

    def test_recovery_matches_current_slot_and_requires_opt_in(self):
        now=c.parse('2026-12-23T19:41:00Z')
        run={'id':42,'workflow_id':1,'created_at':now.isoformat()}
        env=dict(GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_RUN_ID='42')
        with patch.object(c,'api',return_value=run),patch.object(c,'previous',return_value=None):
            self.assertEqual(c.decide(env,now)[:2],(True,''))
            for key,confirmed,ok in [('2026-12-23-23','true',False),
                                     ('2026-12-23-15','false',False),
                                     ('2026-12-23-15','true',True)]:
                env.update(RECOVER=key,CONFIRMED=confirmed)
                self.assertEqual(c.decide(env,now)[0],ok)
            self.assertFalse(c.decide(env,now+timedelta(hours=4))[0])
        with patch.object(c,'api',return_value=run),patch.object(c,'previous',return_value=41):
            self.assertFalse(c.decide(env,now)[0])
