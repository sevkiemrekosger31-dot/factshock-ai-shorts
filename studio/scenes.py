"""Eight reusable scenes. Every shot supplies target values, the scene glides between them."""
import ctypes as ct
import math

import cv2
import numpy as np

from .draw import (C, CLOUDS, EARTH, G, GOLD, GREEN, H, RED, SKY, W, WHITE, Canvas, PALETTE, cl, eo, f, floats,
                   logmix, mix, ptr, sg, sky, ss, win)

C_KM = 299792.458


class Shot:
    def __init__(self, t0, t1, p):
        self.t0, self.t1, self.p = t0, t1, p


class Scene:
    def __init__(self, shots):
        self.shots = shots
        self.setup = {}
        for s in shots:
            for k, v in s.p.items():
                self.setup.setdefault(k, v)

    def shot(self, t):
        for s in reversed(self.shots):
            if t >= s.t0 - 1e-6:
                return s
        return self.shots[0]

    def val(self, name, t, default=0., log=False):
        """Value of a key at time t, easing from the previous shot's target."""
        first = self.shots[0].p
        now = first.get('from', {}).get(name, first.get(name, default))
        for s in self.shots:
            if t < s.t0 - 1e-6 or name not in s.p:
                continue
            target = s.p[name]
            if target == now:
                continue
            span = s.t1 - s.t0
            move = s.p.get('move', min(1.7, span * .7)) + 1e-6
            u = cl((t - s.t0) / move) if s.p.get('steady') else ss((t - s.t0) / move)
            now = logmix(now, target, u) if log and now > 0 and target > 0 else mix(now, target, u)
        return now

    def since(self, name, t):
        """Seconds since the first shot that switches a flag on, or -1."""
        for s in self.shots:
            if s.p.get(name) and t >= s.t0:
                return t - s.t0
        return -1.

    def taken(self, t, a, b):
        """Is a headline using this strip of the screen? The film overrides this."""
        return False

    def events(self):
        return []


class Sun(Scene):
    KM = 695700.

    def draw(self, t):
        r = self.val('r', t, 900., True)
        bright = self.val('bright', t, 1.)
        top = self.val('top', t, 1040.)
        x = Canvas(sky(1.05, 0, -t * 5))
        x.sun(540, top + r, r, t, bright)
        px = r / self.KM * C_KM
        age = self.since('launch', t)
        if age >= 0:
            x.beam(540, top, 540, top - px * age, 11, 1, 1500)
            x.glow(540, top, 520, (1, .9, .6), max(0, 1 - age / .35))
        if self.shot(t).p.get('earth'):
            e = 6371 / self.KM * r
            y = top - 110
            x.world('earth', 850, y, e + 1.2, lon=.24, light=(-.1, -.2, 1))
            x.ring(850, y, max(26, e + 12), SKY, .95, 3.5)
            x.text('Earth, to scale', 850, y - max(26, e + 12) - 16, 34, SKY, family='Fira Sans SemiBold', outline=.16)
        return x

    def events(self):
        return [(s.t0, 'launch') for s in self.shots if s.p.get('launch')]


class Globe(Scene):
    LAP = 40075.017

    def draw(self, t):
        r = self.val('r', t, 300., True)
        y = self.val('y', t, 930.)
        lon = self.val('lon', t, .26) + self.val('spin', t, .006) * t
        lat = self.val('lat', t, .42)
        dark = self.val('dark', t, 0.)
        kind = self.shot(t).p.get('kind', self.setup.get('kind', 'earth'))
        x = Canvas(sky(1.2, t * 4, 0))
        speed = self.setup.get('speed_kms')
        age = self.since('orbit', t)
        fade = 1. if self.shot(t).p.get('orbit') else 0.
        if age >= 0 and fade and speed:
            self._orbit(x, 540, y, r, age * speed / self.LAP * 2 * math.pi, False)
        light = (mix(.55, -.9, dark), .42, mix(.75, -.45, dark))
        night = self.val('night', t, 0.)
        if night:
            light = tuple(mix(a, b, night) for a, b in zip(light, (-.80, .52, -.26)))
        x.world(kind, 540, y, r, t, lon=lon, lat=lat, light=light, spin=.002 * t)
        if age >= 0 and fade and speed:
            self._orbit(x, 540, y, r, age * speed / self.LAP * 2 * math.pi, True)
        self._pins(x, t, 540, y, r, lon, lat)
        rate = self.val('flashes', t, 0.)
        if rate > 0:
            self._flashes(x, 540, y, r, t, rate)
        wraps = self.val('wraps', t, 0.)
        if wraps > 0:
            for i in range(int(math.ceil(wraps))):
                part = cl(wraps - i)
                for front in (False, True):
                    if front:
                        self._loop(x, 540, y, r * (1.05 + .035 * i), i, part)
        return x

    @staticmethod
    def project(cx, cy, r, lon, lat, place):
        """Screen position of a [latitude, longitude] pair on the drawn globe."""
        a, b = math.radians(place[0]), math.radians(place[1] - (lon - .5) * 360)
        gx, gy, gz = math.cos(a) * math.sin(b), math.sin(a), math.cos(a) * math.cos(b)
        yy, zz = gy * math.cos(lat) - gz * math.sin(lat), gy * math.sin(lat) + gz * math.cos(lat)
        return cx + gx * r, cy - yy * r, zz

    def _pins(self, x, t, cx, cy, r, lon, lat):
        shot = self.shot(t)
        c = x.c
        path = shot.p.get('path')
        if path:                                       # a route that fills in as `along` goes from 0 to 1
            u = self.val('along', t, 0.)
            pts = [self.project(cx, cy, r * 1.004, lon, lat, [mix(path[0][k], path[1][k], i / 60) + (0 if k else shot.p.get('bow', 0) * math.sin(i / 60 * math.pi)) for k in (0, 1)])
                   for i in range(61)]
            for i in range(60):
                if pts[i][2] < 0:
                    continue
                on = i / 60 < u
                c.set_source_rgba(*(GOLD if on else WHITE), 1 if on else .35)
                c.set_line_width(11 if on else 5)
                c.set_line_cap(C.LINE_CAP_ROUND)
                c.move_to(*pts[i][:2])
                c.line_to(*pts[i + 1][:2])
                c.stroke()
            if 0 < u < 1:
                px, py, _ = pts[min(60, int(u * 60))]
                x.glow(px, py, 90, GOLD, .9)
                x.dot(px, py, 12, WHITE)
        flash = shot
        if shot.p.get('hold'):                         # keep an earlier flash burning across several lines
            flash = next((s for s in reversed(self.shots) if s.p.get('bolt') and s.t0 <= t), shot)
        bolt = flash.p.get('bolt')
        if bolt:
            age = t - flash.t0
            u = 1. if flash.p.get('bolt_time', 1.4) < .05 else cl(age / flash.p.get('bolt_time', 1.4))
            rng = np.random.default_rng(5)
            jag = rng.normal(size=(90, 2)) * .55
            for branch in range(9):
                pts, start = [], int(rng.random() * 60) if branch else 0
                count = 90 if not branch else 16
                side = rng.choice([-1, 1]) * (.06 + .05 * rng.random())
                for i in range(count):
                    v = (start + i) / 89
                    if v > u:
                        break
                    drift = i * side if branch else 0
                    pts.append(self.project(cx, cy, r * 1.01, lon, lat,
                                            [mix(bolt[0][0], bolt[1][0], v) + jag[(start + i) % 90][0] * .28, mix(bolt[0][1], bolt[1][1], v) + jag[(start + i) % 90][1] * .5 + drift]))
                flick = .72 + .28 * math.sin(t * 34 + branch * 2)
                for w, a, col in ((34, .13, (.5, .62, 1)), (13, .40, (.66, .78, 1)), (5 if not branch else 3, 1, (1, 1, 1))):
                    c.save()
                    c.set_operator(C.OPERATOR_ADD)
                    c.set_line_join(C.LINE_JOIN_ROUND)
                    c.new_path()
                    for p in pts:
                        c.line_to(*p[:2])
                    c.set_source_rgba(*col, a * flick * (.6 if branch else 1))
                    c.set_line_width(w * (.6 if branch else 1))
                    c.stroke()
                    c.restore()
                if pts and not branch:
                    x.glow(*pts[-1][:2], 230, (.6, .74, 1), .8 * flick)
                    for k in range(16):                  # the storm lights up from inside
                        i = int(rng.random() * 90)
                        dx, dy, size, phase = rng.normal(0, 95), rng.normal(0, 80), 120 + 170 * rng.random(), rng.random() * 9
                        if i < len(pts):
                            x.glow(pts[i][0] + dx, pts[i][1] + dy, size, (.42, .50, .95), .42 * max(0, math.sin(t * (5 + phase) + phase)) ** 2)
        for p in shot.p.get('pins', []):
            px, py, z = self.project(cx, cy, r, lon, lat, p['at'])
            k = sg(t, shot.t0 + p.get('delay', 0), .2)
            if z < .05 or k <= 0:
                continue
            colour = PALETTE[p.get('color', 'white')]
            x.glow(px, py, 60, colour, .7 * k)
            x.dot(px, py, 13, colour, k)
            side = p.get('side', 'r')
            size = p.get('size', 50)
            tx, ty = px + (28 if side == 'r' else -28 if side == 'l' else 0), py + (18 if side in 'lr' else -34 if side == 't' else 66)
            half = x.width(p['name'], size) / 2
            if side in 'tb':
                tx = cl(tx, half + 40, W - half - 40)
            x.text(p['name'], tx, ty, size, colour, k, align=dict(r='l', l='r').get(side, 'c'))

    def _point(self, cx, cy, r, a, tilt=.34, rot=-.42):
        u, v = math.cos(a) * r, math.sin(a) * r * tilt
        return cx + u * math.cos(rot) - v * math.sin(rot), cy + u * math.sin(rot) + v * math.cos(rot), math.sin(a)

    def _orbit(self, x, cx, cy, r, h, front):
        c, rr, n = x.c, r * 1.16, 64
        c.save()
        c.set_line_cap(C.LINE_CAP_BUTT)
        c.set_operator(C.OPERATOR_ADD)
        tail = self.setup.get('tail', 3.6)
        for i in range(n):
            a = h - (n - i) / n * tail
            p, q = self._point(cx, cy, rr, a), self._point(cx, cy, rr, a + tail * 1.04 / n)
            if (p[2] > 0) != front:
                continue
            k = (i / n) ** 1.6
            for width, shade, col in ((26, .30, (1, .8, .38)), (8, 1, (1, .97, .85))):
                c.set_source_rgba(*col, k * shade)
                c.set_line_width(width)
                c.move_to(*p[:2])
                c.line_to(*q[:2])
                c.stroke()
        c.restore()
        p = self._point(cx, cy, rr, h)
        if (p[2] > 0) == front:
            x.glow(p[0], p[1], 100, (1, .86, .5), .7)
            x.glow(p[0], p[1], 36, (1, 1, .95), 1)

    def _loop(self, x, cx, cy, r, i, part):
        c, n = x.c, int(90 * part)
        rot, tilt = -.42 + i * .33, .30 + .05 * (i % 3)
        for k in range(n):
            a = math.pi + k / 90 * 2 * math.pi
            p, q = self._point(cx, cy, r, a, tilt, rot), self._point(cx, cy, r, a + 2 * math.pi / 88, tilt, rot)
            if p[2] < 0 and math.hypot(p[0] - cx, p[1] - cy) < r / (1.05 + .035 * i):
                continue
            c.set_source_rgba(1, .30, .26, .95 if p[2] > 0 else .35)
            c.set_line_width(9 if p[2] > 0 else 5)
            c.move_to(*p[:2])
            c.line_to(*q[:2])
            c.stroke()

    def _flashes(self, x, cx, cy, r, t, rate):
        rng = np.random.default_rng(77)
        total = int(rate * (t + .35)) + 1
        spots = rng.random((max(total, 1) + 1, 3))
        for i in range(max(0, int(rate * (t - .35))), total):
            born = i / rate
            age = t - born
            if 0 <= age < .35:
                a, b = spots[i % len(spots)][0] * 6.283, math.sqrt(spots[i % len(spots)][1]) * .93
                k = (1 - age / .35) * (.6 + .4 * math.sin(age * 90))
                px, py = cx + math.cos(a) * b * r, cy + math.sin(a) * b * r
                x.glow(px, py, 46, (.62, .74, 1), k)
                x.glow(px, py, 15, (1, 1, 1), k)

    def events(self):
        out = []
        for s in self.shots:
            speed = self.setup.get('speed_kms')
            if s.p.get('bolt'):
                out += [(s.t0, 'launch'), (s.t0 + s.p.get('bolt_time', 1.4), 'thud')]
            out += [(s.t0 + p.get('delay', 0), 'mark') for p in s.p.get('pins', [])]
            if s.p.get('orbit') and speed and speed / self.LAP > 1:
                lap, k = self.LAP / speed, 0
                while s.t0 + k * lap < s.t1 - .3:
                    out.append((s.t0 + k * lap, 'lap', k))
                    k += 1
        return out


