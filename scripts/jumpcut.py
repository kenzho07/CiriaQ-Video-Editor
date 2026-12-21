"""Remove silences from a video (jump cuts).

usage: python jumpcut.py in.mp4 out.mp4 [--noise -35] [--min-silence 0.35] [--pad 0.08] [--dry-run]
       python jumpcut.py --selftest
"""
import argparse
import re
import subprocess
import sys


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


def selftest():
    assert keep_segments([], 10, 0.1) == [(0.0, 10)]
    assert keep_segments([(2, 4)], 10, 0.1) == [(0.0, 2.1), (3.9, 10)]
    assert keep_segments([(0, 1), (5, None)], 8, 0) == [(1, 5)]
    got = keep_segments([(2, 2.1), (2.15, 4)], 10, 0.1)  # overlapping pads merge
    assert [(round(x, 3), round(y, 3)) for x, y in got] == [(0.0, 2.25), (3.9, 10)], got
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
    fps = frame_rate(a.input)
    expr = "+".join(f"between(t,{x:.3f},{b:.3f})" for x, b in segs)
    # shortcut: one select expression; for >~800 segments switch to trim+concat via a filter script
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", a.input,
                    # fps first: phone/screen recordings are often VFR, and N/FRAME_RATE would squeeze them
                    "-vf", f"fps={fps},select='{expr}',setpts=N/({fps})/TB",
                    "-af", f"aselect='{expr}',asetpts=N/SR/TB",
                    "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
                    "-c:a", "aac", "-b:a", "192k", a.output], check=True)


if __name__ == "__main__":
    main()
