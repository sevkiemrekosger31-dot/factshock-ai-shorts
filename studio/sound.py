"""Original score and effects, synthesised to the picture. The bars divide the film exactly, so the loop closes."""
import re
import subprocess

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import butter, resample_poly, sosfilt
import soundfile as sf

R = 48000
MOODS = {
    'space': [(38, 57, 62, 65), (38, 57, 62, 65), (34, 58, 62, 65), (34, 58, 62, 65), (41, 57, 60, 65), (36, 55, 60, 64)],
    'deep': [(36, 55, 60, 63), (36, 55, 60, 63), (32, 56, 60, 63), (32, 55, 60, 63), (41, 56, 60, 65), (43, 55, 59, 62)],
    'earth': [(40, 59, 64, 67), (36, 60, 64, 67), (43, 59, 62, 67), (38, 57, 62, 66)],
    'time': [(45, 57, 60, 64), (41, 57, 60, 65), (36, 55, 60, 64), (43, 55, 59, 62)],
    'body': [(42, 57, 61, 66), (38, 57, 62, 66), (45, 57, 61, 64), (40, 56, 59, 64)],
}
time = lambda d: np.arange(int(d * R)) / R
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def lp(a, f, o=2):
    return sosfilt(butter(o, f, fs=R, output='sos'), a)


def bp(a, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], fs=R, btype='band', output='sos'), a)


def hp(a, f):
    return sosfilt(butter(2, f, fs=R, btype='high', output='sos'), a)


