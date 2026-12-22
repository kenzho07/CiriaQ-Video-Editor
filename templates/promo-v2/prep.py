"""Cut dead air + crop + clean audio for raw/1.mp4, and write timeline data for Remotion."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".claude/skills/ciriaq-video-editor/scripts"))
from jumpcut import cut, on_frames  # noqa: E402

SRC, DUR = "../../raw/1.mp4", 57.96
REMOVE = [(0, 0.30), (1.90, 2.18), (3.08, 3.98), (14.0, 14.33), (32.38, 32.58), (51.58, 51.98), (56.45, DUR)]
FIX = {15: "review", 34: "true", 35: "or", 37: "questions,", 47: "gamit", 78: "of", 104: "starts"}

keep, cur = [], 0.0
for a, b in REMOVE:
    if a > cur:
        keep.append((cur, a))
    cur = b
if cur < DUR:
    keep.append((cur, DUR))
keep = [(a / 30, b / 30) for a, b in on_frames(keep, 30)]  # the words follow the frames that are really kept


def remap(t):
    """original time -> cut-timeline time (clamped into the nearest kept segment)."""
    out = 0.0
    for a, b in keep:
        if t < a:
            return out
        if t <= b:
            return out + t - a
        out += b - a
    return out


assert abs(remap(4.10) - (4.10 - 0.30 - 0.28 - 0.90)) < 0.06
segs, acc = [], 0.0
for a, b in keep:
    segs.append({"s": round(acc, 3), "e": round(acc + b - a, 3)}); acc += b - a
total = acc

words = json.load(open("words_medium.json", encoding="utf-8"))
words = [(remap(s), remap(e), FIX.get(i, t)) for i, (s, e, t) in enumerate(words)]
groups, cur = [], []  # like captions.group_words, but also breaks on commas
for w in words:
    if cur and (len(cur) >= 3 or w[0] - cur[-1][1] > 0.6 or cur[-1][2][-1:] in ".?!,"):
        groups.append(cur); cur = []
    cur.append(w)
groups.append(cur)
gi = []  # group index per word
for k, g in enumerate(groups):
    gi += [k] * len(g)

os.makedirs("motion/public", exist_ok=True)
json.dump({"total": round(total, 3), "segments": segs,
           "words": [{"s": round(s, 3), "e": round(e, 3), "t": t, "g": g} for (s, e, t), g in zip(words, gi)]},
          open("motion/src/data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{len(keep)} segments, {DUR:.2f}s -> {total:.2f}s, {len(groups)} caption groups")

if "--data-only" not in sys.argv:
    cut(SRC, "motion/public/cut.mp4", keep, "30", crf=14, abitrate="256k",
        vf="crop=1776:999:50:32,scale=1920:1080:flags=lanczos,setsar=1",
        af="volume=-10dB,highpass=f=80,lowpass=f=14000,afftdn=nf=-40,"
           "acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000")
