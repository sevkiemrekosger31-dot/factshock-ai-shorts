import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock
import base64

import captions
from visual_check import edit_map
from episodes import TOPICS, choose_fact, prepare, pilot, SCENES


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.item = prepare(pilot(), TOPICS[0])
        words = self.item['script'].split()
        self.raw = [dict(word=w, start=35*i/len(words), end=35*(i+1)/len(words))
                    for i,w in enumerate(words)]

    def test_description_is_bound_to_current_script_and_source(self):
        from episodes import youtube_description, feature
        fact = next(f for f in TOPICS if f['id'] == 'cold-can')
        original = prepare(feature(fact['id']), fact)
        self.assertIn('kitchen', youtube_description(original, fact))
        for bad in (None, ' ', '#Shorts', 'Two riders carry a bag of mail up the mountains.'):
            data = pilot()
            data['description'] = bad
            item = prepare(data, TOPICS[0])
            desc = youtube_description(item, TOPICS[0])
            self.assertTrue(desc.startswith(item['scenes'][0]['narration']))
            self.assertIn(TOPICS[0]['source'], desc)
            self.assertIn('AI illustrations', desc)
            self.assertRaises(ValueError, youtube_description, item, fact)
            item['script'] = 'Another story'
            self.assertRaises(ValueError, youtube_description, item, TOPICS[0])

    def test_rotation_survives_history_rollover(self):
        self.assertEqual(len({f['id'] for f in TOPICS}), 72)
        self.assertTrue(all(f['source'].startswith('https://') for f in TOPICS))
        past = ['legacy']*35
        ids, categories = [], []
        for _ in range(360):
            item = choose_fact(past)
            self.assertEqual(item, choose_fact(past))
            self.assertNotIn(item['id'], past[-71:])
            past = (past + [item['id']])[-200:]
            ids.append(item['id'])
            categories.append(item['category'])
        self.assertEqual(len(set(ids[:72])), 72)
        for i in range(0, len(categories), 24):
            self.assertEqual(Counter(categories[i:i+24]), dict(america=6, body=4, animals=4, space=3, everyday=7))

    def test_daily_window_balance_and_mixed_history(self):
        from episodes import rotation, feature
        catalogue = rotation()
        self.assertEqual(len(catalogue),len(TOPICS))
        for window in (catalogue[::2],catalogue[1::2]):
            self.assertGreaterEqual(sum(t["category"]=="everyday" for t in window), 8)
        recent = [t["id"] for t in catalogue][::-1]
        for i in range(144):
            pick = choose_fact(recent)
            self.assertNotIn(pick["id"], recent[-71:])
            recent = (recent + [pick["id"]])[-200:]
        fact = next(t for t in catalogue if t["id"]=="cold-can")
        self.assertEqual(choose_fact(["flamingo-filter"]),fact)
        copy = feature(fact["id"])
        copy["scenes"][0]["narration"]="Another drop?"
        with self.assertRaises(ValueError):
            prepare(copy,fact,True)

    def test_everyday_first_takes_fit_captions_and_show_the_right_action(self):
        from episodes import FEATURES, feature
        ready = [f for f in TOPICS if f["category"] == "everyday" and f["id"] in FEATURES
                 and f["id"] != "soda-bubbles"]
        self.assertGreaterEqual(len(ready),12)
        for fact in ready:
            with self.subTest(topic=fact["id"]), TemporaryDirectory() as tmp:
                item = prepare(feature(fact["id"]), fact)
                words = item["script"].split()
                raw = [dict(word=w, start=35*i/len(words), end=35*(i+1)/len(words))
                       for i,w in enumerate(words)]
                captions.write_captions(Path(tmp),item,raw,35)
                self.assertAlmostEqual(sum(item["scene_lengths"]), 35)
                self.assertIn("action",item)
                self.assertEqual(item["scenes"][1]["narration"],fact["follow"])

    def test_missing_words_and_ending(self):
        raw = [w for i,w in enumerate(self.raw[:-10]) if i not in {2,3,13}]
        raw[12]['end'] = raw[12]['start']
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            captions.write_captions(out, self.item, raw, 35)
            self.assertAlmostEqual(sum(self.item['scene_lengths']), 35)
            self.assertEqual(len(self.item['scene_lengths']), SCENES)
            sub = out/'subtitles.ass'
            captions.validate(sub, self.item['script'])
            self.assertIn('repair?', sub.read_text())
            sub.write_text(sub.read_text().replace('repair?', ''))
            with self.assertRaises(RuntimeError):
                captions.validate(sub, self.item['script'])

    def test_wrong_speech_is_blocked(self):
        for raw in [[], self.raw[:15], list(reversed(self.raw))]:
            with self.assertRaises(RuntimeError):
                captions.align(self.item, raw, 35)

    def test_captions_keep_names_and_phrases_together(self):
        text = ('A striped Golden Gate Bridge? The Navy proposed stripes. '
                'They never made it onto the bridge. International Orange. What fills these lakes?')
        words = [(i * .4, (i + 1) * .4, word) for i, word in enumerate(text.split())]
        groups = captions.caption_groups(words)
        self.assertEqual([word for group in groups for word in group], words)
        self.assertEqual([' '.join(w[2] for w in group) for group in groups], [
            'A striped', 'Golden Gate Bridge?', 'The Navy', 'proposed stripes.',
            'They never made it', 'onto the bridge.', 'International Orange.',
            'What fills', 'these lakes?'])

    def test_captions_preserve_pauses_and_sentence_breaks(self):
        words = [(0, .3, 'Look.'), (.3, .6, 'The'), (.6, .9, 'ship'),
                 (1.4, 1.7, 'passes'), (1.7, 2, 'below.')]
        self.assertEqual(captions.caption_groups(words), [words[:1], words[1:3], words[3:]])

    def test_question_and_nine_visuals(self):
        self.assertTrue(self.item['script'].endswith('?'))
        self.assertEqual(len(self.item['visual_prompts']), 9)
        self.assertTrue(all(len(t['hook'].split()) <= 5 for t in TOPICS))
        data = pilot()
        data['scenes'][2] = data['scenes'][1].copy()
        with self.assertRaises(ValueError):
            prepare(data, TOPICS[0])

    def test_authored_first_take_matches_topic_without_writing_api(self):
        import generate_short as g
        from episodes import FEATURES
        for key in FEATURES:
            fact = next(f for f in TOPICS if f['id']==key)
            with self.subTest(key), patch.object(g, 'CLIENT', Mock()) as api, patch.object(
                    g, 'voice', return_value=35) as voice:
                item, duration = g.generate_story_and_voice(fact)
                self.assertEqual(item['topic_id'], key)
                self.assertEqual(item['scenes'][0]['narration'], fact['hook'])
                self.assertNotIn('?', item['scenes'][1]['narration'])
                self.assertEqual(len(item['scenes']), 9)
                self.assertGreater(len(item['script'].split()), 65)
                self.assertLess(len(item['title']), 65)
                api.responses.create.assert_not_called()
                voice.assert_called_once()

    def test_opening_is_kept_on_new_topics_and_duration_edits(self):
        from episodes import opening_lines, prompt
        for fact in TOPICS:
            lead = opening_lines(fact)
            with self.subTest(topic=fact['id']):
                self.assertLessEqual(len(' '.join(lead).split()), 15)
                for target, revision in [(75, ''), (68, 'Rewrite to 68 words')]:
                    request = prompt(fact, target, revision, False)
                    self.assertTrue(all(line in request for line in lead))
                draft = pilot()
                draft['scenes'][0]['narration'] = 'Did you know?'
                ready = prepare(draft, fact)
                self.assertEqual(tuple(s['narration'] for s in ready['scenes'][:len(lead)]), lead)
                self.assertNotIn('Did you know?', ready['script'])

    def test_new_angle_on_revisit_does_not_inherit_the_first_script(self):
        from episodes import prompt
        fact = next(f for f in TOPICS if f['id'] == 'flamingo-filter')
        data = pilot()
        data['scenes'][0]['narration'] = 'Water escapes sideways.'
        data['scenes'][1]['narration'] = 'Inside a flamingo’s bill, tiny plates keep the shrimp.'
        item = prepare(data, fact, True)
        self.assertTrue(item['script'].startswith('Water escapes sideways. Inside a flamingo'))
        self.assertNotIn('Copy this narration', prompt(fact, 75, '', True))
        data['scenes'][0]['narration'] = fact['hook']
        with self.assertRaises(ValueError):
            prepare(data, fact, True)

    def test_authored_lead_and_free_voice_survive_duration_rewrite(self):
        import generate_short as g
        from episodes import opening_lines
        fact = next(f for f in TOPICS if f['id']=='marble-line')
        with TemporaryDirectory() as tmp, patch.object(g, 'OUT', Path(tmp)), \
             patch.object(g, 'CLIENT', Mock()) as client, patch.object(g,'request_voice') as narrate, \
             patch.object(g, 'duration', side_effect=[41,35]), \
             patch.dict('os.environ', FISH_API_KEY='test', FISH_VOICE_ID='test'):
            narrate.return_value.content = b'fixture'
            client.responses.create.return_value.output_text = json.dumps(pilot())
            g.generate_story_and_voice(fact)
            client.responses.create.assert_called_once()
            self.assertEqual(narrate.call_count, 2)
            for call in narrate.call_args_list:
                self.assertEqual(call.kwargs['headers']['model'], 's3-pro-free')
                self.assertTrue(call.kwargs['json']['text'].startswith('[emphasis] '+' '.join(opening_lines(fact))))
            self.assertEqual(client.responses.create.call_args.kwargs['max_output_tokens'], 2200)
            client.images.generate.assert_not_called()

    def test_no_double_opening_question(self):
        data = pilot()
        data['scenes'][1]['narration']='Did you catch that?'
        with self.assertRaises(ValueError):
            prepare(data, TOPICS[0])

    def test_approved_shots_only(self):
        from itertools import combinations
        for selected in combinations(range(1,10), 3):
            shots = list(edit_map(selected, 9).values())
            self.assertLessEqual(set(shots), set(selected))
            self.assertTrue(all(a != b for a,b in zip(shots, shots[1:])))

    def test_single_take_and_image_spend(self):
        import generate_short as g
        with TemporaryDirectory() as tmp, patch.object(g, 'OUT', Path(tmp)), \
             patch.object(g, 'CLIENT', Mock()) as api, patch.object(g.requests, 'post') as post, \
             patch.object(g, 'duration', return_value=35), \
             patch.dict('os.environ', FISH_API_KEY='test', FISH_VOICE_ID='test'):
            post.return_value.content = b'voice'
            item, duration = g.generate_story_and_voice(TOPICS[0])
            self.assertEqual(duration, 35)
            self.assertEqual(post.call_count, 1)
            self.assertIn('the repair?', post.call_args.kwargs['json']['text'])
            api.responses.create.assert_not_called()
            result = api.images.generate.return_value
            result.usage.output_tokens = 825
            result.usage.input_tokens = 200
            result.data = [Mock(b64_json=base64.b64encode(b'image'))]
            with patch.object(g, 'review', return_value=([1, 2, 6, 7], {'3': 'off topic'})):
                summary = g.make_images(item['visual_prompts'], TOPICS[0])
            self.assertNotIn(3, summary['edit_map'].values())
            self.assertLessEqual(summary['estimated_images_usd'], g.IMAGE_ALLOWANCE)
            self.assertEqual(summary['calls'], 5)
            self.assertEqual(len(list(Path(tmp).glob('scene_*.png'))), 9)


if __name__ == '__main__':
    unittest.main()
