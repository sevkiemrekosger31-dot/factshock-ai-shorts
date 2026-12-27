"""Make the next Short: speak it, time it, score it, draw it, check it.

Costs nothing per video. The voice runs on this machine and every picture is drawn by studio/.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import cv2
import numpy as np

from episodes import KEEP, choose_fact, fact as fact_of, load, plain, youtube_description
from studio import voice
from studio.film import FPS, Film, enliven, guess, render
from studio.sound import build

OUT = Path('output')
HISTORY = Path('fact_history.json')
SHORTEST, LONGEST = 20, 50


def load_history():
    try:
        data = json.loads(HISTORY.read_text(encoding='utf-8')) if HISTORY.exists() else []
        if isinstance(data, dict):
            data = data.get('used_topics', data.get('history', data.get('used', [])))
        if not isinstance(data, list):
            raise ValueError('Unexpected history format')
        return [str(x.get('id', x.get('topic', ''))) if isinstance(x, dict) else str(x) for x in data]
    except (ValueError, OSError) as exc:
        raise RuntimeError('History unreadable; refusing to reset and repeat topics') from exc


# --- numbers that depend on the running time ---------------------------------
TOTAL = re.compile(r'\{(fit|sum):([\d.]+)(?::([\d.]+))?\}')


def total_of(m, seconds):
    if m[1] == 'fit':
        return int(float(m[2]) / seconds)
    return int(round(float(m[2]) * seconds / float(m[3])) * float(m[3]))


def fill(episode, seconds):
    """{fit:499} = how many times this video fits into 499 s. {sum:125:100} = 125 a second, rounded to 100."""
    return json.loads(TOTAL.sub(lambda m: f'{total_of(m, seconds):,}', json.dumps(episode, ensure_ascii=False)))


def still_true(episode, spoken, seconds):
    """Are totals worked out for `spoken` seconds right for a video of `seconds`? Saying a number changes the length a little."""
    for m in TOTAL.finditer(json.dumps(episode)):
        said = total_of(m, spoken)
        if m[1] == 'fit':
            if not -.1 <= float(m[2]) / seconds - said < 1.1:
                return False
        elif abs(float(m[2]) * seconds - said) > .75 * float(m[3]):
            return False
    return True


def narrate(episode, cache):
    """Speak every line. A spoken total changes the length, so repeat until the total is stable."""
    seconds = Film(fill(episode, 32), guess(fill(episode, 32)), strict=False).total
    for _ in range(6):
        ready = fill(episode, seconds)
        takes = [voice.line(plain(s.get('say_as', s['say'])), cache) for s in ready['shots']]
        lengths = [len(x) / voice.RATE for x in takes]
        total = Film(ready, lengths, strict=False).total
        if still_true(episode, seconds, total):
            return hurry(ready, takes, lengths, cache)
        seconds = total
    raise RuntimeError('Running time and spoken total do not settle')


def hurry(episode, takes, lengths, cache):
    """An exact second (a heartbeat, the end of a flash) wins over the pace of the lines before it."""
    speed = voice.SPEED
    while speed < 1.40:
        try:
            Film(episode, lengths)
            return episode, takes, lengths
        except ValueError as late:
            speed += .06
            print(f'{late}. Speaking at {speed:.2f}.', flush=True)
        end = max(i for i, s in enumerate(episode['shots']) if 'sync' in s or 'after' in s)
        for i in range(end):
            s = episode['shots'][i]
            takes[i] = voice.line(plain(s.get('say_as', s['say'])), cache, speed=speed)
            lengths[i] = len(takes[i]) / voice.RATE
    raise RuntimeError('Narration cannot reach the exact moment in time')


# --- checks ------------------------------------------------------------------
def quality_check(seconds):
    if not SHORTEST <= seconds <= LONGEST:
        raise RuntimeError(f'Running time {seconds:.1f}s is outside {SHORTEST}-{LONGEST}s')


def pacing(film):
    """The rules that keep people watching. Returns every broken one."""
    shots, wrong = film.shots, []
    starts, ends = [s['voice'] for s in shots], [s['voice'] + s['length'] for s in shots]
    if starts[0] > .35:
        wrong.append('First word comes too late')
    if ends[0] > 4.6:
        wrong.append(f'Opening line runs {ends[0]:.1f}s')
    for i, (end, start) in enumerate(zip(ends, starts[1:])):
        if start - end > (2.4 if 'sync' in shots[i + 1]['spec'] or 'after' in shots[i + 1]['spec'] else 1.0):
            wrong.append(f'{start - end:.1f}s of silence before line {i + 2}')
    for s in shots:
        if s['t1'] - s['t0'] > 6.2:
            wrong.append(f"One picture for {s['t1'] - s['t0']:.1f}s: {plain(s['spec']['say'])}")
    for a, b, text in film.captions:
        if len(text.replace('*', '').split()) > 7:
            wrong.append('Caption too long: ' + text)
    if film.total - ends[-1] > .7:
        wrong.append('Dead air at the end')
    return wrong


def decoded(path):
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_packets', '-show_entries',
                                                'stream=codec_type,width,height,nb_read_packets:format=duration', '-of', 'json', str(path)], text=True))
    video = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    errors = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'null', '-'], capture_output=True, text=True).stderr.strip()
    return float(probe['format']['duration']), (video['width'], video['height']), int(video['nb_read_packets']), errors, len(probe['streams'])


def loudness(path):
    report = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=framelog=quiet:peak=true', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', report)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', report)[-1])


def movement(path):
    """Share of half-second steps in which the picture visibly changes."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', 'fps=2,scale=54:96', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(np.int16)
    return float((abs(np.diff(frames, axis=0)).mean((1, 2)) > .25).mean()), float(frames.std((1, 2)).min())


