"""Remove silences from a video (jump cuts).

usage: python jumpcut.py in.mp4 out.mp4 [--noise -35] [--min-silence 0.35] [--pad 0.08] [--dry-run]
       python jumpcut.py --selftest
"""
import argparse
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

SR = 48000


def detect_silences(path, noise_db, min_silence):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def frame_rate(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def keep_segments(silences, total, pad, min_keep=0.15):
    """Invert silence ranges into speech ranges, padded so words aren't clipped."""
    keep, cur = [], 0.0
    for s, e in silences:
        e = total if e is None else e
        a, b = max(0.0, cur - pad), min(total, max(0.0, s) + pad)
        if b - a >= min_keep:
            keep.append((a, b))
        cur = e
    if total - cur > 0:
        a = max(0.0, cur - pad)
        if total - a >= min_keep:
            keep.append((a, total))
    merged = []  # padding can make neighbours overlap
    for a, b in keep:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged


def either(terms):
    """a+b+c.. as a balanced tree: ffmpeg refuses a flat sum of more than 100 terms."""
    if len(terms) == 1:
        return terms[0]
    half = len(terms) // 2
    return f"({either(terms[:half])}+{either(terms[half:])})"


def on_frames(segs, fps):
    """Segments as whole video frames [(first, end)], so picture and sound can be cut at exactly the same time."""
    out = []
    for a, b in segs:
        a, b = round(a * fps), round(b * fps)
        if out:
            a = max(a, out[-1][1])
        if b > a:
            out.append((a, b))
    return out


def cut(src, out, segs, fps, vf="", af="", crf=16, abitrate="192k"):
    """Keep only `segs` (seconds). `vf` / `af` = extra filters after the cut."""
    rate = Fraction(fps)
    frames = on_frames(segs, rate)
    expr = either([f"between(n,{a},{b - 1})" for a, b in frames])
    # shortcut: Windows takes ~32k characters per command = ~1300 cuts; split the video for more
    if len(expr) > 30000:
        sys.exit(f"{len(frames)} cuts are too many for one run: split the video in two, or raise --min-silence")
    # the sound is cut here by sample, not by ffmpeg's aselect: that keeps whole 21 ms blocks and drifts at every cut.
    # first_pts/async: sound that starts late or has gaps keeps its real time
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-map", "0:a:0", "-af", f"aresample={SR}:async=1:first_pts=0",
                        "-ac", "2", "-f", "s16le", "-"], capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit("this video has no readable sound, so there is nothing to cut by silence")
    x = np.frombuffer(r.stdout, np.int16).reshape(-1, 2)
    at = [(round(a / rate * SR), round(b / rate * SR)) for a, b in frames]
    x = np.pad(x, ((0, max(0, at[-1][1] - len(x))), (0, 0)))
    y = np.concatenate([x[a:b] for a, b in at])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", str(src),
                    "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map", "0:v:0", "-map", "1:a",
                    # fps first: phone/screen recordings are often VFR, and frame numbers need a steady rate
                    "-vf", f"fps={fps}:start_time=0,select='{expr}',setpts=N/({fps})/TB" + (f",{vf}" if vf else ""),
                    *(["-af", af] if af else []),
                    "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", abitrate, str(out)], input=y.tobytes(), check=True)


def sync_test(cuts=150):
    """Cut a made-up video whose flash and beep start together; they must still match after every cut."""
    rng, fps, t, on = np.random.default_rng(2), 30, 0.5, []
    while len(on) <= cuts:
        on.append(round(t * fps))
        t += 0.7 + rng.uniform(0, 0.1)
    total = on[-1] + fps
    light, sound = np.zeros((total, 32 * 32), np.uint8), np.zeros(total * SR // fps, np.int16)
    for f in on:
        light[f:f + 6] = 255
        s = f * SR // fps
        sound[s:s + SR // 5] = 12000 * np.sin(2 * np.pi * 440 * np.arange(SR // 5) / SR)
    with tempfile.TemporaryDirectory() as d:
        a, b, w = Path(d, "a.mkv"), Path(d, "b.mp4"), Path(d, "s.raw")
        w.write_bytes(sound.tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "32x32", "-r", "30", "-i", "-",
                        "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", str(w), "-c:v", "libx264", "-preset", "ultrafast",
                        "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(a)], input=light.tobytes(), check=True)
        segs = keep_segments(detect_silences(str(a), -35, 0.35), duration(str(a)), 0.08)
        assert len(segs) > cuts, len(segs)
        cut(a, b, segs, frame_rate(str(a)))
        raw = lambda *o: subprocess.run(["ffmpeg", "-v", "error", "-i", str(b), *o, "-"], capture_output=True, check=True).stdout
        v = np.frombuffer(raw("-pix_fmt", "gray", "-f", "rawvideo"), np.uint8).reshape(-1, 32 * 32).mean(1) > 128
        x = np.abs(np.frombuffer(raw("-ac", "1", "-f", "s16le"), np.int16).astype(np.float32))
        loud = np.convolve(x, np.ones(240) / 240, "same") > 1500
    see, hear = (np.nonzero(z[1:] & ~z[:-1])[0] + 1 for z in (v, loud))
    assert len(see) == len(hear) == cuts + 1, (len(see), len(hear))
    off = np.abs(see / fps - hear / SR).max()
    assert off < 0.02, f"picture and sound are {off * 1000:.0f} ms apart"


def selftest():
    assert on_frames([(0, 1.01), (1.02, 2)], 30) == [(0, 30), (31, 60)]
    assert either(list("abc")) == "(a+(b+c))"
    assert keep_segments([], 10, 0.1) == [(0.0, 10)]
    assert keep_segments([(2, 4)], 10, 0.1) == [(0.0, 2.1), (3.9, 10)]
    assert keep_segments([(0, 1), (5, None)], 8, 0) == [(1, 5)]
    got = keep_segments([(2, 2.1), (2.15, 4)], 10, 0.1)  # overlapping pads merge
    assert [(round(x, 3), round(y, 3)) for x, y in got] == [(0.0, 2.25), (3.9, 10)], got
    sync_test()
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--noise", type=float, default=-35, help="silence threshold dB (higher = more cutting)")
    p.add_argument("--min-silence", type=float, default=0.35, help="shortest pause to cut, seconds")
    p.add_argument("--pad", type=float, default=0.08, help="seconds kept around speech")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    total = duration(a.input)
    segs = keep_segments(detect_silences(a.input, a.noise, a.min_silence), total, a.pad)
    if not segs:
        sys.exit("everything is silent at this threshold; try a lower --noise (e.g. -45)")
    kept = sum(b - x for x, b in segs)
    print(f"{len(segs)} segments, {total:.1f}s -> {kept:.1f}s")
    if a.dry_run:
        for x, b in segs:
            print(f"{x:8.2f} - {b:8.2f}")
        return
    cut(a.input, a.output, segs, frame_rate(a.input))


if __name__ == "__main__":
    main()
