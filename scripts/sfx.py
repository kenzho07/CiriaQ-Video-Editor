"""Generate a royalty-free sound-effects library (all synthesized, no samples, no copyright).

usage: python sfx.py OUT_DIR            # writes <name>.wav for every effect below
       python sfx.py --list
       python sfx.py --selftest
needs: numpy
"""
import os
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(SR * d)) / SR


def lp(x, k):
    """cheap low-pass: moving average of k samples."""
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same")


def sweep_sine(f0, f1, d, curve=2.0):
    t = t_(d)
    f = f0 + (f1 - f0) * (t / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def env_exp(d, tau):
    return np.exp(-t_(d) / tau)


def bell(f, d, tau=0.35):
    t = t_(d)
    parts = [(1, 1.0), (2.76, 0.4), (5.4, 0.2), (8.93, 0.08)]
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (tau / r ** 0.5)) for r, a in parts)


def noise_sweep(d, k_start, k_end, shape="bell"):
    """filtered noise whose brightness moves from k_start to k_end (smaller k = brighter)."""
    n = rng.standard_normal(int(SR * d))
    dark, bright = lp(n, max(k_start, k_end)), lp(n, min(k_start, k_end))
    t = t_(d) / d
    mix = t if k_end < k_start else 1 - t
    sig = dark * (1 - mix) + bright * mix * 0.6
    env = np.sin(np.pi * t) ** 1.5 if shape == "bell" else t ** 2.5
    return sig * env


def stereo(x, pan_from=0.0, pan_to=0.0):
    p = np.linspace(pan_from, pan_to, len(x))  # -1 left .. 1 right
    return np.stack([x * np.sqrt((1 - p) / 2), x * np.sqrt((1 + p) / 2)], axis=1)


def whoosh():
    return stereo(noise_sweep(0.6, 60, 6), -0.7, 0.7)


def swish():
    return stereo(noise_sweep(0.28, 25, 3), 0.5, -0.5)


def swipe():
    x = noise_sweep(0.16, 12, 2) + 0.15 * sweep_sine(800, 2400, 0.16) * np.sin(np.pi * t_(0.16) / 0.16)
    return stereo(x)


def riser():
    d = 1.6
    x = noise_sweep(d, 80, 3, shape="rise") + 0.35 * sweep_sine(180, 1400, d, 1.6) * (t_(d) / d) ** 2
    return stereo(x, -0.3, 0.3)


def boom():
    d = 1.4
    body = sweep_sine(85, 32, d, 0.5) * env_exp(d, 0.45)
    click = lp(rng.standard_normal(int(SR * d)), 3) * env_exp(d, 0.012) * 0.8
    rumble = lp(rng.standard_normal(int(SR * d)), 120) * env_exp(d, 0.3) * 4
    return stereo(body + click + rumble)


def thud():
    d = 0.35
    return stereo(sweep_sine(140, 50, d, 0.5) * env_exp(d, 0.09) + lp(rng.standard_normal(int(SR * d)), 8) * env_exp(d, 0.01) * 0.4)


def pop():
    d = 0.12
    return stereo(sweep_sine(950, 280, d, 0.6) * env_exp(d, 0.03))


def click():
    d = 0.05
    return stereo(np.sin(2 * np.pi * 2200 * t_(d)) * env_exp(d, 0.006) + rng.standard_normal(int(SR * d)) * env_exp(d, 0.002) * 0.5)


def tick():
    d = 0.04
    return stereo(np.sin(2 * np.pi * 1600 * t_(d)) * env_exp(d, 0.008))


def ding():
    return stereo(bell(1318.5, 0.9))


def chime():
    out = np.zeros(int(SR * 1.2))
    for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):
        b = bell(f, 0.9, 0.3) * 0.7
        s = int(i * 0.07 * SR)
        out[s:s + len(b)] += b[:len(out) - s]
    return stereo(out, -0.4, 0.4)


def sparkle():
    d = 0.9
    out = np.zeros(int(SR * d))
    for _ in range(28):
        f, s = rng.uniform(2500, 7500), int(rng.uniform(0, 0.55) * SR)
        b = np.sin(2 * np.pi * f * t_(0.12)) * env_exp(0.12, 0.025) * rng.uniform(0.3, 1)
        out[s:s + len(b)] += b
    return stereo(out * np.linspace(1, 0.3, len(out)), -0.6, 0.6)


def error():
    d = 0.32
    sq = np.sign(np.sin(2 * np.pi * 160 * t_(d)))
    gate = ((t_(d) % 0.16) < 0.11).astype(float)
    return stereo(lp(sq, 6) * gate * 0.5)


def glitch():
    d = 0.35
    out = np.zeros(int(SR * d))
    pos = 0
    while pos < len(out):
        L = int(rng.uniform(0.01, 0.05) * SR)
        kind = rng.integers(3)
        seg = (rng.standard_normal(L) if kind == 0 else np.sign(np.sin(2 * np.pi * rng.uniform(80, 900) * np.arange(L) / SR)) * 0.6
               if kind == 1 else np.zeros(L))
        out[pos:pos + L] = seg[:len(out) - pos]
        pos += L
    return stereo(out * 0.6, rng.uniform(-0.5, 0), rng.uniform(0, 0.5))


def bloop():
    d = 0.18
    return stereo(sweep_sine(300, 900, d, 0.7) * np.sin(np.pi * t_(d) / d) ** 2)


EFFECTS = {f.__name__: f for f in [whoosh, swish, swipe, riser, boom, thud, pop, click, tick, ding, chime, sparkle, error, glitch, bloop]}
USE = {
    "whoosh": "graphic/panel entrances, scene or topic changes",
    "swish": "jump-cut punch-ins, small slides, caption keyword hits",
    "swipe": "UI cards, lower thirds, tags sliding in",
    "riser": "build-up into a reveal/CTA (place so it ENDS on the hit)",
    "boom": "big reveal, hook slam, logo/CTA hit (1-3 per video)",
    "thud": "keyword pops, text slams (lighter than boom)",
    "pop": "icons, bubbles, small items appearing",
    "click": "buttons, toggles, cursor clicks",
    "tick": "number counters, timers",
    "ding": "checklist items, correct answers",
    "chime": "success, improvement, achievement",
    "sparkle": "logo shine, 'magic'/AI moments, premium reveal",
    "error": "wrong answer, weak point, mistake",
    "glitch": "tech/AI transitions, RGB glitch effects",
    "bloop": "chart bars rising, playful UI",
}


def write_wav(path, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.708  # peak -3 dBFS
    a, r = int(0.001 * SR), int(0.008 * SR)  # micro-fades: no clicks at start/end
    x[:a] *= np.linspace(0, 1, a)[:, None]
    x[-r:] *= np.linspace(1, 0, r)[:, None]
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def selftest():
    for name, fn in EFFECTS.items():
        x = fn()
        assert x.ndim == 2 and x.shape[1] == 2 and len(x) > SR * 0.03, name
        assert np.isfinite(x).all() and np.abs(x).max() > 0, name
    assert set(USE) == set(EFFECTS)
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if "--list" in sys.argv or len(sys.argv) < 2:
        for k, v in USE.items():
            print(f"{k:8s} {v}")
        return
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in EFFECTS.items():
        write_wav(os.path.join(out, name + ".wav"), fn())
    print(f"wrote {len(EFFECTS)} effects to {out}")


if __name__ == "__main__":
    main()