# --- the run -----------------------------------------------------------------
def produce(episode, history):
    OUT.mkdir(exist_ok=True)
    work = OUT / 'work'
    work.mkdir(exist_ok=True)
    fact = fact_of(episode)
    ready, takes, lengths = narrate(episode, OUT / 'voice')
    ready = enliven(ready, lengths)
    film = Film(ready, lengths)
    broken = pacing(film)
    if broken:
        raise RuntimeError('; '.join(broken))
    quality_check(film.total)
    print(f"{ready['id']}: {film.total:.1f}s, {len(film.shots)} lines", flush=True)
    levels = build(film, takes, work / 'mix.m4a', sum(map(ord, ready['id'])))
    movie = OUT / 'short.mp4'
    render(ready, lengths, work, work / 'mix.m4a', movie)
    film.cover(OUT / 'cover.jpg')

    seconds, size, frames, errors, streams = decoded(movie)
    lufs, peak = loudness(movie)
    moving, contrast = movement(movie)
    report = dict(duration=round(seconds, 2), size=size, frames=frames, loudness=lufs, peak=peak, moving=round(moving, 3),
                  darkest_contrast=round(contrast, 1), cover_bytes=(OUT / 'cover.jpg').stat().st_size, audio_present=streams == 2, **levels)
    problems = [name for name, bad in dict(
        decoding=bool(errors), size=size != (1080, 1920), frames=abs(frames - film.total * FPS) > 1, length=abs(seconds - film.total) > .1,
        loudness=not -15.5 <= lufs <= -12.5, peak=peak > -.5, voice_buried=levels['voice_db'] - levels['bed_db'] < 6,
        frozen_picture=moving < .80, empty_picture=contrast < 3, cover=not 20_000 < report['cover_bytes'] < 2_000_000, audio=streams != 2).items() if bad]
    report.update(passed=not problems, problems=problems)
    (OUT / 'quality_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if problems:
        raise RuntimeError('Quality check failed: ' + ', '.join(problems) + ' ' + errors[:300])

    lines = [plain(s['say']) for s in ready['shots']]
    item = dict(topic_id=ready['id'], title=ready['title'], description=ready['description'], hashtags=ready['hashtags'], script=' '.join(lines),
                scenes=[dict(narration=line, scene=s['spec']['scene'], start=round(s['t0'], 2)) for line, s in zip(lines, film.shots)])
    title = item['title'].replace('<', '').replace('>', '').strip()[:95]
    write = lambda name, data: (OUT / name).write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    write('script.txt', item['script'])
    write('scene_plan.json', item)
    write('fact_check.json', fact)
    write('youtube_metadata.json', dict(title=title, description=youtube_description(item, fact),
                                        tags=[t.lstrip('#') for t in ready['hashtags']] + ['FactShock', 'Science Facts']))
    write('next_fact_history.json', (history + [ready['id']])[-KEEP:])
    write('subtitles.srt', '\n'.join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text.replace('*', '')}\n" for i, (a, b, text) in enumerate(film.captions, 1)))
    print(json.dumps(report), flush=True)
    return film


def stamp(t):
    ms = max(0, round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def main(topic=None):
    history = load_history()
    produce(load(topic or choose_fact(history)['id']), history)


if __name__ == '__main__':
    main(*sys.argv[1:2])
