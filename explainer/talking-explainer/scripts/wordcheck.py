"""Find wrong words BEFORE the storyboard: names whisper misheard, unclear words, and words that differ from the script.

usage (film root): <py> <skill>/scripts/wordcheck.py [--script <script the user read>] [--selftest]
Reads src/timing/vo-words.json + ~/.talking-explainer/profile/glossary.json {"Right name": ["heard as", ...]}.
Writes src/timing/fixes.json: SPELLING for the captions, exact glossary hits only (the voice is never changed).
Everything else is printed for a person to judge. Then READ the transcript for meaning: a clearly spoken wrong word
("Stop delegating" for "Start delegating") looks perfect here. Tell the user the time and both words; never fake it.
"""
import json
import os
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

norm = lambda t: re.sub(r"[^\w]+", "", t.lower())


def flat(rows):
    return [w for r in rows for w in r["words"] if norm(w["w"])]


def known(words, glossary):
    """Exact alias phrases -> [{s, e, heard, to}]; longest alias first so a phrase beats a part of it."""
    ns, used, out = [norm(w["w"]) for w in words], set(), []
    pairs = sorted(((a, right) for right, al in glossary.items() for a in al), key=lambda p: -len(p[0].split()))
    for alias, right in pairs:
        al = [norm(x) for x in alias.split()]
        for i in range(len(ns) - len(al) + 1):
            span = range(i, i + len(al))
            if ns[i:i + len(al)] == al and not used & set(span):
                used |= set(span)
                out.append({"s": words[i]["s"], "e": words[span[-1]]["e"], "heard": alias, "to": right})
    return sorted(out, key=lambda f: f["s"]), used


def close(words, glossary, used):
    """Words that nearly match a name in the glossary."""
    names = {norm(p): p for right in glossary for p in right.split() if len(norm(p)) > 4}
    out = []
    for i, w in enumerate(words):
        n = norm(w["w"])
        if i in used or len(n) < 5 or any(n.startswith(k) for k in names):
            continue
        for k, p in names.items():
            if SequenceMatcher(None, n, k).ratio() >= .7:
                out.append((w["s"], w["w"].strip(), p))
                break
    return out


def against(words, script):
    """Where the take differs from the script that was read."""
    a, b = [norm(x) for x in script.split() if norm(x)], [norm(w["w"]) for w in words]
    return [(words[min(j1, len(words) - 1)]["s"], " ".join(a[i1:i2]) or "-", " ".join(b[j1:j2]) or "-")
            for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]


def main():
    words = flat(json.loads(Path("src/timing/vo-words.json").read_text(encoding="utf-8")))
    home = Path(os.environ.get("TALKING_EXPLAINER_HOME", Path.home() / ".talking-explainer"))
    g = home / "profile/glossary.json"
    glossary = json.loads(g.read_text(encoding="utf-8")) if g.exists() else {}
    fixes, used = known(words, glossary)
    out = Path("src/timing/fixes.json")
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    hand = [f for f in old if f.get("hand")]  # entries added by hand ("hand": true) survive a re-run
    out.write_text(json.dumps(hand + [f for f in fixes if all(f["e"] <= h["s"] or f["s"] >= h["e"] for h in hand)],
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(words)} words, {len(glossary)} names in the glossary")
    for f in fixes:
        print(f"  FIXED on screen  {f['s']:6.2f}  {f['heard']} -> {f['to']}")
    for s, w, p in close(words, glossary, used):
        print(f"  NAME?            {s:6.2f}  {w} (meant {p}?)")
    for i, w in enumerate(words):
        if w.get("p", 1) < .3 and i not in used and len(norm(w["w"])) > 3:
            print(f"  UNCLEAR          {w['s']:6.2f}  {w['w'].strip()} ({w['p']:.0%} sure)")
    if "--script" in sys.argv:
        text = Path(sys.argv[sys.argv.index("--script") + 1]).read_text(encoding="utf-8")
        for s, a, b in against(words, text):
            print(f"  DIFFERS          {s:6.2f}  script: {a} | take: {b}")
    print("Now read src/timing/vo-transcript.txt for meaning.")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        ws = [{"w": w, "s": i, "e": i + 1} for i, w in enumerate("Follow hardcoded tutorial for post tech engineering santiaco hardcoded".split())]
        gl = {"Heartcoded Tutorial": ["hardcoded tutorial"], "prompt engineering": ["post tech engineering"], "Santiago": []}
        fx, us = known(ws, gl)
        assert [(f["s"], f["e"], f["to"]) for f in fx] == [(1, 3, "Heartcoded Tutorial"), (4, 7, "prompt engineering")], fx
        assert (7, "santiaco", "Santiago") in close(ws, gl, us)
        assert against(ws[:3], "Follow Heartcoded tutorial") == [(1, "heartcoded", "hardcoded")]
        print("selftest ok")
    else:
        main()
