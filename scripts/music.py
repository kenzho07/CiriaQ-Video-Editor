"""Generate an original, royalty-free background music bed (synthesized, no samples, no copyright).

usage: python music.py OUT.wav --duration 54.1 [--mood upbeat|chill|cinematic|energetic|corporate] [--bpm N] [--seed 1]
       python music.py --selftest
The bed is written voice-friendly: no melody fighting the voice, soft pads, light drums.
mix.py still ducks it under speech and dips 1.5-4 kHz so it never competes with the voice.
needs: numpy
"""
import argparse
import sys
import wave

import numpy as np

SR = 48000

MOODS = {
    # bpm, progression (chords as midi notes), drums, arp rate per beat, swing
    "upbeat": dict(bpm=108, prog=[[48, 55, 64, 67], [43, 55, 62, 67], [45, 57, 64, 69], [41, 57, 60, 65]], drums="pop", arp=2),
    "corporate": dict(bpm=100, prog=[[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]], drums="pop", arp=2),
    "chill": dict(bpm=84, prog=[[41, 57, 60, 64], [40, 55, 59, 62], [38, 57, 60, 65], [36, 55, 59, 64]], drums="lofi", arp=1),
    "cinematic": dict(bpm=72, prog=[[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]], drums="cine", arp=2),
    "energetic": dict(bpm=124, prog=[[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]], drums="edm", arp=4),
}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Track:
    def __init__(self, seconds, seed):
        self.buf = np.zeros((int(SR * seconds) + SR * 4, 2))
        self.rng = np.random.default_rng(seed)

    def add(self, x, at, pan=0.0, gain=1.0):
        s = int(at * SR)
        if s >= len(self.buf):
            return
        x = x[: len(self.buf) - s] * gain
        self.buf[s:s + len(x), 0] += x * np.sqrt((1 - pan) / 2)
        self.buf[s:s + len(x), 1] += x * np.sqrt((1 + pan) / 2)


def tone(f, d, harmonics=1, rolloff=0.6, detune=0.0):
    t = np.arange(int(SR * d)) / SR
    x = np.zeros_like(t)
    for n in range(1, harmonics + 1):
        x += np.sin(2 * np.pi * f * n * t * (1 + detune)) * rolloff ** (n - 1) / n
    return x


def adsr(n, a, r, sus=1.0):
    e = np.full(n, sus)
    A, R = min(n, int(a * SR)), min(n, int(r * SR))
    e[:A] = np.linspace(0, sus, A)
    if R:
        e[-R:] *= np.linspace(1, 0, R)
    return e


def pluck_env(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def kick(rng, big=False):
    d = 0.5 if not big else 1.2
    t = np.arange(int(SR * d)) / SR
    f = 45 + 110 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.16 if not big else 0.5))


def snare(rng):
    d = 0.25
    n = rng.standard_normal(int(SR * d))
    hp = n - np.convolve(n, np.ones(6) / 6, "same")
    t = np.arange(len(n)) / SR
    return (hp * 0.8 + 0.3 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t / 0.06)


def hat(rng, open_=False):
    d = 0.18 if open_ else 0.05
    n = rng.standard_normal(int(SR * d))
    hp = n - np.convolve(n, np.ones(3) / 3, "same")
    return hp * np.exp(-np.arange(len(n)) / ((0.06 if open_ else 0.012) * SR))


def generate(duration, mood="upbeat", bpm=None, seed=1):
    m = MOODS[mood]
    bpm = bpm or m["bpm"]
    beat = 60 / bpm
    bar = beat * 4
    bars = int(np.ceil(duration / bar)) + 1
    tr = Track(bars * bar, seed)
    rng = tr.rng
    for b in range(bars):
        t0 = b * bar
        chord = m["prog"][b % len(m["prog"])]
        intro, last = b < 2, b >= bars - 2
        # pad: soft detuned additive saw, gently swelling
        for note in chord[1:]:
            for det, pan in [(-0.0015, -0.5), (0.0015, 0.5)]:
                x = tone(hz(note), bar + 0.4, harmonics=5, rolloff=0.55, detune=det)
                tr.add(x * adsr(len(x), 0.35, 0.5) * (1 + 0.05 * np.sin(np.arange(len(x)) / SR * 2 * np.pi * 0.25)), t0, pan, 0.035)
        # bass
        root = chord[0] - 12 if chord[0] >= 48 else chord[0]
        if not intro or mood == "cinematic":
            steps = [0, 2] if mood in ("chill", "cinematic") else [0, 1, 1.5, 2, 3, 3.5] if mood != "energetic" else [0.5, 1.5, 2.5, 3.5]
            for s in steps:
                d = beat * (2 if mood == "cinematic" else 0.9)
                x = tone(hz(root), d, harmonics=3, rolloff=0.4)
                tr.add(x * pluck_env(len(x), 0.25 if mood != "cinematic" else 0.9) * adsr(len(x), 0.005, 0.03), t0 + s * beat, 0, 0.20)
        # arp pluck (above the voice range is avoided by staying around C4-C6 softly)
        rate = m["arp"]
        tones = [n + 12 for n in chord[1:]] + [chord[1] + 24]
        for i in range(4 * rate):
            if mood == "chill" and rng.random() < 0.35:
                continue
            n = tones[i % len(tones)] if mood != "cinematic" else tones[(i * 2) % len(tones)]
            d = beat / rate * 1.6
            x = tone(hz(n), d, harmonics=2, rolloff=0.25)
            tr.add(x * pluck_env(len(x), 0.12 if mood != "cinematic" else 0.4) * adsr(len(x), 0.003, 0.05),
                   t0 + i * beat / rate, -0.4 if i % 2 else 0.4, 0.045)
        # drums
        if intro or last and b == bars - 1:
            continue
        dr = m["drums"]
        for q in range(4):
            tq = t0 + q * beat
            if dr in ("pop", "edm") or (dr == "lofi" and q in (0, 2)) or (dr == "cine" and q == 0 and b % 2 == 0):
                tr.add(kick(rng, big=dr == "cine"), tq, 0, 0.55 if dr != "cine" else 0.7)
            if dr in ("pop", "edm", "lofi") and q in (1, 3):
                tr.add(snare(rng), tq + (0.02 if dr == "lofi" else 0), 0, 0.22 if dr != "lofi" else 0.15)
            if dr in ("pop", "edm", "lofi"):
                for h in (0, 0.5):
                    tr.add(hat(rng, open_=dr == "edm" and h == 0.5), tq + h * beat + (0.03 if dr == "lofi" and h else 0),
                           0.3, 0.07 if dr != "lofi" else 0.05)
    x = tr.buf[: int(SR * duration)]
    fade_in, fade_out = int(SR * 1.0), int(SR * min(2.5, duration / 4))
    x[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    x[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    x = np.tanh(x * 1.2)  # gentle glue/saturation
    return x / max(1e-9, np.abs(x).max()) * 0.8


def write_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def selftest():
    for mood in MOODS:
        x = generate(6, mood)
        assert x.shape == (SR * 6, 2) and np.isfinite(x).all(), mood
        assert 0.5 < np.abs(x).max() <= 0.8001, mood
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--duration", type=float, required=True)
    p.add_argument("--mood", choices=MOODS, default="upbeat")
    p.add_argument("--bpm", type=float)
    p.add_argument("--seed", type=int, default=1, help="change for a different variation")
    a = p.parse_args()
    write_wav(a.output, generate(a.duration, a.mood, a.bpm, a.seed))
    print(f"wrote {a.output} ({a.mood}, {a.duration:.1f}s)")


if __name__ == "__main__":
    main()