class Mix:
    def __init__(self, seconds, seed):
        self.n = int(round(seconds * R))
        self.seconds = self.n / R
        self.music = np.zeros((self.n, 2))
        self.fx = np.zeros((self.n, 2))
        self.rng = np.random.default_rng(seed)

    def put(self, bus, a, t, gain=1., pan=0.):
        """Tails run past the end and return at the start: that is what makes the loop seamless."""
        k = (np.arange(len(a)) + int(round(t * R))) % self.n
        np.add.at(bus[:, 0], k, a * gain * np.sqrt((1 - pan) / 2) * 1.41)
        np.add.at(bus[:, 1], k, a * gain * np.sqrt((1 + pan) / 2) * 1.41)

    # --- voices -------------------------------------------------------------
    def noise(self, n):
        return self.rng.normal(size=n)

    def kick(self):
        q = time(.45)
        return np.sin(2 * np.pi * (46 * q + 60 * (1 - np.exp(-q * 32)) / 32)) * np.exp(-q * 9)

    def boom(self, d=2., f=44):
        q = time(d)
        return np.sin(2 * np.pi * (f * q + 70 * (1 - np.exp(-q * 22)) / 22)) * np.exp(-q * 2.6) + lp(self.noise(len(q)), 180) * np.exp(-q * 7) * 2.5

    def whoosh(self, d, lo, hi, up=True):
        q = time(d)
        n, o, seg = self.noise(len(q)), np.zeros(len(q)), np.linspace(0, 1, len(q))
        for i in range(24):
            c = lo * (hi / lo) ** ((i + .5) / 24 if up else 1 - (i + .5) / 24)
            o += bp(n, c * .8, c * 1.25) * np.exp(-((seg - (i + .5) / 24) * 18) ** 2)
        return o * np.sin(np.pi * seg ** .7) ** .8 * 3

    def zap(self, d=.8):
        q = time(d)
        return np.sin(2 * np.pi * (1500 * q - 720 * q * q / d)) * np.exp(-q * 7) * .4 + hp(self.noise(len(q)), 4000) * np.exp(-q * 16) * .35

    def ping(self, m, d=1.4):
        q = time(d)
        return (np.sin(2 * np.pi * hz(m) * q) + .4 * np.sin(2 * np.pi * hz(m + 12) * q) + .2 * np.sin(2 * np.pi * hz(m + 19) * q)) * np.exp(-q * 3.4)

    def tick(self, f):
        q = time(.09)
        return np.sin(2 * np.pi * f * q) * np.exp(-q * 90) + .4 * bp(self.noise(len(q)), 3000, 9000) * np.exp(-q * 160)

    # --- parts --------------------------------------------------------------
    def score(self, mood, quiet=()):
        chords = MOODS.get(mood, MOODS['space'])
        bars = max(4, round(self.seconds / 2))
        bar = self.seconds / bars
        hush = lambda t: any(a <= t < b for a, b in quiet)
        for b in range(bars):
            t0 = b * bar
            if hush(t0 + bar / 2):
                continue
            ch = chords[(b * len(chords) // bars * 1 + b) % len(chords)] if b < bars - 1 else chords[0]
            q = time(bar * 1.6)
            env, w = np.minimum(1, q / .5) * np.clip((bar * 1.6 - q) / (bar * .6), 0, 1), np.zeros(len(q))
            for j, m in enumerate(ch):
                for d in (-.05, .06):
                    phase = 2 * np.pi * hz(m + d) * q
                    w += np.sin(phase + .6 * np.sin(phase)) * (.5 if j == 0 else .22)
            self.put(self.music, lp(w, 900 + 500 * (b % 4)) * env, t0, .11)
            for k in range(8):
                q = time(.24)
                self.put(self.music, np.sin(2 * np.pi * hz(ch[0]) * q) * np.exp(-q * 11) * np.minimum(1, q / .004), t0 + k * bar / 8, .30 if k % 2 == 0 else .17)
            for k in range(16):
                if self.rng.random() < .72:
                    q = time(.5)
                    m = ch[1 + (k * 5 + b) % 3] + 12 * (1 + (k % 3 == 0))
                    self.put(self.music, np.sin(2 * np.pi * hz(m) * q) * np.exp(-q * 9), t0 + k * bar / 16, .035, (k % 5 - 2) * .3)
            if b:
                for k in range(4):
                    self.put(self.music, self.kick(), t0 + k * bar / 4, .42)

    def effects(self, cues, live):
        put, fx = lambda *a, **k: self.put(self.fx, *a, **k), self.fx
        put(self.boom(2.4), 0, .70)
        put(self.whoosh(1.1, 300, 5000), .02, .34)
        if live:
            for s in range(int(self.seconds)):
                put(self.tick(2100 if s % 2 else 1700), s, .11, .25 * (-1) ** s)
        last = {}
        for cue in cues:
            t, name = cue[0], cue[1]
            if t - last.get(name, -9) < (.05 if name in ('lap', 'pop') else .22):
                continue
            last[name] = t
            if name == 'cut':
                put(self.whoosh(.6, 400, 7000), max(0, t - .5), .42)
                put(self.boom(1.5), t, .48)
            elif name == 'launch':
                put(self.zap(), t, .52)
            elif name == 'arrive':
                put(self.ping(81), t, .30, .3)
                put(self.boom(1.2, 60), t, .34)
            elif name == 'lap':
                q = time(.12)
                put((np.sin(2 * np.pi * (520 + cue[2] * 9) * q) * np.exp(-q * 34) + bp(self.noise(len(q)), 1500, 6000) * np.exp(-q * 30) * .3), t, .13, np.sin(cue[2] * 2.1) * .6)
            elif name == 'pop':
                put(self.ping(69 + [0, 2, 4, 7, 9, 11, 12, 14][cue[2] % 8], .6), t, .16, (cue[2] % 3 - 1) * .4)
                put(self.kick(), t, .34)
            elif name == 'mark':
                put(self.ping(76, .9), t, .15)
                put(self.tick(1300), t, .20)
            elif name == 'ping':
                put(self.ping(74, 1.2), t, .18, -.2)
            elif name == 'pull':
                put(self.whoosh(1.7, 200, 2600, False), t, .42)
            elif name == 'swell':
                put(self.whoosh(min(4., max(1., cue[2])), 160, 3600), t, .34)
            elif name == 'hit':
                put(self.boom(1.4, 52), t, .46)
                put(self.ping(69, 1.1), t, .13)
            elif name == 'thud':
                put(self.boom(2.6, 36), t, 1.05)
            elif name == 'heart':
                put(self.boom(1.6, 34), t, 1.2)
                put(self.boom(1.4, 30), t + .34, .85)


def build(film, voices, target, seed):
    """Mix narration, score and effects to -14 LUFS with speech clearly on top."""
    m = Mix(film.total, seed)
    quiet = [(s['t0'], s['t1']) for s in film.shots if s['spec'].get('hush')]
    m.score(film.episode.get('mood', 'space'), quiet)
    m.effects(film.cues(), film.episode.get('live', False))
    voice = np.zeros(m.n, np.float32)
    for s, x in zip(film.shots, voices):
        x = resample_poly(x, 160, 147).astype(np.float32)
        k = int(s['voice'] * R)
        x = x[:m.n - k]
        voice[k:k + len(x)] += x
    folder = target.parent
    sf.write(folder / 'voice_raw.wav', voice, R)
    chain = ('highpass=f=66,equalizer=f=240:t=q:w=1.2:g=-1.5,equalizer=f=3400:t=q:w=1.3:g=1.6,deesser=i=0.25,'
             'acompressor=threshold=-20dB:ratio=2.6:attack=8:release=140:makeup=1.8,aresample=48000')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(folder / 'voice_raw.wav'), '-af', chain, str(folder / 'voice.wav')], check=True)
    voice, _ = sf.read(folder / 'voice.wav', dtype='float32')
    voice = np.pad(voice, (0, max(0, m.n - len(voice))))[:m.n]
    voice *= .13 / np.sqrt((voice[abs(voice) > .01] ** 2).mean())
    blocks = np.sqrt((np.pad(voice, (0, -len(voice) % 800)).reshape(-1, 800) ** 2).mean(1))
    talk = gaussian_filter1d(maximum_filter1d(np.clip(blocks / .035, 0, 1), 15, mode='wrap'), 4, mode='wrap')
    duck = np.interp(np.arange(m.n) / 800, np.arange(len(talk)), talk)[:, None]
    bed = m.music * (1 - .55 * duck) * .58 + m.fx * (1 - .64 * duck) * .54
    sf.write(folder / 'mix.wav', (bed + voice[:, None]).astype(np.float32), R)
    report = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(folder / 'mix.wav'), '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
    loudness = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', report)[-1])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(folder / 'mix.wav'), '-af',
                    f'volume={-14 - loudness:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=0,aresample=48000', '-c:a', 'aac', '-b:a', '192k',
                    str(target)], check=True)
    rms = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    on = duck[:, 0] > .8
    return dict(voice_db=round(float(rms(voice[on])), 1), bed_db=round(float(rms(bed[on])), 1))
