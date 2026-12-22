"""STUDIO VOICE: make a cheap-mic recording sound like a good one.

Level -> hum + background noise out -> quiet pauses -> EQ (bass, less mud, clarity, treble) -> softer S -> even loudness.
It measures the take first: a clean take gets light noise removal, a noisy one gets more. The timing stays the same.
The input is never modified. Run it FIRST, on the original take, and only once per take.

usage: python voice.py in.mp3 out_studio.mp3     (.wav works too)
       python voice.py in.mp4 out.mp4            (picture copied, only the voice changes)
       python voice.py --selftest
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deadair import SR, decode  # noqa: E402

SPEECH = -13.0  # dB; every threshold below assumes loud speech sits here
TONE = ("agate=threshold=0.022:ratio=2.5:range=0.1:attack=5:release=160:knee=4,"
        "bass=g=2:f=120,equalizer=f=320:t=q:w=1:g=-3,equalizer=f=550:t=q:w=1.2:g=-2.5,"
        "equalizer=f=3000:t=q:w=0.9:g=4,equalizer=f=4600:t=q:w=1.2:g=2.5,deesser=i=0.3:f=0.28,treble=g=2:f=10500,"
        "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=120:knee=6")
VIDEO = {".mp4", ".mov", ".mkv", ".m4v"}


def blocks(x, n=2400):
    b = x[:len(x) // n * n].reshape(-1, n)
    return b, 20 * np.log10(np.sqrt((b ** 2).mean(1)) + 1e-9)


def pipe(x, chain):
    raw = ["-f", "f32le", "-ar", str(SR), "-ac", "1"]
    r = subprocess.run(["ffmpeg", "-v", "error", *raw, "-i", "-", "-af", chain, *raw, "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def lufs(x):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", "ebur128", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    return float(r.stderr.decode(errors="ignore").rsplit("I:", 1)[1].split()[0])


def hum(x, lv, noise):
    """Mains hum harmonics that stand out in the quiet parts (a notch inside the voice range needs a real reason)."""
    n = 9600
    b, l = blocks(x, n)
    q = b[(l < noise + 6) & (l > -100)]
    if len(q) < 3:
        return []
    p = (np.abs(np.fft.rfft(q * np.hanning(n))) ** 2).mean(0)  # 5 Hz per bin
    return [f for f in (100, 120, 150, 180, 240)
            if p[f // 5] > 30 * np.median(np.r_[p[f // 5 - 6:f // 5 - 2], p[f // 5 + 3:f // 5 + 7]])]


def align(x, y):
    """Undo any delay the filters added, so words keep their exact time."""
    n = min(len(x), len(y), 30 * SR)
    c = np.fft.irfft(np.fft.rfft(y[:n], 2 * n) * np.conj(np.fft.rfft(x[:n], 2 * n)))
    d = int(np.argmax(c[:SR // 5]))
    y = y[d:]
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)], d


def speech_level(live):
    """Level of loud speech in dB, also when the file is mostly silence or background noise."""
    top = np.percentile(live, 99) if len(live) else -200
    if top < -70 or top - np.percentile(live, 5) < 6:  # nothing in there, or one even noise
        sys.exit("no voice found in this file")
    talk = live[live > top - 20]
    return float(np.percentile(live if len(talk) > 0.3 * len(live) else talk, 90))


def studio(x):
    hot = float(np.abs(x).max()) > 1.0
    _, lv = blocks(x)
    live = lv[lv > -100]
    x = x * 10 ** ((SPEECH - speech_level(live)) / 20)
    _, lv = blocks(x)
    noise = float(np.percentile(lv[lv > -100], 5))
    chain = ["highpass=f=70"]
    hums = hum(x, lv, noise)
    chain += [f"equalizer=f={f}:t=q:w=12:g=-18" for f in hums]
    if noise > -48:
        chain.append(f"afftdn=nr=30:nf={min(-20.0, noise + 5):.0f}")
    chain += ["afftdn=nr=12:nf=-50", TONE]
    y, delay = align(x, pipe(x, ",".join(chain)))
    y = pipe(y * 10 ** ((-16 - lufs(y)) / 20), "alimiter=limit=0.84:level=false:latency=true")
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)], {"hot": hot, "noise": noise, "hum": hums, "delay": delay}


def save(y, src, out):
    raw = ["-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-"]
    ext = out.suffix.lower()
    if ext in VIDEO:
        args = ["-i", str(src), *raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
    else:
        args = [*raw, *(["-c:a", "pcm_s16le"] if ext == ".wav" else ["-c:a", "libmp3lame", "-b:a", "192k"])]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, str(out)], input=y.astype(np.float32).tobytes(), check=True)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    if src.resolve() == out.resolve():
        sys.exit("output must differ from input - the original is never overwritten")
    y, r = studio(decode(src))
    save(y, src, out)
    print(f"wrote {out}  ({len(y) / SR:.2f}s, -16 LUFS)")
    print(f"background {r['noise'] - SPEECH:.0f} dB under the voice -> "
          f"{'strong' if r['noise'] > -48 else 'light'} noise removal; hum removed: {r['hum'] or 'none'}; delay undone: {r['delay']} samples")
    if r["hot"]:
        print("WARNING: recorded too loud (clipped). The crackle cannot be repaired: tell the user to lower the mic volume.")


def selftest():
    rng, t = np.random.default_rng(1), np.arange(8 * SR) / SR
    on = (t % 2 > 0.8).astype(np.float32)  # "speech" bursts with 0.8 s pauses
    voice = on * sum(np.sin(2 * np.pi * f * t) / k for k, f in enumerate((140, 280, 700, 1500, 3000), 1)) * 0.2
    noisy = (voice + 0.01 * rng.standard_normal(len(t)) + 0.02 * np.sin(2 * np.pi * 120 * t)).astype(np.float32)
    y, r = studio(noisy)
    pause = (t % 2 > 0.4) & (t % 2 < 0.7)
    snr = lambda z: 10 * np.log10((z[on > 0] ** 2).mean() / (z[pause] ** 2).mean())
    assert len(y) == len(noisy) and 120 in r["hum"], r
    assert snr(y) - snr(noisy) > 15, (snr(noisy), snr(y))
    assert np.abs(y).max() < 0.9
    start = lambda z: np.argmax(np.abs(z[int(0.7 * SR):SR]) > 0.25 * np.abs(z).max()) / SR
    assert abs(start(y) - start(voice)) < 0.02, (start(voice), start(y))
    _, quiet = studio((voice + 1e-4 * rng.standard_normal(len(t))).astype(np.float32))
    assert quiet["noise"] < -48 and not quiet["hum"], quiet
    long = 1e-3 * rng.standard_normal(60 * SR)  # 3 s of voice in a 60 s file: the noise must not become the "voice"
    long[20 * SR:23 * SR] += voice[SR:4 * SR]
    y2, _ = studio(long.astype(np.float32))
    assert (y2[40 * SR:50 * SR] ** 2).mean() < 1e-4 * (y2[20 * SR:23 * SR] ** 2).mean()
    try:
        studio((0.05 * rng.standard_normal(5 * SR)).astype(np.float32))
        raise AssertionError("noise was taken for a voice")
    except SystemExit:
        pass
    with tempfile.TemporaryDirectory() as d:
        save(y, None, Path(d) / "a.mp3")
        assert abs(len(decode(Path(d) / "a.mp3")) - len(y)) < 0.1 * SR
        late = Path(d) / "late.mkv"  # a video whose sound starts 0.5 s after the picture
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=32x32:d=3", "-itsoffset", "0.5", "-f", "lavfi",
                        "-i", "sine=d=2", "-c:v", "libx264", "-c:a", "pcm_s16le", str(late)], check=True)
        assert abs(np.argmax(np.abs(decode(late)) > 0.01) / SR - 0.5) < 0.03
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