class Span(Scene):
    """A straight line at true scale. Units are free: miles or years."""

    def axis(self, t):
        lo = self.val('lo', t, 0.)
        hi = lo + self.val('width', t, 1., True)
        y0, y1 = self.setup.get('y0', 1236), self.setup.get('y1', 516)
        return lambda v: y0 + (y1 - y0) * (v - lo) / (hi - lo), (y0 - y1) / (hi - lo)

    def draw(self, t):
        where, px = self.axis(t)
        x = Canvas(sky(1.0, 0, 0))
        axis_x = self.setup.get('x', 540)
        bodies = self.setup.get('bodies', [])
        shown = [b for b in bodies if b.get('from_shot', 0) <= self.index(t)]
        ends = [self.place(b, t) for b in bodies]
        x.dashed(axis_x, where(min(ends)), axis_x, where(max(ends)), .26, 3, (3, 13))
        light = self.setup.get('light', (-.5, .3, .8))
        taken = []
        self._fill(x, t, where, px, axis_x)
        for b in shown:
            y, r = where(self.place(b, t)), b.get('r', 0) * px
            if not -900 < y < H + 900:
                continue
            seen = sg(t, self.starts(b.get('from_shot', 0)), .35)
            if b.get('min') and b.get('kind'):
                r = max(r, b['min'])
            if b.get('kind') and r >= 3:
                x.world(b['kind'], axis_x, y, r, t, lon=b.get('lon', .26), light=light)
            else:
                colour = PALETTE.get(b.get('color', 'white'))
                x.glow(axis_x, y, 60, colour, .55 * seen)
                x.dot(axis_x, y, 9, colour, seen)
            if b.get('name') and all(abs(y - other) > 40 for other in taken):
                taken.append(y)
                side = b.get('side', 'r')
                gap = max(34, r + 26)
                tx = axis_x + gap if side == 'r' else axis_x - gap
                size = b.get('size', 48)
                x.text(b['name'], tx, y + size * .36, size, PALETTE.get(b.get('color', 'white')), seen,
                       align='l' if side == 'r' else 'r', fit=1040 - tx if side == 'r' else tx - 40)
                if b.get('note'):
                    x.text(b['note'], tx, y + size * .36 + 42, 32, (.86, .9, .97), seen, family='Fira Sans SemiBold',
                           align='l' if side == 'r' else 'r', outline=.16, shadow=False)
        self._bracket(x, t, where, axis_x)
        self._traveller(x, t, where, px, axis_x)
        return x

    def place(self, b, t):
        return self.val(b['at'], t, 0.) if isinstance(b['at'], str) else b['at']

    def index(self, t):
        return max(i for i, s in enumerate(self.shots) if t >= s.t0 - 1e-6 or i == 0)

    def starts(self, i):
        return self.shots[min(i, len(self.shots) - 1)].t0

    def _fill(self, x, t, where, px, axis_x):
        """Drop bodies nose to tail into the gap, one after another."""
        for s in self.shots:
            rows = s.p.get('fill')
            if not rows or t < s.t0:
                continue
            at = s.p.get('fill_from', 0.)
            step = (s.t1 - s.t0) * .86 / len(rows)
            for i, b in enumerate(rows):
                k = 1. if s.p.get('settled') else eo((t - s.t0 - i * step) / .45)
                centre = at + b['r']
                at += 2 * b['r']
                if k <= 0:
                    continue
                y, r = where(centre), b['r'] * px
                dx = (1 - k) * (720 if i % 2 else -720)
                x.world(b['kind'], axis_x + dx, y, r, t, light=(-.5, .3, .8))
                big = r > 60
                side = 1 if i % 2 == 0 else -1
                if r < b.get('hide', 13):
                    continue
                x.text(b['name'], axis_x + side * (r * (2.3 if b['kind'] == 'saturn' else 1) + 24) + dx, y + 13, 40 if big else 34,
                       WHITE, k, align='l' if side > 0 else 'r')

    def _bracket(self, x, t, where, axis_x):
        for s in self.shots:
            b = s.p.get('bracket')
            if not b:
                continue
            hold = s.t1 + (99 if b.get('keep') else 0)
            k = win(t, s.t0 + b.get('delay', .1), hold - .15, .25)
            if k <= 0:
                continue
            y0, y1 = where(b['a']), where(b['b'])
            left = b.get('side', 'l') == 'l'
            bx = axis_x - b.get('gap', 120) if left else axis_x + b.get('gap', 120)
            end = mix(y0, y1, eo((t - s.t0 - .1) / .8))
            colour = PALETTE[b.get('color', 'gold')]
            tick = 18 if left else -18
            c = x.c
            c.set_source_rgba(*colour, k)
            c.set_line_width(5)
            c.move_to(bx + tick, y0)
            c.line_to(bx, y0)
            c.line_to(bx, end)
            c.line_to(bx + tick, end)
            c.stroke()
            room = bx - 60 if left else 1020 - bx
            my = (y0 + y1) / 2
            x.text(b['text'], bx - 26 if left else bx + 26, my + 40, b.get('size', 120), colour, k, align='r' if left else 'l',
                   outline=.09, fit=room)
            if b.get('sub'):
                x.text(b['sub'], bx - 26 if left else bx + 26, my + 96, 42, WHITE, k, align='r' if left else 'l', fit=room)

    def _traveller(self, x, t, where, px, axis_x):
        for s in self.shots:
            g = s.p.get('go')
            if not g or t < s.t0 + g.get('delay', 0):
                continue
            last = self.shots[-1].t1 if g.get('keep', True) else s.t1
            if t > last:
                continue
            began = 0. if g.get('from_start') else s.t0 + g.get('delay', 0)
            at = min(g['a'] + g['speed'] * (t - began), g['b']) if g['b'] >= g['a'] else max(g['a'] - g['speed'] * (t - began), g['b'])
            y0, y1 = where(g['a']), where(at)
            if g.get('who', 'beam') == 'beam':
                x.beam(axis_x, y0, axis_x, y1, 7, 1, 900, .8)
            else:
                x.glow(axis_x, y1, 90, SKY, .8)
                x.dot(axis_x, y1, 11, WHITE)
            if at == g['b']:
                done = t - began - abs(g['b'] - g['a']) / g['speed']
                x.glow(axis_x, y1, 300, (1, .92, .7), max(0, 1 - done / .5))
                if done < .8:
                    x.ring(axis_x, y1, 14 + done * 260, (1, .9, .6), 1 - done / .8, 5)
            if g.get('label') and t < s.t1:
                x.text(g['label'], axis_x - 40, y1 - 4, 36, WHITE, sg(t, s.t0 + .2), align='r')
            if g.get('watch'):
                x.digits(f"{min(t - began, abs(g['b'] - g['a']) / g['speed']):.2f} s", 270, 720, 116, GOLD if at == g['b'] else WHITE)

    def events(self):
        out = []
        for s in self.shots:
            g = s.p.get('go')
            if g and not g.get('from_start'):
                t0 = s.t0 + g.get('delay', 0)
                out.append((t0, 'launch'))
                arrive = t0 + abs(g['b'] - g['a']) / g['speed']
                if arrive < self.shots[-1].t1:
                    out.append((arrive, 'arrive'))
            if s.p.get('fill'):
                step = (s.t1 - s.t0) * .86 / len(s.p['fill'])
                out += [(s.t0 + i * step + .2, 'pop', i) for i in range(len(s.p['fill']))]
            if s.p.get('bracket'):
                out.append((s.t0 + .1, 'ping'))
        return out


