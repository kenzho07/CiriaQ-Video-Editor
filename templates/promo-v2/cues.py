"""SFX cue sheet for 1.mp4, timed to the same word anchors as motion/src/Main.tsx."""
import json

d = json.load(open("motion/src/data.json", encoding="utf-8"))
W = d["words"]
ws = lambda i: W[i]["s"]
we = lambda i: W[i]["e"]
cues = []


def cue(t, sfx, gain=0.7):
    cues.append({"t": round(max(0.0, t), 3), "sfx": sfx, "gain": gain})


# hook
cue(0.0, "boom", 0.9)
cue(ws(3) - 0.03, "thud", 0.6); cue(ws(3), "swish", 0.5)
cue(ws(7) - 1.6, "riser", 0.45)                      # ends exactly on the title hit
# title reveal
cue(ws(7) - 0.25, "whoosh", 0.7); cue(ws(7), "boom", 0.75); cue(ws(7) + 0.2, "sparkle", 0.6)
cue(ws(11), "swipe", 0.7)                              # top tag slides in
# feature checklist
listStart = ws(29) - 0.1
cue(listStart - 0.2, "whoosh", 0.7)
for i in (29, 31, 34, 38, 41):
    cue(ws(i), "ding", 0.55)
# learn-smarter cards
cue(ws(44) - 0.2, "whoosh", 0.7)
for i in (49, 51, 54):
    cue(ws(i), "pop", 0.85)
# progress chart
cue(ws(61) - 0.2, "whoosh", 0.7)
for k in range(5):
    cue(ws(61) + 0.12 + k * 0.07, "bloop", 0.35)
cue(ws(65), "click", 0.6)                              # score appears
cue(ws(70), "error", 0.45)                             # weak area turns red
cue(ws(73), "chime", 0.7)                              # improved -> green
# "hindi lang basta review" + keyword pops
cue(ws(81), "glitch", 0.45)
for i in (88, 90, 97):
    cue(ws(i) - 0.08, "swish", 0.45); cue(ws(i) - 0.02, "thud", 0.7)
# journey -> CTA
cue(ws(100) - 0.2, "whoosh", 0.65)
cue(ws(106) - 1.6, "riser", 0.6)
cue(ws(106), "boom", 1.0); cue(ws(106) + 0.25, "sparkle", 0.7)
cue(ws(110), "pop", 0.85)
cue(ws(113), "chime", 0.6)
cue(ws(117), "pop", 0.75)
cue(d["total"] - 0.55, "whoosh", 0.5)

# soft swish on every jump cut that has no other cue within 0.4 s
for s in d["segments"][1:]:
    if all(abs(c["t"] - s["s"]) > 0.4 for c in cues):
        cue(s["s"] - 0.1, "swish", 0.35)

cues.sort(key=lambda c: c["t"])
json.dump(cues, open("cues.json", "w"), indent=1)
print(len(cues), "cues")
