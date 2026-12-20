"""Generate a quiet instrumental score and edit accents, without downloaded assets."""
import array
import math
import random
import wave


def score(path, length, item, events):
    rate = 24000
    samples = array.array("f", [0]) * math.ceil(rate * length)
    rng = random.Random(item["topic_id"])
    # tempo in quarter notes per minute, roots in MIDI, and two scale degrees
    profiles = {
        "america": (86, (50, 46, 53, 48), (7, 14)),
        "body": (96, (52, 55, 50, 57), (7, 12)),
        "animals": (106, (53, 60, 57, 55), (12, 19)),
        "space": (72, (45, 41, 48, 43), (7, 19)),
        "everyday": (102, (55, 50, 52, 48), (7, 16)),
    }
    bpm, roots, intervals = profiles[item["category"]]
    beat = 60 / (bpm + rng.randint(-3, 3))

    def note(when, pitch, duration, volume, attack):
        start = int(when * rate)
        omega = math.tau * 440 * 2 ** ((pitch - 69) / 12)
        for n in range(min(len(samples) - start, int(duration*rate))):
            t = n / rate
            env = min(1, t/attack) * (1-t/duration)**2
            samples[start+n] += volume * env * (math.sin(omega*t) + .16*math.sin(omega*2.003*t))

    for bar in range(math.ceil(length / (4*beat))):
        offset = bar * beat * 4
        root = roots[bar % 4]
        note(offset, root, 5*beat, 450, .28)
        note(offset, root+7, 4*beat, 230, .25)
        for step in (0, 1.5, 3):
            note(offset + step*beat, root + rng.choice(intervals), 1.9*beat, 240, .02)
    for when, effect in events:
        if effect == "tick":
            note(when, 84, .14, 720, .006)
        elif effect == "reveal":
            for delay, semitones in enumerate((12, 19, 24)):
                note(when + delay*.09, roots[0] + semitones, 1., 540, .015)
        elif effect == "whoosh":
            low = 0.
            for k in range(int(rate*.38)):
                low = .87 * low + .13 * rng.uniform(-1,1)
                idx = int((when-.19)*rate)+k
                if 0 <= idx < len(samples):
                    samples[idx] += low * 1900 * math.sin(math.pi*k/(rate*.38))**2
    pcm = array.array("h", (int(v * min(1, n/(rate*.1), (len(samples)-n)/(rate*.8)))
                            for n,v in enumerate(samples)))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(pcm.tobytes())
