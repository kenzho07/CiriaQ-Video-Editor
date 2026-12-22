"""Remove dead air from a VOICE RECORDING (audio only) while keeping natural breaths.

Every pause longer than --min-silence is shortened to --keep seconds (split evenly around the cut); the silence
before the first word and after the last is trimmed to --edge. Each cut gets a short crossfade (no clicks).
The input file is never modified. Use it before any timing work (talking explainer takes, voiceovers).

usage: python deadair.py in.mp3 out.mp3 [--noise -35] [--min-silence 0.5] [--keep 0.35] [--edge 0.3] [--from SEC] [--dry-run]
       python deadair.py --selftest
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from jumpcut import detect_silences  # noqa: E402

SR = 48000
XF = 0.015  # crossfade at each cut, seconds


def decode(path):
    # first_pts/async: sound that starts after the picture, or has gaps, keeps its real time
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", f"aresample={SR}:async=1:first_pts=0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def plan(silences, total, min_sil, keep, edge):
    """Return the kept (start, end) spans in seconds."""
    cuts = []  # (cut_from, cut_to) = removed spans
    for s, e in silences:
        e = total if e is None else e
        s = max(0.0, s)
        if s <= 0.001:  # leading silence
            if e - s > edge:
                cuts.append((0.0, e - edge))
        elif e >= total - 0.001:  # trailing silence
            if e - s > edge:
                cuts.append((s + edge, total))
        elif e - s > min_sil:
            half = keep / 2
            cuts.append((s + half, e - half))
    spans, t = [], 0.0
    for a, b in cuts:
        if a > t:
            spans.append((t, a))
        t = max(t, b)
    if t < total:
        spans.append((t, total))
    return spans


def render(x, spans):
    n = int(XF * SR)
    out = None
    for a, b in spans:
        seg = x[int(a * SR):int(b * SR)].copy()
        if out is None or len(seg) <= n or len(out) <= n:
            out = seg if out is None else np.concatenate([out, seg])
            continue
        ramp = np.linspace(0, 1, n, dtype=np.float32)
        mixed = out[-n:] * (1 - ramp) + seg[:n] * ramp
        out = np.concatenate([out[:-n], mixed, seg[n:]])
    return out


def encode(y, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "192k", str(path)], input=y.astype(np.float32).tobytes(), check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--noise", type=float, default=-35)
    p.add_argument("--min-silence", type=float, default=0.5, help="pauses longer than this get shortened")
    p.add_argument("--keep", type=float, default=0.35, help="seconds of pause left at each cut")
    p.add_argument("--edge", type=float, default=0.3, help="silence kept before the first / after the last word")
    p.add_argument("--from", dest="start", type=float, default=0.0,
                   help="speech starts here: drop everything before it minus --edge (clicks, mic bumps)")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if Path(a.input).resolve() == Path(a.output).resolve():
        sys.exit("output must differ from input - the original is never overwritten")
    x = decode(a.input)
    total = len(x) / SR
    sil = detect_silences(a.input, a.noise, min(a.min_silence, a.edge))
    spans = plan(sil, total, a.min_silence, a.keep, a.edge)
    if a.start:
        t0 = max(0.0, a.start - a.edge)
        spans = [(max(x0, t0), x1) for x0, x1 in spans if x1 > t0]
    kept = sum(b - a_ for a_, b in spans)
    print(f"{len(spans) - 1} cuts, {total:.2f}s -> {kept:.2f}s (removed {total - kept:.2f}s)")
    for (a1, b1), (a2, _) in zip(spans, spans[1:]):
        print(f"  cut {b1:7.2f} -> {a2:7.2f}  ({a2 - b1:.2f}s)")
    if not a.dry_run:
        encode(render(x, spans), a.output)
        print("wrote", a.output)


def selftest():
    total = 10.0
    sil = [(0.0, 2.0), (4.0, 5.0), (6.0, 6.3), (9.0, None)]
    spans = plan(sil, total, 0.5, 0.35, 0.3)
    assert spans == [(1.7, 4.175), (4.825, 9.3)], spans  # head trimmed, 1s pause -> 0.35, 0.3s pause kept, tail trimmed
    x = np.ones(int(total * SR), np.float32)
    y = render(x, spans)
    assert abs(len(y) / SR - (2.475 + 4.475 - XF)) < 0.002, len(y) / SR
    assert np.allclose(y, 1.0, atol=1e-5)  # crossfade between equal signals is seamless
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
