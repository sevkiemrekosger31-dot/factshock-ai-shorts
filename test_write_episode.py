"""The writer with a stand-in for the models. Nothing is sent anywhere."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import write_episode as w
from episodes import PLAN, load
from studio.check import copy


class Script:
    """Returns prepared answers and records what was asked."""

    def __init__(self, draft, defects=(), verdict='supported'):
        self.draft, self.defects, self.verdict, self.asked, self.cost = draft, list(defects), verdict, [], 0

    def ask(self, model, prompt, search=False, picture=None, limit=0):
        self.asked.append((model, prompt, search, bool(picture)))
        if 'Find ONE fact' in prompt:
            return dict(title=self.draft['title'], facts=[])
        if 'strict fact checker' in prompt:
            return dict(claims=[dict(claim=f'c{i}', verdict=self.verdict, why='', url=f'https://example.gov/{i}') for i in range(5)])
        if picture:
            return dict(defects=[self.defects.pop(0)] if self.defects else [])
        return copy(self.draft)


def fresh():
    """A valid new episode: an old one with every spoken line replaced."""
    e = copy(load('all-water-in-one-ball'))
    e.update(id='test-ball', title='A Test Ball That Nobody Will Publish')
    for i, s in enumerate(e['shots']):
        s['say'] = f'*Sample* sentence|plainly numbered *{i + 1}*.'
    return e


class Writer(unittest.TestCase):
    def setUp(self):
        self.others = [load(t) for t in PLAN]

    def test_a_good_draft_is_checked_by_the_other_model_and_keeps_its_links(self):
        models = Script(fresh())
        done = w.write_one(models, 'orbs', self.others)
        self.assertEqual(done['sources'][0], 'https://example.gov/0')
        self.assertIn('written', done)
        check = next(a for a in models.asked if 'strict fact checker' in a[1])
        self.assertEqual((check[0], check[2]), (w.CHECKER, True))
        self.assertNotEqual(w.CHECKER, w.WRITER)

    def test_defects_are_sent_back_and_unconfirmed_numbers_never_pass(self):
        models = Script(fresh(), defects=['frame 3: text over text'])
        self.assertTrue(w.write_one(models, 'orbs', self.others))
        self.assertTrue(any('frame 3: text over text' in a[1] for a in models.asked))
        self.assertIsNone(w.write_one(Script(fresh(), verdict='unsure'), 'orbs', self.others))

    def test_machine_rejects_what_the_studio_cannot_draw_or_already_told(self):
        for change, word in (
                (lambda e: e['shots'][2]['p'].update(teleport=1), 'unknown p keys'),
                (lambda e: e['shots'][0]['p']['bodies'][0].update(kind='dragon'), 'unknown body'),
                (lambda e: e.update(title='<b>Look</b> at this one now'), 'Unsupported characters'),
                (lambda e: e.update(id='../../release'), 'slug'),
                (lambda e: e.update(sources=['javascript:alert(1)']), 'https links'),
                (lambda e: e['shots'][3].update(sync=4), 'Not allowed'),
                (lambda e: e.update(shots=load('all-water-in-one-ball')['shots']), 'Too close')):
            e = fresh()
            change(e)
            self.assertTrue(any(word in m for m in w.machine_check(e, self.others)), word)

    def test_shelf_rules(self):
        with TemporaryDirectory() as tmp, patch.object(w, 'FOLDER', Path(tmp)):
            with patch.object(w, 'unaired', return_value=['x'] * w.SHELF):
                self.assertEqual(w.main(models='never used'), 0)
            with patch.object(w, 'unaired', return_value=['x'] * (w.SHELF - 2)), patch.object(w, 'write_one', side_effect=[fresh(), None, dict(fresh(), id='test-two')]):
                self.assertEqual(w.main(models=Script(fresh())), 0)
            self.assertEqual(sorted(p.stem for p in Path(tmp).glob('*.json')), ['test-ball', 'test-two'])
            with patch.object(w, 'unaired', return_value=['x']), patch.object(w, 'write_one', return_value=None):
                self.assertEqual(w.main(models=Script(fresh())), 1)

    def test_answers_with_a_code_fence_are_read(self):
        self.assertEqual(w.parse('Here:\n```json\n{"a": 1}\n```'), dict(a=1))
        with self.assertRaises(ValueError):
            w.parse('Sorry')


if __name__ == '__main__':
    unittest.main()