class Orbs(Scene):
    """True relative sizes on one floor, camera pulling back (or pushing in)."""
    FLOOR = 1262

    def layout(self):
        if not hasattr(self, 'spots'):
            self.spots, at, last = [], 0., None
            for b in self.setup['bodies']:
                if last is not None:
                    at += last * 1.12 + b['r'] * (1.12 if b['kind'] != 'saturn' else 1.5)
                self.spots.append(at)
                last = b['r'] * (1.35 if b['kind'] == 'saturn' else 1)
        return self.spots

    def camera(self, t):
        spots, bodies = self.layout(), self.setup['bodies']
        fit = lambda i, p: p.get('px', 300.) / bodies[i]['r']
        first = self.shots[0].p
        i0 = first.get('from', {}).get('focus', first.get('focus', 0))
        s, x = fit(i0, first), spots[i0]
        cur = i0
        for shot in self.shots:
            if t < shot.t0 - 1e-6 or not ('focus' in shot.p or 'px' in shot.p):
                continue
            j = shot.p.get('focus', cur)
            target = fit(j, shot.p)
            if j == cur and abs(target / s - 1) < 1e-6:
                continue
            u = ss((t - shot.t0) / shot.p.get('move', min(2.6, (shot.t1 - shot.t0) * .75)))
            s1 = logmix(s, target, u)
            if target > s:                               # moving in: keep the target on screen
                x = spots[j] - mix((spots[j] - x) * s, 0, u) / s1
            else:                                        # pulling back: keep what we are leaving on screen
                x = spots[cur] - mix((spots[cur] - x) * s, (spots[cur] - spots[j]) * target, u) / s1
            s, cur = s1, j if u >= 1 else cur
            if u < 1:
                break
        return s, x

    def draw(self, t):
        s, cx = self.camera(t)
        drop = self.val('drop', t, 0.)
        cx -= self.val('shift', t, 0.) / s
        bodies, spots = self.setup['bodies'], self.layout()
        x = Canvas(sky(1.0 + .1 * math.log10(1 + s * 1e-3), (cx * s * .02) % 300, 0))
        order = sorted(range(len(bodies)), key=lambda i: -bodies[i]['r'])
        for i in order:
            b = bodies[i]
            r = b['r'] * s
            px = 540 + (spots[i] - cx) * s
            if r < 1.2 or px - r * 2.4 > W or px + r * 2.4 < 0:
                if r < 1.2 and -40 < px < W + 40:
                    x.dot(px, self.FLOOR - 2, 2.5, WHITE, .9)
                continue
            y = self.FLOOR - r + drop
            x.world(b['kind'], px, y, r, t, lon=b.get('lon', .26), light=(-.45, .4, .8))
            size = cl(r * .24, 26, 64)
            if r > 14 and r < 1500 and -60 < px < W + 60 and b.get('name'):
                x.text(b['name'], cl(px, 150, W - 150), max(y - r - 26 - size * .3, 520), size, WHITE, 0 if self.taken(t, 520, 700) or self.shot(t).p.get('orbits') else cl((r - 14) / 14))

        for o in self.shot(t).p.get('orbits', []):
            i, k = o['of'], sg(t, self.shot(t).t0 + o.get('delay', 0), .3)
            px, py, r = 540 + (spots[i] - cx) * s, self.FLOOR - bodies[i]['r'] * s + drop, o['r'] * s
            x.ring(px, py, r, PALETTE[o.get('color', 'white')], .95 * k, 5)
            x.text(o['name'], px, py - r - 14, o.get('size', 38), PALETTE[o.get('color', 'white')], k)
        return x

    def events(self):
        out = [(s.t0 + o.get('delay', 0), 'mark') for s in self.shots for o in s.p.get('orbits', [])]
        return out + [(s.t0 + .1, 'pull') for s in self.shots[1:] if 'focus' in s.p]


SKY_STOPS = [(-1, (0, 0, 0)), (0, (238, 204, 150)), (9000, (226, 170, 98)), (36000, (176, 104, 40)), (70000, (96, 44, 14)),
             (140000, (34, 14, 6)), (330000, (12, 6, 5)), (9e9, (9, 5, 4))]
SEA_STOPS = [(0, (196, 160, 48)), (120, (164, 116, 18)), (660, (104, 60, 6)), (1700, (56, 28, 3)), (3300, (24, 11, 2)),
             (12000, (11, 5, 2)), (40000, (8, 3, 2)), (9e9, (6, 3, 2))]
ROCK_STOPS = [(0, (46, 74, 104)), (400, (38, 58, 84)), (6000, (34, 44, 66)), (20000, (30, 34, 62)), (42000, (26, 30, 84)),
              (180000, (20, 34, 130)), (9e9, (30, 70, 220))]


