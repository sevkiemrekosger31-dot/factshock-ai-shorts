"""Is an episode fit to air? Structure, wording, pacing and the drawn pictures, checked without any API.

The vocabulary (scenes, parameters, bodies, icons) is whatever the hand-checked episodes already use,
so a generated file can never ask the drawing code for something untested.
"""
from collections import defaultdict
import functools
import json
import re

import numpy as np

from .film import Film, guess

NUMBER = (int, float)
TOP = {'id': str, 'category': str, 'mood': str, 'title': str, 'description': str, 'hashtags': list, 'hook': list, 'cover': dict, 'sources': list, 'shots': list}
EXTRA = {'live', 'hook_y', 'hook_for', 'written', 'claims'}
CATEGORIES = {'space', 'earth', 'animals', 'body', 'numbers', 'time'}


def nested(value, key=None):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k, v
            yield from nested(v, k)
    elif isinstance(value, list):
        for v in value:
            yield from nested(v, key)


@functools.lru_cache(None)
def vocabulary():
    from episodes import PLAN, load
    words = defaultdict(set)
    for topic in PLAN:
        episode = load(topic)
        words['mood'].add(episode['mood'])
        for shot in episode['shots']:
            words['shot'] |= set(shot)
            words['scene ' + shot['scene']] |= set(shot.get('p', {}))
            words['hud'] |= set(shot.get('hud') or {})
            words['hud kind'].add((shot.get('hud') or {}).get('kind', 'count'))
            words['big'] |= set(shot.get('big', {}))
            words['sfx'] |= set(shot.get('sfx', []))
            for k, v in nested(shot):
                if k == 'kind' and v not in words['hud kind']:
                    words['body'].add(v)
                if k in ('shape', 'icon'):
                    words['shape'].add(v)
                if k in ('look', 'env', 'color', 'color2'):
                    words[k].add(v)
    return dict(words)


def plain(text):
    return re.sub(r'\s+', ' ', text.replace('*', '').replace('|', ' ')).strip()


