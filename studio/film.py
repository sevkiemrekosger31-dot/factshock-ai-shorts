"""Turn an episode into frames: timing from the narration, scenes, counters and captions."""
from concurrent.futures import ProcessPoolExecutor
import json
import math
import multiprocessing
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np

from .draw import C, CAPTION_Y, FPS, GOLD, H, PALETTE, SKY, W, WHITE, Canvas, cl, eo, mix, sg, ss, win
from .scenes import SCENES, Dial, Shot, icon

LEAD, GAP, TAIL = .12, .30, .30
MIDDLE = 900
PUNCH = dict(span=(1.07, 1.12), plunge=(1.10, 1.18), orbs=(1.12, 1.20), field=(1.10, 1.20))   # wide labels leave less room


class Film:
    def __init__(self, episode, lengths, strict=True):
        """`lengths` holds the measured seconds of every spoken line."""
        self.episode, self.shots, t = episode, [], 0.
        for i, (spec, length) in enumerate(zip(episode['shots'], lengths)):
            begin = t
            if 'after' in spec:                          # start this line a fixed time after an earlier shot began
                spec = dict(spec, sync=self.shots[spec['after'][0]]['t0'] + spec['after'][1])
            if 'sync' in spec:                           # an event that must land on an exact second
                if t > spec['sync'] + .02 and strict:
                    raise ValueError(f"{episode['id']}: narration overruns the {spec['sync']}s mark by {t - spec['sync']:.2f}s")
                begin = t = max(t, spec['sync'])
                self.shots[-1]['t1'] = begin
            voice = begin + (LEAD if i == 0 else spec.get('lead', .04))
            t = voice + length + spec.get('gap', GAP) + (TAIL if i == len(lengths) - 1 else 0)
            self.shots.append(dict(spec=spec, t0=begin, voice=voice, length=length, t1=t))
        self.total = math.ceil(t * FPS) / FPS
        self.shots[-1]['t1'] = self.total
        self.runs, self.captions = [], []
        for s in self.shots:
            shot = Shot(s['t0'], s['t1'], dict(s['spec'].get('p', {})))
            if self.runs and self.runs[-1][0] == s['spec']['scene'] and not s['spec'].get('cut'):
                self.runs[-1][1].append(shot)
            else:
                for name, earlier in reversed(self.runs):
                    if name == s['spec']['scene']:       # a repeated scene keeps its colours
                        for key in ('color', 'color2', 'env'):
                            inherited = next((e.p[key] for e in earlier if key in e.p), None)
                            if inherited is not None:
                                shot.p.setdefault(key, inherited)
                        break
                self.runs.append((s['spec']['scene'], [shot]))
            self._caption(s)
        self.scenes = [(shots[0].t0, SCENES[name](shots)) for name, shots in self.runs]
        for _, scene in self.scenes:
            scene.taken = self._taken
        self.first = None

    def _taken(self, t, a, b):
        """Headline over the strip a..b? Scenes then keep their own labels out of it."""
        if self.episode.get('hook') and t < self.episode.get('hook_for', 1.9) + .1:
            y = self.episode.get('hook_y', 640)
            if a < y + 150 and b > y - 130:
                return True
        big = self.shots[self.at(t)]['spec'].get('big')
        return bool(big) and a < big.get('y', 560) + 70 and b > big.get('y', 560) - 110

    def _caption(self, s):
        text = s['spec'].get('cap', s['spec']['say'])
        parts = text.split('|')
        weights = [len(p.replace('*', '')) + 3 for p in parts]
        at = s['voice']
        for i, (part, weight) in enumerate(zip(parts, weights)):
            end = at + s['length'] * weight / sum(weights)
            last = i == len(parts) - 1
            self.captions.append((at - .04, min(end + .16, s['t1']) if last else end - .04, part.strip()))
            at = end

    # --- frame --------------------------------------------------------------
    def scene(self, t):
        return next(s for t0, s in reversed(self.scenes) if t >= t0 - 1e-6)

    def picture(self, t, dress=True):
        x = self.scene(t).draw(t)
        z = self.zoom(t)
        if z > 1.002:
            x.s.flush()
            move = np.float32([[z, 0, 540 - 540 * z], [0, z, MIDDLE - MIDDLE * z]])
            x = Canvas(np.ascontiguousarray(cv2.warpAffine(x.b, move, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)))
        if dress:
            self._overlay(x, t, z)
        return x

    def zoom(self, t):
        """Punch-in for a line that would otherwise repeat the last picture. See enliven()."""
        i = self.at(t)
        now = self.shots[i]['spec'].get('zoom', 1.)
        before = self.shots[i - 1]['spec'].get('zoom', 1.) if i and not any(abs(t0 - self.shots[i]['t0']) < 1e-6 for t0, _ in self.scenes) else now
        s = self.shots[i]
        return mix(before, now, eo((t - s['t0']) / .35)) * (1 + (.02 * cl((t - s['t0']) / (s['t1'] - s['t0'])) if now > 1 else 0))

    def frame(self, t):
        x = self.picture(t)
        for t0, _ in self.scenes[1:]:
            if 0 <= t - t0 < .15:
                x.c.set_source_rgba(1, .95, .85, .26 * (1 - (t - t0) / .15))
                x.c.paint()
        self._caption_draw(x, t)
        x.s.flush()
        left = self.total - t
        if left < .22:                                  # melt into the opening frame, so replays do not show a seam
            if self.first is None:
                self.first = self.picture(0.)
                self.first.s.flush()
            k = 1 - left / .22
            return cv2.addWeighted(x.b, 1 - k, self.first.b, k, 0)
        return x.b

    def at(self, t):
        return next(i for i in range(len(self.shots) - 1, -1, -1) if t >= self.shots[i]['t0'] - 1e-6)

    def _overlay(self, x, t, z=1.):
        i = self.at(t)
        hud = None
        for k in range(i, -1, -1):
            if 'hud' in self.shots[k]['spec']:
                hud, since = self.shots[k]['spec']['hud'], self.shots[k]
                break
        if hud:
            self._hud(x, t, hud, since)
        s = self.shots[i]
        big = s['spec'].get('big')
        if big:
            t0 = s['voice'] + s['length'] * big.get('when', .3)
            a = sg(t, t0, .14) * (1 - ss((t - s['t1'] + .12) / .12) if not big.get('keep') else 1)
            pop = 1 + .22 * (1 - eo((t - t0) / .22))
            y = big.get('y', 560)
            if big.get('back'):
                x.pill(70, y - 122, 940, 200 if big.get('sub') else 160, (.01, .01, .04), .55 * a, 34)
            x.text(big['text'], 540, y, big.get('size', 122) * pop, PALETTE[big.get('color', 'gold')], a, outline=.08, fit=940)
            if big.get('sub'):
                x.text(big['sub'], 540, y + 58, 48, WHITE, a, fit=900)
        for n, prop in enumerate(s['spec'].get('props', [])):
            k = eo((t - s['t0'] - n * .12) / .35) if not prop.get('still') else 1.
            if k > 0:
                px, py = 540 + (prop.get('x', 540) - 540) * z, MIDDLE + (prop.get('y', 1000) - MIDDLE) * z
                icon(x, prop['shape'], px, py + (1 - k) * 120, z * prop.get('size', 300) * k * (1 + prop.get('grow', 0.) * cl((t - s['t0']) / (s['t1'] - s['t0']))), 1., t)
                if prop.get('name'):
                    x.text(prop['name'], px, py + prop.get('dy', 70) * z, 48, WHITE, k)
        hook = self.episode.get('hook')
        if hook:
            a = 1 - ss((t - self.episode.get('hook_for', 1.9)) / .25)
            if a > 0:
                y = self.episode.get('hook_y', 640)
                x.text(hook[0], 540, y, 158, WHITE, a, outline=.08, fit=960)
                if len(hook) > 1:
                    x.text(hook[1], 540, y + 134, 132, GOLD, a, outline=.08, fit=960)
        rows = s['spec'].get('tally')
        if rows:
            for n, row in enumerate(rows):
                k = sg(t, s['t0'] + .1 + n * .25, .25)
                y = 1000 + n * 120
                x.pill(96, y - 74, 888, 104, (.01, .01, .04), .62 * k, 26)
                x.text(row['label'], 130, y, 42, (.9, .93, 1), k, align='l', family='Fira Sans SemiBold', shadow=False, fit=430)
                x.digits(figure(row['rate'] * t, row.get('places', 0)), 950, y + 6, 66, GOLD, k, align='r')

    def _hud(self, x, t, hud, since):
        kind = hud.get('kind', 'count')
        if kind == 'count':
            if 'rate' in hud:
                value = hud.get('start', 0) + hud['rate'] * (t - (since['t0'] if hud.get('from_here') else 0))
                if 'cap' in hud:
                    value = min(value, hud['cap'])
            elif 'track' in hud:                           # follow a scene value: depth, dots, folds
                scene = self.scene(t)
                value = scene.val(hud['track'], t, 0., hud.get('log', hud['track'] in ('n', 'view', 'width'))) * hud.get('times', 1)
                if hud.get('abs'):
                    value = abs(value)
            else:
                u = ss((t - since['t0']) / max(.6, (since['t1'] - since['t0']) * .8))
                a, b = hud['num']
                value = math.exp(mix(math.log(a), math.log(b), u)) if a > 0 and hud.get('log') else mix(a, b, u)
            text = hud.get('prefix', '') + figure(value, hud.get('places', 0)) + hud.get('suffix', '')
        elif kind == 'folds':
            text = f"{round(math.log2(max(1., self.scene(t).val('at', t, 1., True) / 3.2808e-4)))} folds"
        elif kind == 'clock':
            text = Dial.clock(self.scene(t).val('at', t, 0.))
        elif kind == 'timer':
            left = max(0, hud['seconds'] - (t - since['t0'])) if hud.get('down') else t - since['t0'] if hud.get('from_here') else t
            left = min(left, hud.get('stop', left))
            text = f'{int(left // 60)}:{int(left % 60):02d}' if hud['kind'] == 'timer' and hud.get('minutes', True) else f'{left:.1f}'
        else:
            text = hud['text']
        top = 150
        x.pill(96, top, 888, 252 + (62 if hud.get('bar') else 0), (.01, .01, .04), .50, 44)
        live = hud.get('live', kind == 'timer' or 'rate' in hud)
        label = hud.get('pill', 'REAL TIME' if live else 'TO SCALE')
        w = x.width(label, 38) + (96 if live else 64)
        x.pill(540 - w / 2, top + 20, w, 62, (1, .24, .18) if live else (.12, .42, .78), .95)
        if live:
            x.dot(540 - w / 2 + 40, top + 51, 10, WHITE, .35 + .65 * (t % 1 < .5))
        x.text(label, 540 + (16 if live else 0), top + 66, 38, WHITE, outline=0, shadow=False)
        x.digits(text, 540, top + 174, hud.get('size', 88), PALETTE[hud.get('color', 'white')])
        x.text(hud.get('unit', ''), 540, top + 224, 36, (.86, .9, .97), family='Fira Sans SemiBold', outline=.14, shadow=False, fit=820)
        bar = hud.get('bar')
        if bar:
            u = cl(bar['rate'] * t / bar['of']) if 'rate' in bar else cl(value / bar['of'])
            x.pill(140, top + 252, 800, 12, WHITE, .22)
            x.pill(140, top + 252, max(12, 800 * u), 12, GOLD, 1)
            x.glow(140 + max(6, 800 * u), top + 258, 34, GOLD, .9)
            x.text(bar['a'], 140, top + 300, 28, GOLD, align='l', shadow=False)
            x.text(bar['b'], 940, top + 300, 28, SKY, align='r', shadow=False)

    def _caption_draw(self, x, t):
        for a, b, text in self.captions:
            if a <= t < b:
                words = [(w, i % 2 == 1) for i, w in enumerate(text.split('*')) if w]
                size = min(76, 76 * 900 / sum(x.width(w, 76) for w, _ in words))
                size *= .86 + .14 * eo((t - a) / .12)
                at = 540 - sum(x.width(w, size) for w, _ in words) / 2
                for w, strong in words:
                    x.text(w, at, CAPTION_Y, size, GOLD if strong else WHITE, align='l', outline=.17)
                    at += x.width(w, size)

    # --- cover --------------------------------------------------------------
    def cover(self, path):
        """A designed poster, not a random frame: one subject, two or three huge words."""
        spec = self.episode['cover']
        if 'scene' in spec:                              # composed for the poster
            at = spec.get('at_time', 5.)
            picture = SCENES[spec['scene']]([Shot(0., 1e-3, spec.get('p', {}))]).draw(at)
        else:
            s = self.shots[spec.get('shot', 0)]
            picture = self.scene(mix(s['t0'], s['t1'], .5)).draw(mix(s['t0'], s['t1'], spec.get('u', .7)))
        for prop in spec.get('props', []):
            icon(picture, prop['shape'], prop.get('x', 540), prop.get('y', 1300), prop.get('size', 400), 1., spec.get('at_time', 5.))
        picture.s.flush()
        z = spec.get('zoom', 1.)
        move = np.float32([[z, 0, 540 - spec.get('cx', 540) * z], [0, z, spec.get('to', 1240) - spec.get('cy', 1240) * z]])
        base = cv2.warpAffine(picture.b, move, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        base[:, :, 3] = 255
        x = Canvas(np.ascontiguousarray(base))
        c = x.c
        lines = spec['lines']
        sizes = [min(300, 300 * 1000 / x.width(line, 300)) for line in lines]
        block = sum(z * .98 for z in sizes)
        top = spec.get('y', 400)
        g = C.LinearGradient(0, top - 240, 0, top + block + 260)
        for stop, a in ((0, 0), (.25, spec.get('shade', .34)), (.72, spec.get('shade', .34)), (1, 0)):
            g.add_color_stop_rgba(stop, .01, .01, .04, a)
        c.set_source(g)
        c.rectangle(0, top - 240, W, block + 500)
        c.fill()
        y = top
        for i, (line, size) in enumerate(zip(lines, sizes)):
            y += size * .90
            x.text(line, 540, y, size, GOLD if i == spec.get('gold', len(lines) - 1) else WHITE, outline=.07)
            y += size * .08
        x.pill(380, top - 130, 320, 74, (1, .24, .18), 1)
        x.text('FACTSHOCK', 540, top - 76, 50, WHITE, outline=0, shadow=False)
        x.s.flush()
        cv2.imwrite(str(path), x.b[:, :, :3], [cv2.IMWRITE_JPEG_QUALITY, 90])

    def cues(self):
        """Moments for the sound designer."""
        out = [(t0, 'cut') for t0, _ in self.scenes[1:]]
        for _, scene in self.scenes:
            out += scene.events()
        for s in self.shots:
            if s['spec'].get('big'):
                out.append((s['voice'] + s['length'] * s['spec']['big'].get('when', .3), 'hit'))
            for name in s['spec'].get('sfx', []):
                out.append((s['t0'], name))
        return sorted(out, key=lambda e: e[0])


def figure(value, places=0):
    if value >= 1e18:
        return f'{value:.1e}'
    if places:
        return f'{value:,.{places}f}'
    whole = round(value)                                 # 29,999,999.9999 is a rounding error, 29,999,999.4 is not
    return f'{int(whole if abs(value - whole) <= max(1e-6, abs(value) * 1e-9) else value):,}'


def _part(job):
    episode, lengths, start, stop, path = job
    film = Film(episode, lengths)
    partial = str(path) + '.tmp.mp4'
    command = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-threads', '1', partial]
    p = subprocess.Popen(command, stdin=subprocess.PIPE)
    for i in range(start, stop):
        p.stdin.write(cv2.cvtColor(film.frame(i / FPS), cv2.COLOR_BGRA2RGB).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError('Encoding failed')
    os.replace(partial, path)
    return str(path)


def render(episode, lengths, folder, audio, target):
    """Draw in parallel, join without re-encoding, add the finished mix."""
    folder = Path(folder)
    film = Film(episode, lengths)
    frames = round(film.total * FPS)
    workers = max(1, os.cpu_count() or 1)
    os.environ['OMP_NUM_THREADS'] = '1'
    pieces = workers * 3
    edges = [frames * i // pieces for i in range(pieces + 1)]
    jobs = [(episode, lengths, a, b, folder / f'part{i:02d}.mp4') for i, (a, b) in enumerate(zip(edges, edges[1:]))]
    # Fresh processes: a forked copy of a process that has used OpenMP can hang for ever.
    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context('spawn')) as pool:
        parts = list(pool.map(_part, jobs))
    listing = folder / 'parts.txt'
    listing.write_text(''.join(f"file '{Path(p).resolve()}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-i', str(audio), '-map', '0:v', '-map', '1:a',
                    '-c', 'copy', '-t', f'{film.total:.4f}', '-movflags', '+faststart', '-metadata:s:a:0', 'language=eng', str(target)], check=True)
    for p in parts:
        os.unlink(p)
    return film


def stills(episode, lengths, times, path, columns=5):
    film = Film(episode, lengths)
    rows = [cv2.resize(film.frame(min(t, film.total - .3))[:, :, :3], (432, 768), interpolation=cv2.INTER_AREA) for t in times]
    while len(rows) % columns:
        rows.append(np.zeros_like(rows[0]))
    cv2.imwrite(str(path), np.vstack([np.hstack(rows[i:i + columns]) for i in range(0, len(rows), columns)]))


def enliven(episode, lengths):
    """Find lines whose picture barely differs from the line before and give them an alternating punch-in."""
    episode = json.loads(json.dumps(episode))
    for s in episode['shots']:
        s.pop('zoom', None)
    film = Film(episode, lengths, strict=False)
    last, count = None, 0
    for s in film.shots:
        t = s['t0'] + (s['t1'] - s['t0']) * .8
        x = film.scene(t).draw(t)
        x.s.flush()
        view = cv2.resize(x.b[400:1400, :, :3], (54, 50), interpolation=cv2.INTER_AREA).astype(np.float32)
        fresh = last is None or abs(view - last).mean() > 2.5 or any(abs(t0 - s['t0']) < 1e-6 for t0, _ in film.scenes)
        count = 0 if fresh else count + 1
        if count % 3:
            s['spec']['zoom'] = PUNCH.get(s['spec']['scene'], (1.16, 1.30))[count % 3 - 1]
        last = view
    for spec, s in zip(episode['shots'], film.shots):
        if 'zoom' in s['spec']:
            spec['zoom'] = s['spec']['zoom']
    return episode


def guess(episode):
    """Line lengths estimated from the text. Good enough for stills and tests."""
    return [max(.7, len(s['say'].replace('*', '').replace('|', ' ')) / 15.5) for s in episode['shots']]
