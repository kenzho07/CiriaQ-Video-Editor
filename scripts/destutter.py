"""Find and cut stutters, false starts and repeated lines in a voice recording (audio only).

Whisper silently tidies up disfluencies when it hears a whole take, so `scan` transcribes SHORT chunks on their own:
the repeats then show up as text. It prints every chunk and flags likely repeats; a person (or Claude) decides what to
drop, because only meaning tells a stutter from deliberate emphasis. `cut` removes the chosen spans, each edge moved to
the quietest spot nearby, with a short crossfade; --max-pause also shortens every pause, breaths included (deadair.py
only sees true silence). The input file is never modified.

usage: python destutter.py scan in.mp3 [--lang tl] [--model medium] [--prompt "names"] [--from S] [--to S] [--json out.json]
       python destutter.py cut in.mp3 out.mp3 --drop 12.30-13.05,59.28-60.90 [--max-pause 0.24] [--snap 0.08]
       python destutter.py --selftest
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deadair import SR, decode, encode, render  # noqa: E402

HOP = 0.01  # loudness frame, seconds


def loudness(x):
    n = int(HOP * SR)
    f = x[:len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9)


def chunks(db, noise=-35.0, gap=0.12, longest=4.0):
    """Speech runs separated by >= gap of quiet, joined while the result stays under `longest` seconds."""
    runs, start, quiet = [], None, 0
    for i, loud in enumerate(db > noise):
        if loud:
            start, quiet = i if start is None else start, 0
        elif start is not None:
            quiet += 1
            if quiet * HOP >= gap:
                runs.append([start * HOP, (i - quiet + 1) * HOP])
                start = None
    if start is not None:
        runs.append([start * HOP, len(db) * HOP])
    out = []
    for r in runs:
        if out and r[1] - out[-1][0] <= longest:
            out[-1][1] = r[1]
        else:
            out.append(r)
    return out


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def repeats(words, longest=8, gap=3):
    """[(from, to, text)]: words said again within `gap` words. The span covers the FIRST try (the last take wins)."""
    ks, found, i = [norm(w["w"]) for w in words], [], 0
    while i < len(ks):
        hit = None
        for n in range(longest, 0, -1):
            for j in range(i + n, min(i + n + gap + 1, len(ks) - n + 1)):
                a, b = " ".join(ks[i:i + n]), " ".join(ks[j:j + n])
                if n == 1 and j > i + 1:  # a lone word ("ang ... ang") is normal speech unless back to back
                    continue
                if a and SequenceMatcher(None, a, b).ratio() >= 0.8:
                    hit = j
                    break
            if hit:
                break
        if hit:
            found.append((words[i]["s"], words[hit]["s"], " ".join(w["w"].strip() for w in words[i:hit])))
        i = hit or i + 1
    return found


def snap(t, db, reach):
    """Quietest frame within `reach` seconds of t, so a cut never lands inside a sound."""
    lo, hi = max(0, int((t - reach) / HOP)), min(len(db), int((t + reach) / HOP) + 1)
    return t if lo >= hi else (lo + int(np.argmin(db[lo:hi]))) * HOP + HOP / 2


def pauses(db, longest):
    """Middle part of every gap over `longest` seconds; a gap = 50 ms peaks 13 dB under the speech level, so breaths count."""
    n = len(db) // 5
    quiet = db[:n * 5].reshape(n, 5).max(1) < np.percentile(db, 95) - 13
    out, start = [], None
    for i, q in enumerate([*quiet, False]):
        if q and start is None:
            start = i
        elif not q and start is not None:
            a, b, start = start * 5 * HOP, i * 5 * HOP, None
            if b - a > longest + 0.02:
                out.append((a + longest / 2, b - longest / 2))
    return out


def keep_spans(drops, total):
    spans, t = [], 0.0
    for a, b in sorted(drops):
        if a > t:
            spans.append((t, a))
        t = max(t, b)
    if t < total:
        spans.append((t, total))
    return spans


def scan(a):
    from faster_whisper import WhisperModel
    x = decode(a.input)
    end = a.to or len(x) / SR
    todo = [c for c in chunks(loudness(x), a.noise, longest=a.chunk) if c[1] > a.start and c[0] < end]
    model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=4, num_workers=3)

    def hear(c):
        t0 = max(0.0, c[0] - 0.1)
        pcm = x[int(t0 * SR):int((c[1] + 0.1) * SR)][::SR // 16000]  # shortcut: no low-pass, fine for speech-to-text
        segs, _ = model.transcribe(pcm, language=a.lang, word_timestamps=True, condition_on_previous_text=False,
                                   vad_filter=False, initial_prompt=a.prompt)
        return [{"w": w.word, "s": round(t0 + w.start, 2), "e": round(t0 + w.end, 2)} for s in segs for w in s.words or []]

    with ThreadPoolExecutor(3) as pool:
        heard = list(pool.map(hear, todo))
    for c, ws in zip(todo, heard):
        print(f"{c[0]:7.2f}-{c[1]:7.2f}  " + " ".join(f"{w['w'].strip()}@{w['s']}" for w in ws))
    words = [w for ws in heard for w in ws]
    print("\nlikely repeats (first try -> check each one before dropping it):")
    for s, e, text in repeats(words):
        print(f"  {s:.2f}-{e:.2f}  {text}")
    if a.json:
        Path(a.json).write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")


def cut(a):
    if Path(a.input).resolve() == Path(a.output).resolve():
        sys.exit("output must differ from input - the original is never overwritten")
    x = decode(a.input)
    total, db, drops = len(x) / SR, loudness(x), []
    for part in a.drop.split(","):
        s, e = map(float, part.split("-"))
        if not 0 <= s < e <= total + 0.01:
            sys.exit(f"bad span {part}: need 0 <= from < to <= {total:.2f}")
        s2, e2 = snap(s, db, a.snap), snap(e, db, a.snap)
        if e2 > s2:
            drops.append((s2, e2))
            print(f"  drop {s2:7.2f} -> {e2:7.2f}  ({e2 - s2:.2f}s)")
        else:
            print(f"  WARNING: {part} was NOT cut, it is too short for --snap {a.snap}: run again with --snap 0")
    if a.max_pause:
        gaps = pauses(db, a.max_pause)
        drops += gaps
        print(f"  + {len(gaps)} pauses/breaths shortened to {a.max_pause:.2f}s")
    y = render(x, keep_spans(drops, total))
    encode(y, a.output)
    print(f"{len(drops)} cuts, {total:.2f}s -> {len(y) / SR:.2f}s\nwrote {a.output}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("input")
    s.add_argument("--lang", default="tl"); s.add_argument("--model", default="medium")
    s.add_argument("--prompt", default="Uh, um, ang- ang, yung- yung, I- I mean, mag- mag-")
    s.add_argument("--from", dest="start", type=float, default=0.0); s.add_argument("--to", type=float)
    s.add_argument("--noise", type=float, default=-35.0); s.add_argument("--json")
    s.add_argument("--chunk", type=float, default=4.0, help="longest chunk in seconds; shorter = more literal")
    c = sub.add_parser("cut"); c.add_argument("input"); c.add_argument("output")
    c.add_argument("--drop", required=True); c.add_argument("--snap", type=float, default=0.08)
    c.add_argument("--max-pause", type=float, help="shorten every longer pause (breaths included) to this")
    a = p.parse_args()
    scan(a) if a.cmd == "scan" else cut(a)


def selftest():
    say = lambda t: [{"w": w, "s": i, "e": i + 1} for i, w in enumerate(t.split())]
    assert repeats(say("ang ang AI agent")) == [(0, 1, "ang")]
    assert repeats(say("one instruction or one instruction, done")) == [(0, 3, "one instruction or")]
    assert repeats(say("ang chatbot at ang agent")) == []  # normal reuse of a small word is not a stutter
    assert keep_spans([(2, 3), (5, 6)], 8.0) == [(0.0, 2), (3, 5), (6, 8.0)]
    db = np.full(400, -10.0); db[100:130] = -60; db[205] = -60
    assert [[round(v, 2) for v in c] for c in chunks(db, longest=1.0)] == [[0.0, 1.0], [1.3, 4.0]]
    assert abs(snap(2.0, db, 0.08) - 2.055) < 1e-6
    db = np.full(400, -3.0); db[100:200] = -25  # 1 s of breath between words
    assert [[round(v, 2) for v in c] for c in pauses(db, 0.24)] == [[1.12, 1.88]]
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
