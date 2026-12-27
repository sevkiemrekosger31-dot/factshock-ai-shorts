"""Catalogue, wording, drawing and pacing. No API, no upload, no model download."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cv2
import numpy as np

import generate_short as g
from episodes import KEEP, PLAN, catalogue, choose_fact, fact, load, plain, unaired, youtube_description
from studio.check import likeness, pictures, structure
from studio.film import Film, enliven, figure, guess
from studio.scenes import Dial
from studio.sound import Mix
from studio.voice import spoken, words


class Catalogue(unittest.TestCase):
    def test_every_file_is_sound_and_listed_once(self):
        self.assertEqual(len(PLAN), len(set(PLAN)))
        self.assertLessEqual(set(PLAN), set(catalogue()))
        for topic in catalogue():
            with self.subTest(topic=topic):
                self.assertEqual(structure(g.fill(load(topic), 30)), [])

    def test_a_video_is_never_published_twice(self):
        history = json.loads(Path('fact_history.json').read_text())
        seen = set(history)
        for _ in unaired(history):
            pick = choose_fact(history)
            self.assertEqual(pick, choose_fact(history))
            self.assertNotIn(pick['id'], seen)
            seen.add(pick['id'])
            history = (history + [pick['id']])[-KEEP:]
        with self.assertRaises(RuntimeError):
            choose_fact(history)

    def test_neighbours_differ(self):
        run = [load(t) for t in PLAN]
        for a, b in zip(run, run[1:]):
            self.assertLess(likeness(a, b), .5)
        for i in range(len(run) - 2):
            self.assertGreater(len({e['category'] for e in run[i:i + 3]}), 1, PLAN[i])

    def test_description_belongs_to_the_script_and_names_its_sources(self):
        e = load(PLAN[0])
        said = [plain(s['say']) for s in e['shots']]
        item = dict(topic_id=e['id'], description=e['description'], hashtags=e['hashtags'], script=' '.join(said), scenes=[dict(narration=s) for s in said])
        text = youtube_description(item, fact(e))
        for part in (e['description'], '#Shorts', *e['sources'], 'Narration is AI-generated'):
            self.assertIn(part, text)
        self.assertLess(len(text.encode()), 5000)
        with self.assertRaises(ValueError):
            youtube_description(dict(item, script='Another story'), fact(e))
        with self.assertRaises(ValueError):
            youtube_description(item, fact(load(PLAN[1])))


class Pictures(unittest.TestCase):
    due = unaired(json.loads(Path('fact_history.json').read_text()))

    def test_openings_are_full_and_every_line_brings_a_new_picture(self):
        for topic in self.due:
            with self.subTest(topic=topic):
                self.assertEqual(pictures(g.fill(load(topic), 30))[0], [])

    def test_covers_stay_inside_the_youtube_limit(self):
        with TemporaryDirectory() as tmp:
            for topic in self.due:
                with self.subTest(topic=topic):
                    e, path = g.fill(load(topic), 30), Path(tmp) / 'c.jpg'
                    Film(e, guess(e), strict=False).cover(path)
                    self.assertEqual(cv2.imread(str(path)).shape, (1920, 1080, 3))
                    self.assertTrue(20_000 < path.stat().st_size < 2_000_000)

    def test_a_repeated_picture_gets_a_punch_in(self):
        e = g.fill(load('penguin-10000-naps'), 30)
        lively = enliven(e, guess(e))
        self.assertNotIn('zoom', lively['shots'][0])
        self.assertTrue(any(s.get('zoom', 1) > 1.1 for s in lively['shots']))
        self.assertEqual([s['say'] for s in lively['shots']], [s['say'] for s in e['shots']])

    def test_the_end_returns_to_the_opening_frame(self):
        e = g.fill(load('planets-in-the-gap'), 30)
        film = Film(e, guess(e))
        gap = lambda a, b: abs(a[::4, ::4, :3].astype(int) - b[::4, ::4, :3]).mean()
        opening = film.frame(0.)
        self.assertLess(gap(film.frame(film.total - 1 / 60), opening), 4)


class Timing(unittest.TestCase):
    def test_exact_moments(self):
        whale = load('whale-heartbeat-real-time')
        film = Film(whale, [1.] * len(whale['shots']))
        beat = next(s for s in film.shots if s['spec'].get('sync') == 30.0)
        self.assertEqual(beat['t0'], 30.0)
        flash = load('lightning-17-seconds')
        film = Film(flash, [1.2] * len(flash['shots']))
        done = next(i for i, s in enumerate(flash['shots']) if 'after' in s)
        self.assertAlmostEqual(film.shots[done]['t0'] - film.shots[1]['t0'], 17.1)
        with self.assertRaises(ValueError):
            Film(whale, [4.] * len(whale['shots']))

    def test_pacing_rules_catch_a_slow_video(self):
        e = load('planets-in-the-gap')
        self.assertEqual(g.pacing(Film(e, [1.8] * len(e['shots']))), [])
        slow = [dict(s) for s in e['shots']]
        slow[3]['gap'] = 1.4
        self.assertTrue(any('silence' in w for w in g.pacing(Film(dict(e, shots=slow), [1.8] * len(slow)))))
        self.assertTrue(any('Opening' in w for w in g.pacing(Film(e, [5.] + [1.8] * (len(e['shots']) - 1)))))
        with self.assertRaises(RuntimeError):
            g.quality_check(70)

    def test_spoken_totals(self):
        e = dict(shots=['{fit:499} times', '{sum:125:100} miles'])
        self.assertEqual(g.fill(e, 32.), dict(shots=['15 times', '4,000 miles']))
        self.assertTrue(g.still_true(e, 32., 32.2))
        self.assertFalse(g.still_true(e, 32., 40.))


class Words(unittest.TestCase):
    def test_numbers_are_read_the_american_way(self):
        self.assertEqual(words(1300000), 'one million three hundred thousand')
        self.assertEqual(spoken('It is 98.6% of 2,400 miles'), 'It is ninety-eight point six percent of two thousand four hundred miles')
        self.assertEqual(plain('*Two* words,|one *line*'), 'Two words, one line')

    def test_counters_do_not_show_rounding_dust(self):
        self.assertEqual(figure(29999999999999.996), '30,000,000,000,000')
        self.assertEqual(figure(999999.4), '999,999')
        self.assertEqual(figure(2e16), '20,000,000,000,000,000')
        self.assertEqual(Dial.clock(23.9986), '11:59:54 PM')


class Sound(unittest.TestCase):
    def test_tails_wrap_around_so_the_loop_has_no_hole(self):
        m = Mix(4, 1)
        m.put(m.fx, np.ones(48000), 3.5)
        self.assertGreater(abs(m.fx[1000]).sum(), 0)
        self.assertEqual(abs(m.fx[100000]).sum(), 0)


if __name__ == '__main__':
    unittest.main()