def structure(e):
    """Every problem with the file itself, in words a writer can act on."""
    v, wrong = vocabulary(), []
    for key, kind in TOP.items():
        if not isinstance(e.get(key), kind) or not e[key]:
            wrong.append(f'"{key}" is missing or has the wrong type')
    if wrong:
        return wrong
    say = wrong.append
    if set(e) - set(TOP) - EXTRA:
        say(f'Unknown keys: {sorted(set(e) - set(TOP) - EXTRA)}')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+){1,7}', e['id']) or len(e['id']) > 60:
        say('id must be a short lowercase slug')
    if e['category'] not in CATEGORIES:
        say(f'category must be one of {sorted(CATEGORIES)}')
    if e['mood'] not in v['mood']:
        say(f"mood must be one of {sorted(v['mood'])}")
    if not 15 <= len(e['title']) <= 70:
        say('title must have 15-70 characters')
    if not 40 <= len(e['description']) <= 320:
        say('description must have 40-320 characters')
    if not 2 <= len(e['hashtags']) <= 4 or e['hashtags'][0] != '#Shorts' or not all(re.fullmatch(r'#[A-Za-z0-9]+', str(h)) for h in e['hashtags']):
        say('hashtags must be 2-4 plain tags starting with #Shorts')
    if len(e['hook']) != 2 or not all(isinstance(h, str) and 2 <= len(h) <= 16 for h in e['hook']):
        say('hook must be two lines of at most 16 characters')
    lines = e['cover'].get('lines')
    if not isinstance(lines, list) or not 2 <= len(lines) <= 3 or not all(isinstance(h, str) and 2 <= len(h) <= 14 for h in lines):
        say('cover.lines must be 2-3 lines of at most 14 characters')
    if 'scene' in e['cover'] and 'scene ' + str(e['cover']['scene']) not in v:
        say('cover.scene is not a known scene')
    public = [e['title'], e['description'], *e['hook'], *(lines or [])]
    if not 10 <= len(e['shots']) <= 16:
        say('10-16 shots are needed')
    for i, s in enumerate(e['shots'], 1):
        name = f'shot {i}: '
        if not isinstance(s, dict) or not isinstance(s.get('say'), str) or 'scene ' + str(s.get('scene')) not in v:
            say(name + 'needs "say" and a known "scene"')
            continue
        public.append(s['say'])
        if set(s) - v['shot']:
            say(name + f"unknown keys {sorted(set(s) - v['shot'])}")
        if not isinstance(s.get('p', {}), dict) or set(s.get('p', {})) - v['scene ' + s['scene']]:
            say(name + f"unknown p keys for {s['scene']}: {sorted(set(s.get('p', {})) - v['scene ' + s['scene']])}")
            continue
        text = plain(s['say'])
        if not 3 <= len(text) <= 78:
            say(name + f'the line has {len(text)} characters, 78 is the limit')
        if s['say'].count('*') % 2:
            say(name + 'unpaired * marks')
        for part in s['say'].split('|'):
            if len(part.replace('*', '').split()) > 7:
                say(name + f'caption "{part.strip()}" is longer than 7 words; split it with |')
        hud = s.get('hud') or {}
        if set(hud) - v['hud'] or hud.get('kind', 'count') not in v['hud kind']:
            say(name + 'unknown hud fields')
        if set(s.get('sfx', [])) - v['sfx'] or set(s.get('big', {})) - v['big']:
            say(name + 'unknown sfx or big fields')
        for k, value in nested(s):
            if k == 'kind' and value not in v['body'] | v['hud kind']:
                say(name + f'unknown body "{value}". Known: {sorted(v["body"])}')
            if k in ('shape', 'icon') and value not in v['shape']:
                say(name + f'unknown shape "{value}"')
            if k in ('look', 'env', 'color', 'color2') and value not in v[k]:
                say(name + f'unknown {k} "{value}"')
            if isinstance(value, bool) or not isinstance(value, NUMBER):
                continue
            if not np.isfinite(value) or abs(value) > 1e18:
                say(name + f'{k} is out of range')
    for text in public:
        if re.search(r'[<>]|https?:|@|[^\x20-\x7e\u2018\u2019\u201c\u201d\u2026\u00d7\u00b0\u00bd\u00bc\u00be\u2192\u2013]', text):
            say(f'Unsupported characters in "{text[:60]}"')
    return wrong


def pictures(e, seconds=None):
    """Draw every shot and look for empty, frozen or broken ones. Returns (problems, sample times)."""
    lengths = seconds or guess(e)
    film = Film(e, lengths, strict=False)
    wrong, times = [], [0.]
    first = film.frame(0.)[:, :, :3]
    if first[420:1400].std() < 18:
        wrong.append('The opening frame is nearly empty. Show the finished subject, large, at t=0')
    if abs(film.frame(.5)[::4, ::4, :3].astype(int) - first[::4, ::4]).mean() < .25:
        wrong.append('Nothing moves in the first half second')
    last = None
    for i, s in enumerate(film.shots, 1):
        t = s['t0'] + (s['t1'] - s['t0']) * .8
        times.append(t)
        picture = film.picture(t)
        picture.s.flush()
        view = picture.b[440:1340:3, ::3, :3].astype(np.float32)
        if view.std() < 5:
            wrong.append(f'shot {i}: the picture is empty')
        if last is not None and abs(view - last).mean() < .15:
            wrong.append(f'shot {i}: same picture as shot {i - 1}')
        last = view
    return wrong, times


def likeness(a, b):
    """Shared share of meaningful words between two scripts."""
    bag = lambda e: {w for s in e['shots'] for w in re.findall(r'[a-z]{4,}', plain(s['say']).lower())}
    x, y = bag(a), bag(b)
    return len(x & y) / max(1, min(len(x), len(y)))


def copy(e):
    return json.loads(json.dumps(e))