class Plunge(Scene):
    """Vertical trip. Feet above zero are sky, feet below are sea or rock."""

    def __init__(self, shots):
        super().__init__(shots)
        a = np.zeros((1200, 540), np.float32)
        G.plate(ptr(a), 540, 1200, f(.013), f(.030), f(5.), 5)
        # Blend the seam so the plate can scroll forever.
        ramp = np.linspace(0, 1, 200, dtype=np.float32)[:, None]
        a[:200] = a[:200] * ramp + a[-200:] * (1 - ramp)
        a = a[:1000]
        self.plate = cv2.resize(np.clip((a - .47) * 2.2, -1, 1), (W, 2000), interpolation=cv2.INTER_LINEAR)
        self.rng = np.random.default_rng(4).random((150, 4))

    def draw(self, t):
        at = self.val('at', t, 0., bool(self.setup.get('stack')))
        view = self.val('view', t, 1500., True)         # feet per 1000 px
        ground = self.setup.get('env', 'sea')
        mid = self.setup.get('mid', 880)
        ys = np.arange(H, dtype=np.float32)
        feet = at + (mid - ys) * view / 1000
        up = np.stack([np.interp(np.maximum(feet, 0), [s[0] for s in SKY_STOPS], [s[1][i] for s in SKY_STOPS]) for i in range(3)], 1)
        stops = SEA_STOPS if ground == 'sea' else ROCK_STOPS
        down = np.stack([np.interp(np.maximum(-feet, 0), [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], 1)
        col = np.where((feet >= 0)[:, None], up, down)
        base = np.repeat(col[:, None, :], W, 1).astype(np.float32)
        travel = -at / view * 1000
        roll = int(travel * .9) % 2000
        tex = np.roll(self.plate, -roll, 0)[:H]
        amount = np.where(feet >= 0, np.interp(np.maximum(feet, 0), [0, 5000, 18000, 45000, 60000], [.05, .30, .34, .10, 0]),
                          .16 if ground == 'sea' else .46)[:, None]
        base *= (1 + tex * amount)[..., None]
        if ground == 'rock':
            seams = np.abs(((feet * 1000 / view) + tex[:, :].mean(1) * 60) % 210 - 105) < 2.2
            base[(feet < 0) & seams] *= .72
        img = np.empty((H, W, 4), np.uint8)
        img[:, :, :3] = np.clip(base, 0, 255)
        img[:, :, 3] = 255
        high = ss((at - 60000) / 200000)
        if high > .02:
            stars = sky(1., 0, 0)
            cv2.scaleAdd(stars, float(high), img, img)
            img[:, :, 3] = 255
        x = Canvas(np.ascontiguousarray(img))
        self._life(x, t, at, view, mid, ground)
        surface = mid + at * 1000 / view
        if -60 < surface < H + 60:
            c = x.c
            if ground == 'sea':
                for k in range(3):
                    c.new_path()
                    c.move_to(0, surface + k * 9)
                    for i in range(0, W + 30, 30):
                        c.line_to(i, surface + k * 9 + 7 * math.sin(i * .012 + t * (1.4 + k * .4) + k))
                    c.set_source_rgba(1, 1, 1, .75 - k * .22)
                    c.set_line_width(6 - k)
                    c.stroke()
            else:
                x.poly([(0, surface), (W, surface), (W, surface + 14), (0, surface + 14)], (.30, .52, .22))
        if self.setup.get('floor'):
            bed = mid + (at + self.setup['floor']) * 1000 / view
            if bed < H:
                pts = [(0, H + 20)] + [(i, bed + 16 * math.sin(i * .011) + 9 * math.sin(i * .031 + 1)) for i in range(0, W + 40, 40)] + [(W, H + 20)]
                x.poly(pts, (.23, .19, .17))
        for m in self.setup.get('marks', []):
            self._mark(x, t, m, mid + (at - m['at']) * 1000 / view, 1000 / view)
        if self.setup.get('stack'):
            base, tip = mid + at * 1000 / view, mid
            c = x.c
            g = C.LinearGradient(440, 0, 640, 0)
            for stop, v in ((0, .62), (.35, 1), (1, .55)):
                g.add_color_stop_rgb(stop, v, v, v * .97)
            c.set_source(g)
            c.rectangle(440, tip, 200, min(H + 40, base) - tip)
            c.fill()
            pitch = max(5, min(26, 1000 / view * .4))
            for k in range(int((min(H, base) - tip) / pitch) + 1):
                c.set_source_rgba(.1, .12, .18, .22)
                c.rectangle(440, tip + k * pitch, 200, 1.6)
                c.fill()
            x.glow(540, tip, 190, (1, .95, .7), .7)
        hole = self.setup.get('shaft')
        if hole:
            top, end = mid + (at - 0) * 1000 / view, mid + (at + min(hole, max(0, -at + 1e-6) if at > -hole else hole)) * 1000 / view
            if end > top:
                x.poly([(531, max(-20, top)), (549, max(-20, top)), (549, min(H, end)), (531, min(H, end))], (.02, .02, .04))
                x.glow(540, min(H, end), 120, (1, .7, .3), .9)
        self._ruler(x, at, view, mid)
        return x

    def _life(self, x, t, at, view, mid, ground):
        depth = -at
        shift = at / view * 1000
        for a, b, d, e in self.rng:
            px = a * W + 18 * math.sin(t * .8 + b * 9)
            py = (b * 2300 + shift * (.35 + .6 * d) + (-t * 90 if ground == 'sea' and depth < 900 else t * 14)) % 2100 - 90
            feet = at + (mid - py) * view / 1000
            if ground == 'sea' and feet < 0:
                x.dot(px, py, 1.4 + 3.2 * d, (.8, .95, 1), .10 + .28 * e)
            elif feet > 0 and feet < 40000 and d > .75:
                x.dot(px, py, 2, WHITE, .25)

    def _mark(self, x, t, m, y, scale):
        if not -700 < y < H + 700:
            return
        if m.get('shape'):
            size = m.get('feet', 100) * scale
            if m.get('top') and not 40 < size < 1700:
                return
            icon(x, m['shape'], m.get('x', 540), y, size, scale, t)
            if m.get('top'):                              # name the object itself, not a height
                tx = cl(m.get('x', 540), 200, W - 200)
                size *= .24 if m['shape'] in ('whale', 'shark', 'sub', 'ship', 'plane') else 1
                if self.taken(t, y - size - 120, y - size - 20):
                    return
                x.text(m['name'], tx, y - size - (68 if m.get('note') else 26), 46, PALETTE.get(m.get('color', 'white')), 1, fit=460)
                if m.get('note'):
                    x.text(m['note'], tx, y - size - 26, 34, (.9, .95, 1), 1, family='Fira Sans SemiBold', outline=.16, shadow=False)
                return
        k = cl(1 - abs(y - 880) / 900) ** .5
        colour = PALETTE.get(m.get('color', 'white'))
        c = x.c
        if self.setup.get('shaft'):                      # the borehole runs down the middle, so labels sit beside it
            c.set_source_rgba(*colour, .85 * k)
            c.set_line_width(4)
            c.move_to(556, y)
            c.line_to(606, y)
            c.stroke()
            x.text(m['name'], 622, y + 16, 46, colour, k, align='l', fit=430)
            if m.get('note'):
                x.text(m['note'], 622, y + 60, 34, (.86, .92, 1), k, family='Fira Sans SemiBold', align='l', outline=.16, shadow=False)
            return
        c.set_source_rgba(*colour, .85 * k)
        c.set_line_width(4)
        c.move_to(120, y)
        c.line_to(210 if m.get('shape') else 330, y)
        c.stroke()
        x.text(m['name'], 226 if m.get('shape') else 346, y + 18, 52, colour, k, align='l', fit=700)
        if m.get('note'):
            x.text(m['note'], 226 if m.get('shape') else 346, y + 62, 34, (.86, .92, 1), k, family='Fira Sans SemiBold', align='l',
                   outline=.16, shadow=False)

    def _ruler(self, x, at, view, mid):
        step = 10 ** math.floor(math.log10(view / 4))
        step *= 5 if view / step > 45 else 2 if view / step > 18 else 1
        c, first = x.c, math.floor((at + (mid - H) * view / 1000) / step)
        for i in range(first, first + int(H / 1000 * view / step) + 3):
            y = mid + (at - i * step) * 1000 / view
            if y < 470:
                continue
            major = i % 5 == 0
            c.set_source_rgba(1, 1, 1, .55 if major else .28)
            c.set_line_width(4 if major else 2.5)
            c.move_to(40, y)
            c.line_to(96 if major else 70, y)
            c.stroke()

    def events(self):
        out = []
        marks = self.setup.get('marks', [])
        t, end, prev = self.shots[0].t0, self.shots[-1].t1, self.val('at', self.shots[0].t0, 0.)
        while t < end:
            t += 1 / 30
            now = self.val('at', t, 0.)
            for m in marks:
                if (prev - m['at']) * (now - m['at']) < 0 and prev != now:
                    out.append((t, 'mark'))
            prev = now
        return out


class Field(Scene):
    """One glowing dot per item, up to a million real dots on screen."""

    def draw(self, t):
        n = max(1, int(round(self.val('n', t, 1., True))))
        hi = int(round(n * self.val('share', t, 0.) if 'share' in self.setup else self.val('hi', t, 0.)))
        m = math.sqrt(n)
        near = self.val('near', t, 1.)
        x = Canvas(sky(1.0, 0, 0, .8))
        a, b = PALETTE[self.setup.get('color', 'gold')], PALETTE[self.setup.get('color2', 'blue')]
        warm = lambda v: floats([v[0], v[1] * .92, v[2] * .92])
        x.engine(lambda buf: G.field(ptr(buf), W, H, ct.c_long(n), ct.c_long(hi), f((.66 * m + 1.7) * near), f((1.22 * m + 3.1) * near),
                                     f(.50), f(1500.), f(905.), f(.36), warm(a), warm(b), f(.5 + t * .035), f(t)))
        return x

    def events(self):
        return [(s.t0 + .05, 'swell', s.t1 - s.t0) for s in self.shots if 'n' in s.p]


class Dial(Scene):
    """All of history on one 24-hour clock."""

    def draw(self, t):
        at = self.val('at', t, 0.)                       # hours, 0-24
        lo, width = self.val('lo', t, 0.), self.val('width', t, 24., True)
        cx, cy, r = 540, 890, 312
        x = Canvas(sky(1.05, t * 3, 0))
        c = x.c
        look = self.shot(t).p.get('look', self.setup.get('look', 'earth'))
        if self.setup.get('icon'):
            icon(x, self.setup['icon'], cx, cy + self.setup.get('icon_drop', 170), self.setup.get('icon_size', 380), 1., t)
        else:
            x.world(look, cx, cy, 208, t, lon=.26 + t * .012, light=(-.5, .4, .8))
        ang = lambda v: -math.pi / 2 + (v - lo) / width * 2 * math.pi
        for i in range(60):
            a = -math.pi / 2 + i / 60 * 2 * math.pi
            big = i % 5 == 0
            c.set_source_rgba(1, 1, 1, .8 if big else .32)
            c.set_line_width(6 if big else 3)
            c.move_to(cx + math.cos(a) * (r - (30 if big else 16)), cy + math.sin(a) * (r - (30 if big else 16)))
            c.line_to(cx + math.cos(a) * r, cy + math.sin(a) * r)
            c.stroke()
        end = min(at, lo + width)
        if end > lo:
            c.save()
            c.set_operator(C.OPERATOR_ADD)
            for w, k in ((34, .16), (12, .95)):
                c.new_path()
                c.arc(cx, cy, r + 26, -math.pi / 2, ang(end))
                c.set_source_rgba(*GOLD, k)
                c.set_line_width(w)
                c.stroke()
            c.restore()
        hx, hy = cx + math.cos(ang(end)) * (r + 26), cy + math.sin(ang(end)) * (r + 26)
        x.glow(hx, hy, 110, (1, .86, .5), .9)
        x.dot(hx, hy, 13, WHITE)
        for e in self.setup.get('events_at', []):
            if e['at'] < lo - 1e-9 or e['at'] > lo + width + 1e-9:
                continue
            a = ang(e['at'])
            k = sg(at, e['at'] - 1e-6, max(1e-6, width * .004)) if at < e['at'] + width * .01 else 1.
            colour = PALETTE.get(e.get('color', 'white'))
            x.dot(cx + math.cos(a) * (r + 26), cy + math.sin(a) * (r + 26), 15, colour, .35 + .65 * k)
        now = [e for e in self.setup.get('events_at', []) if e['at'] <= at + 1e-9]
        if now:
            e = max(now, key=lambda e: e['at'])
            x.text(e['name'], cx, 1326, 60, PALETTE.get(e.get('color', 'white')), 1, fit=920)
        return x

    @staticmethod
    def clock(hours, seconds=True):
        s = min(86400, max(0, hours * 3600))
        whole = int(s) if s < 86400 else 86400
        h, m, q = whole // 3600, whole // 60 % 60, whole % 60
        suffix = 'AM' if h % 24 < 12 else 'PM'
        return f'{(h % 12) or 12}:{m:02d}' + (f':{q:02d}' if seconds else '') + ' ' + suffix

    def events(self):
        out, marks = [], self.setup.get('events_at', [])
        t, prev = self.shots[0].t0, self.val('at', self.shots[0].t0, 0.)
        while t < self.shots[-1].t1:
            t += 1 / 30
            now = self.val('at', t, 0.)
            out += [(t, 'mark') for m in marks if prev < m['at'] <= now]
            prev = now
        return out


LAYERS = dict(rad=[.19, .546, .887, .9945, 1.0],
              col=[1, .95, .72, 1, .62, .16, .82, .24, .10, .48, .13, .09, .30, .22, .16],
              names=['INNER CORE', 'OUTER CORE', 'MANTLE', '', 'CRUST'])


class Cutaway(Scene):
    """Earth sliced open. A traveller can fall along the axis."""

    def draw(self, t):
        a = self.val('open', t, .80)
        r = self.val('r', t, 390., True)
        cy = self.val('y', t, 900.)
        tilt = self.val('tilt', t, .42)
        x = Canvas(sky(1.1, t * 3, 0))
        levels = EARTH[max(EARTH)]
        w = levels.shape[1]
        n = len(LAYERS['rad'])
        x.engine(lambda b: G.cutaway(ptr(b), W, H, f(540), f(cy), f(r), ptr(levels), w, w // 2, f(self.val('lon', t, .27)), f(tilt), f(a), n,
                                     floats(LAYERS['rad']), floats(LAYERS['col']), 1, f(t)))
        if a < .2:
            return x
        spot = lambda v: cy - v * r * math.cos(tilt)     # v: position on the axis, 1 is the surface
        focus = self.shot(t).p.get('layer')
        if focus is not None:
            shot = self.shot(t)
            k = win(t, shot.t0 + .15, shot.t1 + .1, .25)
            rad = LAYERS['rad']
            v = (rad[focus] + (rad[focus - 1] if focus else 0)) / 2 if focus < 4 else 1.
            y = spot(v)
            c = x.c
            c.set_source_rgba(1, 1, 1, k)
            c.set_line_width(5)
            c.move_to(560, y)
            c.line_to(760, y - 90)
            c.stroke()
            x.dot(560, y, 11, WHITE, k)
            x.text(shot.p.get('layer_name', LAYERS['names'][focus]), 1040, y - 112, 58, GOLD, k, align='r')
            if shot.p.get('layer_note'):
                x.text(shot.p['layer_note'], 1040, y - 58, 40, WHITE, k, align='r')
        if self.setup.get('tunnel'):
            c = x.c
            c.set_source_rgba(.02, .02, .04, .85)
            c.set_line_width(15)
            c.move_to(540, spot(1))
            c.line_to(540, spot(-1))
            c.stroke()
        for i, s in enumerate(self.shots):
            if not s.p.get('fall'):
                continue
            end = self.shots[min(len(self.shots), i + int(s.p['fall'])) - 1].t1
            if s.t0 <= t < end:
                # Harmonic motion: the true position for a fall through uniform density.
                u = cl((t - s.t0) / (end - s.t0)) * s.p.get('fall_part', 1.)
                v = math.cos(u * math.pi)
                y = spot(v)
                x.beam(540, spot(1), 540, y, 5, .8, 260, .7)
                x.dot(540, y, 10, WHITE)
        return x

    def events(self):
        out = [(s.t0 + .1, 'pull') for s in self.shots if s.p.get('open')]
        return out + [(s.t0, 'launch') for s in self.shots if s.p.get('fall')] + [(s.t0 + .15, 'ping') for s in self.shots if s.p.get('layer') is not None]


def icon(x, name, px, y, size, scale, t):
    """Simple white silhouettes. `size` is the real height or length in pixels."""
    c = x.c
    size = max(size, 34)
    if name in ('ball', 'smallball'):                    # drawn by the engine, which ignores cairo transforms
        return x.crowd(px, y - size / 2, size / 2, t, GOLD if name == 'ball' else GREEN)
    if name.startswith('world:'):
        return x.world(name[6:], px, y - size / 2, size / 2, t, light=(-.45, .4, .8))
    c.save()
    c.translate(px, y)
    if name == 'everest':
        half = size * 1.05
        for k, (shade, dx) in enumerate(((.42, 0), (.58, .10))):
            pts = [(-half, 0), (-half * .55, -size * .42), (-half * .38, -size * .36), (-half * .10, -size * .86), (0, -size),
                   (half * .14, -size * .80), (half * .34, -size * .52), (half * .52, -size * .56), (half, 0)]
            if k:
                pts = [(0, -size), (half * .14, -size * .80), (half * .34, -size * .52), (half * .52, -size * .56), (half, 0), (half * .1, 0),
                       (-half * .06, -size * .5)]
            x.poly(pts, (shade * .86, shade * .92, shade))
        x.poly([(0, -size), (half * .14, -size * .80), (half * .06, -size * .77), (-half * .02, -size * .70), (-half * .10, -size * .86)], WHITE)
    elif name == 'tower':
        for k in range(8):
            w = size * (.13 - .014 * k)
            x.poly([(-w, -size * k / 8), (w, -size * k / 8), (w * .92, -size * (k + 1) / 8), (-w * .92, -size * (k + 1) / 8)],
                   (.36 - .03 * (k % 2), .42, .54))
        x.poly([(-2, -size), (2, -size), (0, -size * 1.12)], WHITE)
    elif name == 'person':
        s = size
        x.dot(0, -s * .90, s * .10, WHITE)
        x.pill(-s * .13, -s * .77, s * .26, s * .40, WHITE, 1, s * .08)
        x.pill(-s * .115, -s * .42, s * .10, s * .42, WHITE, 1, s * .05)
        x.pill(s * .015, -s * .42, s * .10, s * .42, WHITE, 1, s * .05)
    elif name == 'diver':
        s = size
        x.dot(s * .02, s * .40, s * .11, WHITE)
        x.pill(-s * .12, -s * .16, s * .24, s * .46, WHITE, 1, s * .1)
        x.poly([(-s * .10, -s * .12), (s * .02, -s * .12), (s * .02 + 6 * math.sin(t * 5), -s * .62), (-s * .16, -s * .62)], WHITE)
        x.poly([(s * .02, -s * .12), (s * .11, -s * .12), (s * .20, -s * .62), (s * .05, -s * .62)], WHITE)
    elif name in ('whale', 'whaleheart'):
        s, w = size, .03 * math.sin(t * 1.6)
        c.new_path()
        c.move_to(-s * .5, 0)
        c.curve_to(-s * .46, -s * .13, -s * .1, -s * .15, s * .18, -s * .07)
        c.curve_to(s * .32, -s * .04, s * .38, -s * (.02 + w), s * .43, -s * (.02 + w))
        c.line_to(s * .52, -s * (.09 + w))
        c.line_to(s * .50, -s * w)
        c.line_to(s * .53, s * (.06 - w))
        c.line_to(s * .42, s * (.015 - w))
        c.curve_to(s * .30, s * .02, s * .10, s * .08, -s * .16, s * .09)
        c.curve_to(-s * .36, s * .09, -s * .47, s * .06, -s * .5, 0)
        c.close_path()
        c.set_source_rgb(.62, .76, .88)
        c.fill()
        x.poly([(-s * .18, s * .06), (-s * .04, s * .07), (-s * .02, s * .17)], (.50, .64, .78))
        x.dot(-s * .40, -s * .012, max(2.5, s * .008), (.03, .05, .1))
        if name == 'whaleheart':                         # beats at 0 and at 30 seconds, exactly as recorded
            k = max(math.exp(-1.5 * t), math.exp(-1.5 * (t - 30)) if t >= 30 else 0)
            x.glow(-s * .20, s * .01, s * (.10 + .30 * k), (1, .20, .16), .35 + .65 * k)
            x.dot(-s * .20, s * .01, s * (.026 + .018 * k), (1, .22, .18))
    elif name == 'plane':
        s = size
        x.pill(-s * .5, -s * .045, s, s * .09, WHITE, 1)
        x.poly([(-s * .02, 0), (s * .10, 0), (s * .26, s * .20), (s * .18, s * .20)], (.80, .86, .94))
        x.poly([(s * .36, -s * .03), (s * .48, -s * .03), (s * .52, -s * .18), (s * .45, -s * .18)], WHITE)
    elif name == 'sub':
        s = size
        x.pill(-s * .5, -s * .12, s, s * .24, (.96, .78, .24), 1)
        x.pill(-s * .12, -s * .24, s * .22, s * .16, (.96, .78, .24), 1, s * .04)
        x.dot(-s * .30, 0, s * .06, SKY)
        x.glow(-s * .55, 0, s * .7, (1, .95, .7), .55)
    elif name == 'ship':
        s = size
        x.poly([(-s * .5, -s * .09), (s * .5, -s * .09), (s * .42, 0), (-s * .44, 0)], (.56, .50, .46))
        x.poly([(-s * .30, -s * .14), (s * .30, -s * .14), (s * .30, -s * .09), (-s * .30, -s * .09)], (.70, .66, .60))
        for k in range(4):
            x.poly([(-s * .22 + k * s * .13, -s * .22), (-s * .16 + k * s * .13, -s * .22), (-s * .17 + k * s * .13, -s * .14),
                    (-s * .23 + k * s * .13, -s * .14)], (.62, .44, .34))
    elif name == 'balloon':
        s = size
        x.dot(0, -s * .62, s * .38, (.92, .95, 1), .92)
        x.poly([(-s * .30, -s * .38), (s * .30, -s * .38), (0, -s * .10)], (.92, .95, 1), .92)
        x.pill(-s * .07, -s * .08, s * .14, s * .12, (.98, .74, .22), 1, 4)
    elif name == 'station':
        s = size
        x.pill(-s * .18, -s * .035, s * .36, s * .07, WHITE, 1)
        x.poly([(-s * .5, -s * .01), (s * .5, -s * .01), (s * .5, s * .01), (-s * .5, s * .01)], (.8, .86, .94))
        for k in (-.5, -.34, .24, .40):
            x.poly([(s * k, -s * .17), (s * (k + .10), -s * .17), (s * (k + .10), s * .17), (s * k, s * .17)], (.96, .70, .22))
    elif name == 'rocket':
        s = size
        x.poly([(-s * .09, 0), (s * .09, 0), (s * .09, -s * .72), (0, -s), (-s * .09, -s * .72)], WHITE)
        x.poly([(-s * .09, 0), (-s * .20, s * .04), (-s * .09, -s * .22)], RED)
        x.poly([(s * .09, 0), (s * .20, s * .04), (s * .09, -s * .22)], RED)
        x.glow(0, s * .10, s * .5, (1, .7, .3), .9)
    elif name == 'trex':
        s, step = size, .02 * math.sin(t * 3)
        body = [(.62, -.86), (.57, -.94), (.42, -.99), (.30, -.96), (.21, -.86), (.10, -.75), (-.06, -.67), (-.24, -.60), (-.44, -.50),
                (-.72, -.42 + step), (-1.0, -.45 + step * 2), (-.72, -.34 + step), (-.44, -.30), (-.28, -.27), (-.33, -.17), (-.21, -.09), (-.26, 0), (-.05, 0),
                (-.07, -.045), (-.12, -.10), (-.09, -.20), (.0, -.17), (.07, -.09), (.02, 0), (.24, 0), (.21, -.045), (.14, -.08), (.13, -.18),
                (.16, -.30), (.22, -.42), (.27, -.52), (.35, -.49), (.36, -.43), (.40, -.44), (.40, -.52), (.31, -.58), (.31, -.66), (.35, -.735),
                (.45, -.73), (.59, -.755), (.61, -.785), (.42, -.80), (.42, -.812), (.62, -.815)]
        c.new_path()
        pts = [(a * s, b * s) for a, b in body]
        c.move_to(*[(pts[-1][i] + pts[0][i]) / 2 for i in (0, 1)])
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            c.curve_to(p[0], p[1], p[0], p[1], *m)
        c.close_path()
        g = C.LinearGradient(0, -s, 0, 0)
        g.add_color_stop_rgb(0, .52, .78, .42)
        g.add_color_stop_rgb(1, .18, .36, .20)
        c.set_source(g)
        c.fill_preserve()
        c.set_source_rgba(.02, .05, .03, .8)
        c.set_line_width(max(2, s * .008))
        c.stroke()
        for k in range(7):
            x.poly([(s * (.44 + k * .024), -s * .806), (s * (.456 + k * .024), -s * .806), (s * (.448 + k * .024), -s * .775)], WHITE)
        x.dot(s * .415, -s * .90, s * .020, (1, .85, .2))
        x.dot(s * .418, -s * .90, s * .008, (0, 0, 0))
        for k in range(6):
            x.poly([(s * (.02 - k * .085), -s * (.70 - k * .034)), (s * (-.03 - k * .085), -s * (.68 - k * .034)), (s * (-.02 - k * .085), -s * (.60 - k * .034))], (.10, .24, .13), .55)
    elif name == 'shark':
        s, w = size, .035 * math.sin(t * 2.2)
        c.new_path()
        c.move_to(-s * .5, s * .01)
        c.curve_to(-s * .40, -s * .10, -s * .12, -s * .125, s * .08, -s * .075)
        c.curve_to(s * .24, -s * .05, s * .34, -s * .02, s * .42, -s * w)
        c.line_to(s * .53, -s * (.14 + w))
        c.line_to(s * .49, -s * w)
        c.line_to(s * .52, s * (.10 - w))
        c.line_to(s * .41, s * (.02 - w))
        c.curve_to(s * .20, s * .06, -s * .20, s * .10, -s * .40, s * .06)
        c.close_path()
        c.set_source_rgb(.55, .62, .66)
        c.fill()
        x.poly([(s * .02, -s * .08), (s * .12, -s * .07), (s * .12, -s * .13)], (.48, .55, .60))
        x.poly([(-s * .18, s * .07), (-s * .02, s * .07), (-s * .02, s * .17)], (.46, .53, .58))
        for k in range(5):
            c.move_to(-s * (.30 - k * .018), -s * .03)
            c.line_to(-s * (.295 - k * .018), s * .03)
        c.set_source_rgba(.2, .25, .3, .7)
        c.set_line_width(max(1.5, s * .005))
        c.stroke()
        x.dot(-s * .41, -s * .015, max(3, s * .011), (.9, 1, .7))
    elif name == 'penguin':
        s = size
        nap = (t % 8.64) < 4
        c.save()
        if nap:
            c.rotate(.05 * math.sin(t * 1.3))
        for w, h, col, dy in ((.27, .42, (.10, .12, .17), 0), (.20, .37, (.96, .97, 1), .03)):
            c.save()
            c.translate(0, -s * .42 + s * dy)
            c.scale(w * s, h * s)
            c.new_path()
            c.arc(0, 0, 1, 0, 7)
            c.restore()
            c.set_source_rgb(*col)
            c.fill()
        head = -s * (.80 if nap else .84)
        x.dot(0, head, s * .155, (.10, .12, .17))
        x.dot(0, head + s * .035, s * .118, (.96, .97, 1))
        c.new_path()
        c.arc(0, head + s * .02, s * .115, .35, math.pi - .35)
        c.set_source_rgb(.10, .12, .17)
        c.set_line_width(s * .012)
        c.stroke()
        for q in (-1, 1):
            if nap:
                c.new_path()
                c.arc(q * s * .052, head, s * .024, .2, math.pi - .2)
                c.set_source_rgb(.10, .12, .17)
                c.set_line_width(s * .012)
                c.stroke()
            else:
                x.dot(q * s * .052, head, s * .021, (.05, .06, .1))
            x.poly([(q * s * .20, -s * .60), (q * s * .31, -s * .30), (q * s * .22, -s * .34)], (.10, .12, .17))
            x.pill(q * s * .10 - s * .06, -s * .025, s * .12, s * .035, (1, .62, .16), 1)
        x.poly([(-s * .028, head + s * .035), (s * .028, head + s * .035), (0, head + s * .080)], (.10, .12, .17))
        c.restore()
        if nap:
            for k in range(3):
                q = (t * .5 + k / 3) % 1
                x.text('Z', s * (.22 + .10 * q + .05 * k), head - s * (.05 + .22 * q), s * (.06 + .06 * q), SKY, 1 - q)
    elif name == 'cube':
        s = size
        for pts, v in (([(0, -s * .5), (s * .46, -s * .25), (0, 0), (-s * .46, -s * .25)], 1.), ([(-s * .46, -s * .25), (0, 0), (0, s * .5), (-s * .46, s * .25)], .70),
                       ([(s * .46, -s * .25), (0, 0), (0, s * .5), (s * .46, s * .25)], .84)):
            x.poly(pts, (.82 * v, .92 * v, v))
        x.glow(0, 0, s * 1.1, (.55, .75, 1), .55)
        rng = np.random.default_rng(3)
        for a, b in rng.random((46, 2)):
            x.dot((a - .5) * s * .8, (b - .5) * s * .8 * (1 - abs(a - .5)), s * .010, WHITE, .5 + .5 * math.sin(t * 5 + a * 40))
    elif name == 'cards':
        s = size
        for k in range(7):
            c.save()
            c.rotate((k - 3) * .16 + .02 * math.sin(t * 2 + k))
            x.pill(-s * .17, -s * .92, s * .34, s * .50, (.98, .98, 1), 1, s * .03)
            red = k % 2 == 0
            col = (.86, .12, .14) if red else (.08, .09, .14)
            x.text(('A', 'K', 'Q', 'J', '10', '9', '7')[k], -s * .122, -s * .82, s * .085, col, outline=0, shadow=False)
            q = s * .036
            x.poly([(-s * .122, -s * .795), (-s * .122 + q, -s * .745), (-s * .122, -s * .695), (-s * .122 - q, -s * .745)], col)
            if k == 6:
                x.poly([(s * .02, -s * .77), (s * .09, -s * .67), (s * .02, -s * .57), (-s * .05, -s * .67)], col)
            c.restore()
    elif name == 'pulsar':
        s = size
        a = t * 5.5
        c.save()
        c.set_operator(C.OPERATOR_ADD)
        for q in (0, math.pi):
            c.save()
            c.rotate(.5 * math.sin(a) + .35 + q)
            g = C.LinearGradient(0, 0, 0, -s * 2.2)
            g.add_color_stop_rgba(0, .7, .86, 1, .95)
            g.add_color_stop_rgba(1, .3, .5, 1, 0)
            c.set_source(g)
            c.move_to(-s * .05, 0)
            c.line_to(-s * .34, -s * 2.2)
            c.line_to(s * .34, -s * 2.2)
            c.line_to(s * .05, 0)
            c.close_path()
            c.fill()
            c.restore()
        c.restore()
        x.glow(0, 0, s * 1.5, (.55, .75, 1), .9)
        x.dot(0, 0, s * .36, (.88, .95, 1))
    elif name == 'probe':
        s = size
        c.rotate(-.28 + .03 * math.sin(t))
        c.set_line_cap(C.LINE_CAP_ROUND)
        for x1, y1, w in ((-.62, .30, .008), (.40, .24, .012), (-.20, .42, .006), (.12, .46, .006)):
            c.set_source_rgb(.72, .76, .84)
            c.set_line_width(max(2, s * w))
            c.move_to(0, s * .08)
            c.line_to(s * x1, s * y1)
            c.stroke()
        for k in range(3):
            x.pill(s * (.26 + k * .075), s * (.155 + k * .045), s * .06, s * .06, (.86, .62, .26), 1, s * .012)
        x.poly([(-s * .14, s * .03), (s * .14, s * .03), (s * .12, s * .15), (-s * .12, s * .15)], (.93, .74, .32))
        x.poly([(-s * .14, s * .03), (0, s * .03), (0, s * .15), (-s * .12, s * .15)], (.78, .58, .22))
        for w, h, dy, col in ((.36, .13, 0, (.70, .74, .82)), (.34, .115, -.012, (.96, .97, 1)), (.24, .075, -.012, (.84, .87, .93))):
            c.save()
            c.translate(0, s * dy)
            c.scale(s * w, s * h)
            c.new_path()
            c.arc(0, 0, 1, 0, 7)
            c.restore()
            c.set_source_rgb(*col)
            c.fill()
        for q in (-.16, .16):
            c.move_to(s * q, -s * .02)
            c.line_to(0, -s * .20)
        c.set_source_rgb(.8, .84, .9)
        c.set_line_width(max(2, s * .008))
        c.stroke()
        x.dot(0, -s * .20, s * .028, (.95, .96, 1))
        x.glow(0, -s * .20, s * .16, RED, .5 + .5 * math.sin(t * 5))
    elif name == 'egg':
        s = size
        c.save()
        c.translate(0, -s * .5)
        c.scale(s * .38, s * .5)
        c.new_path()
        c.arc(0, 0, 1, 0, 7)
        c.restore()
        g = C.RadialGradient(-s * .1, -s * .62, 0, 0, -s * .5, s * .6)
        g.add_color_stop_rgb(0, 1, 1, .98)
        g.add_color_stop_rgb(1, .78, .80, .80)
        c.set_source(g)
        c.fill()
    elif name == 'crown':
        s = size
        x.poly([(-s * .5, 0), (s * .5, 0), (s * .5, -s * .5), (s * .25, -s * .25), (0, -s * .62), (-s * .25, -s * .25), (-s * .5, -s * .5)], GOLD)
    elif name == 'liberty':
        s = size
        x.poly([(-s * .16, 0), (s * .16, 0), (s * .13, -s * .46), (-s * .13, -s * .46)], (.70, .66, .58))
        x.poly([(-s * .10, -s * .46), (s * .10, -s * .46), (s * .055, -s * .80), (-s * .055, -s * .80)], (.42, .76, .66))
        x.dot(0, -s * .83, s * .036, (.42, .76, .66))
        for k in range(-3, 4):
            x.poly([(k * s * .010 - 2, -s * .86), (k * s * .010 + 2, -s * .86), (k * s * .020, -s * .90)], (.42, .76, .66))
        x.poly([(s * .03, -s * .76), (s * .065, -s * .76), (s * .085, -s * .95), (s * .062, -s * .95)], (.42, .76, .66))
        x.glow(s * .074, -s * .975, s * .10, GOLD, 1)
    c.restore()


class Galaxy(Scene):
    """The Milky Way from above, with Earth's place on its lap around the centre."""
    PERIOD = 230.                                        # million years, NASA

    def __init__(self, shots):
        super().__init__(shots)
        rng, n = np.random.default_rng(21), 420000
        size, acc = 1500, np.zeros((1500, 1500, 3), np.float32)
        r = np.concatenate([rng.exponential(.23, int(n * .72)), abs(rng.normal(0, .085, int(n * .28)))])
        arm = rng.integers(0, 2, len(r)) * math.pi + rng.integers(0, 2, len(r)) * .55
        a = arm + np.log(np.maximum(r, .03) / .06) * 2.5 + rng.normal(0, .30, len(r)) * (1 + .25 / (r + .15))
        keep = r < .97
        r, a = r[keep], a[keep]
        px = np.clip((size / 2 + np.cos(a) * r * size / 2), 0, size - 1).astype(int)
        py = np.clip((size / 2 + np.sin(a) * r * size / 2), 0, size - 1).astype(int)
        warm = np.exp(-(r / .16) ** 2)[:, None]
        young = (rng.random(len(r)) < .10)[:, None]
        tone = warm * np.array([.55, .82, 1.]) + (1 - warm) * np.where(young, np.array([1., .55, .62]), np.array([1., .80, .66]))
        np.add.at(acc, (py, px), tone.astype(np.float32) * (rng.random(len(r)) ** 3 * 2.2 + .18)[:, None].astype(np.float32))
        glow = cv2.GaussianBlur(cv2.resize(acc, (500, 500), interpolation=cv2.INTER_AREA), (0, 0), 7)
        acc = acc * 62 + cv2.resize(glow, (size, size)) * 165
        self.image = np.clip(255 * (1 - np.exp(-acc / 150)), 0, 255).astype(np.uint8)

    def draw(self, t):
        ago = self.val('ago', t, 0.)
        zoom = self.val('zoom', t, 1., True)
        cx, cy, squash, rx = 540, self.val('y', t, 900.), .62, 330 * zoom
        x = Canvas(sky(1., 0, 0, .8))
        turn = math.degrees(-t * .02)
        m = cv2.getRotationMatrix2D((750, 750), turn, .92 * zoom)
        m[:, 2] += (cx - 750, 0)
        m[1] *= squash
        m[1, 2] += cy - 750 * squash
        disc = cv2.warpAffine(self.image, m.astype(np.float32), (W, H), flags=cv2.INTER_LINEAR)
        x.engine(lambda b: b.__setitem__((slice(None), slice(None), slice(0, 3)), cv2.add(b[:, :, :3], disc)))
        c = x.c
        where = lambda v: (cx + math.cos(math.pi / 2 + v / self.PERIOD * 2 * math.pi) * rx, cy + math.sin(math.pi / 2 + v / self.PERIOD * 2 * math.pi) * rx * squash)
        c.new_path()
        for i in range(121):
            c.line_to(*where(i / 120 * self.PERIOD))
        c.set_source_rgba(1, 1, 1, .34)
        c.set_line_width(4)
        c.set_dash([10, 12])
        c.stroke()
        c.set_dash([])
        if ago > .5:
            c.new_path()
            for i in range(int(ago / self.PERIOD * 120) + 2):
                c.line_to(*where(min(ago, i / 120 * self.PERIOD)))
            c.set_source_rgba(*GOLD, .95)
            c.set_line_width(8)
            c.stroke()
        for m_ in self.setup.get('stops', []):
            k = sg(ago, m_['at'] - 1.5, 3) if m_['at'] else 1.
            if k > 0:
                px, py = where(m_['at'])
                x.dot(px, py, 12, PALETTE[m_.get('color', 'white')], k)
                dy = m_.get('dy', 60)
                x.text(m_['name'], cl(px + m_.get('dx', 0), 190, W - 190), py + dy, 44, PALETTE[m_.get('color', 'white')], k, fit=420)
        px, py = where(ago)
        x.glow(px, py, 130, SKY, .9)
        x.world('earth', px, py, 30, t, lon=.26 + t * .05)
        return x

    def events(self):
        return [(s.t0 + .1, 'pull') for s in self.shots if 'ago' in s.p and s.p['ago']]


class Void(Scene):
    """Empty space for a single object placed as a prop."""

    def draw(self, t):
        return Canvas(sky(1.05 + .012 * t, t * 5, 0))


class Falls(Scene):
    """Cross-section of the Denmark Strait overflow: heavy cold water pouring down the seafloor."""

    def __init__(self, shots):
        super().__init__(shots)
        self.rng = np.random.default_rng(9).random((520, 4))
        a = np.zeros((960, 540), np.float32)
        G.plate(ptr(a), 540, 960, f(.018), f(.030), f(3.), 5)
        self.plate = cv2.resize(np.clip((a - .47) * 2, -1, 1), (W, H))

    @staticmethod
    def floor(u):
        """Seafloor depth in feet along the section, u from 0 (north) to 1."""
        rise = 3600 - 1600 * ss(u / .22)
        return mix(rise, 10000, ss((u - .28) / .40)) + 260 * math.sin(u * 19) * (.3 + .7 * abs(u - .5))

    def draw(self, t):
        zoom, look = self.val('zoom', t, 1., True), self.val('look', t, 0.)
        compare = self.val('compare', t, 0.)
        top, bottom = 470., 1330.
        cy = mix(930, 520, look)
        sx = lambda u: 540 + ((u - .02) * 1040 - 520) * zoom + 40 * (zoom - 1)
        sy = lambda d: 930 + (top + d / 10800 * (bottom - top) - cy) * zoom
        rows = (np.arange(H, dtype=np.float32) - sy(0)) / max(1e-3, sy(10800) - sy(0))
        base = np.stack([np.interp(rows, [-.6, -.001, 0, .12, .4, 1.2], s) for s in ((214, 236, 176, 120, 62, 26), (170, 206, 128, 66, 30, 12), (110, 156, 40, 12, 8, 6))], 1)
        img = np.repeat(base[:, None, :], W, 1) * (1 + self.plate[..., None] * .10)
        out = np.empty((H, W, 4), np.uint8)
        out[:, :, :3], out[:, :, 3] = np.clip(img, 0, 255), 255
        x = Canvas(np.ascontiguousarray(out))
        c = x.c
        us = [i / 90 * 1.5 - .25 for i in range(91)]
        thick = lambda u: 900 * (1 - .45 * ss((u - .3) / .3))
        # the cold layer
        c.new_path()
        for u in us:
            c.line_to(sx(u), sy(self.floor(u) - thick(u)) + 9 * math.sin(u * 30 - t * 3))
        for u in reversed(us):
            c.line_to(sx(u), sy(self.floor(u)))
        c.close_path()
        g = C.LinearGradient(0, sy(1500), 0, sy(10000))
        g.add_color_stop_rgba(0, .55, .95, 1, .72)
        g.add_color_stop_rgba(1, .16, .55, .95, .72)
        c.set_source(g)
        c.fill()
        c.save()
        c.set_operator(C.OPERATOR_ADD)
        c.set_line_cap(C.LINE_CAP_ROUND)
        for a, b, d, e in self.rng:
            u = (a + t * (.10 + .10 * d)) % 1.25 - .12
            h = self.floor(u) - thick(u) * (.06 + .86 * b)
            v = u + .018
            c.set_source_rgba(.72, .95, 1, .16 + .5 * e)
            c.set_line_width((1.5 + 3.5 * d) * min(2, zoom))
            c.move_to(sx(u), sy(h))
            c.line_to(sx(v), sy(self.floor(v) - thick(v) * (.06 + .86 * b)))
            c.stroke()
        c.restore()
        c.new_path()
        for u in us:
            c.line_to(sx(u), sy(self.floor(u)))
        c.line_to(sx(us[-1]), H + 50)
        c.line_to(sx(us[0]), H + 50)
        c.close_path()
        g = C.LinearGradient(0, sy(2000), 0, sy(11000))
        g.add_color_stop_rgb(0, .46, .34, .24)
        g.add_color_stop_rgb(1, .22, .15, .11)
        c.set_source(g)
        c.fill_preserve()
        c.set_source_rgba(.85, .68, .46, .9)
        c.set_line_width(6)
        c.stroke()
        c.new_path()
        for i in range(0, W + 30, 30):
            c.line_to(i, sy(0) + 6 * math.sin(i * .013 + t * 1.5))
        c.set_source_rgba(1, 1, 1, .85)
        c.set_line_width(5)
        c.stroke()
        icon(x, 'ship', sx(.62), sy(0) + 4, 190 * zoom ** .5, 1., t)
        if self.shot(t).p.get('labels'):
            x.text('COLD, HEAVY WATER', 300, sy(1100), 46, SKY, 1)
            x.text('WARMER WATER', 760, sy(3600), 46, (1, .72, .45), 1)
        if compare > .02:
            x0, y0, y1 = 860, sy(2000), sy(2000 + 3212)
            for px, a, b, name, col in ((800, 2000, 2000 + 3212, 'TALLEST ON LAND', WHITE), (930, 2000, 10000, 'THIS ONE', GOLD)):
                end = mix(sy(a), sy(b), eo(compare))
                c.set_source_rgba(*col, compare)
                c.set_line_width(10)
                c.move_to(px, sy(a))
                c.line_to(px, end)
                c.stroke()
                x.dot(px, sy(a), 13, col, compare)
                x.dot(px, end, 13, col, compare)
            x.text('ON LAND', 780, sy(3700), 42, WHITE, compare, align='r')
            x.text('THIS ONE', 1040, sy(1300), 46, GOLD, compare, align='r')
        return x


SCENES = dict(falls=Falls, galaxy=Galaxy, void=Void, sun=Sun, globe=Globe, span=Span, orbs=Orbs, plunge=Plunge, field=Field, dial=Dial, cutaway=Cutaway)
