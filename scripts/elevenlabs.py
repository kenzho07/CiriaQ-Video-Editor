"""Voice from a SCRIPT with ElevenLabs: one MP3 plus the exact time of every word (no transcribing needed).

usage: python elevenlabs.py --setup                               (the user runs it: key is typed hidden, saved outside the skill)
       python elevenlabs.py script.txt out_dir                    (FREE: shows the credits needed, makes nothing)
       python elevenlabs.py script.txt out_dir --spend 1300       (makes the voice; never uses more credits than this)
       python elevenlabs.py script.txt out_dir --redo 3 --spend N (says paragraph 3 again; the others are not paid twice)
       python elevenlabs.py --sync out_dir heard/vo-words.json     (after transcribe.py: script words, times from the real sound)
       python elevenlabs.py --selftest                            (no key, no internet, no credits)
script: plain paragraphs with an empty line between them, or a SCRIPT.md with a "## Script" part.
        {CiriaQ|Siria Kyu} = shown on screen as CiriaQ, read aloud as Siria Kyu.
writes: out_dir/vo.mp3, vo-words.json + vo-transcript.txt (same shape as transcribe.py), parts/ (paid takes, kept for reuse)
"""
import argparse
import base64
import difflib
import getpass
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from deadair import SR, XF, decode, encode, plan, render  # noqa: E402
from jumpcut import detect_silences  # noqa: E402

API = "https://api.elevenlabs.io/v1"
CONFIG = Path(os.environ.get("TALKING_EXPLAINER_HOME") or Path.home() / ".talking-explainer") / "elevenlabs.json"
SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True, "speed": 1.0}
GAP = 0.12  # pause between paragraphs, and what is left of any pause over 0.25 s


def call(path, key, body=None):
    req = urllib.request.Request(API + path, data=body and json.dumps(body).encode(),
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs answered {e.code}: {e.read().decode(errors='replace')[:400]}") from None
    except OSError as e:
        raise RuntimeError(f"no answer from ElevenLabs: {e}") from None


def paragraphs(text):
    part = re.search(r"^## Script\b.*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    text = re.sub(r"^#.*$", "", part[1] if part else text, flags=re.M)
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]


def split_marks(par):
    """'{CiriaQ|Siria Kyu} ito' -> what is read aloud + [(start, end, shown)] spans in it."""
    spoken, marks, at = "", [], 0
    for m in re.finditer(r"\{([^{}|]+)\|([^{}|]+)\}", par):
        spoken += par[at:m.start()]
        marks.append((len(spoken), len(spoken) + len(m[2]), m[1]))
        spoken += m[2]
        at = m.end()
    spoken += par[at:]
    if re.search(r"[{}]", spoken):
        raise ValueError(f"wrong mark, write it as {{shown|read aloud}}: {par[:80]}")
    return spoken, marks


def words_of(spoken, marks, al):
    """Character times -> [word on screen, start, end]."""
    if not al or "".join(al["characters"]) != spoken:
        return None
    ch, s, e = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    at = [i for i, c in enumerate(ch) for _ in c]  # text position -> index in the time lists
    out = []
    # a word = no spaces, except inside a mark
    inside = {i for a, b, _ in marks for i in range(a, b)}
    i = 0
    while i < len(spoken):
        if spoken[i].isspace() and i not in inside:
            i += 1
            continue
        j = i
        while j < len(spoken) and (j in inside or not spoken[j].isspace()):
            j += 1
        shown = spoken[i:j]
        for a, b, to in reversed(marks):
            if i <= a < j:
                shown = shown[:a - i] + to + shown[b - i:]
        out.append([shown, s[at[i]], e[at[j - 1]]])
        i = j
    return out


def moved(t, spans):
    """Time in the joined voice -> time after the pauses were shortened."""
    done = 0.0
    for a, b in spans:
        if t <= b:
            return done + max(0.0, t - a)
        done += b - a - XF
    return done + XF


def rows_of(words):
    rows, cur = [], []
    for i, (w, s, e) in enumerate(words):
        cur.append({"w": " " + w, "s": round(s, 2), "e": round(e, 2), "p": 1.0})
        if w.rstrip("\"')”’")[-1:] in (".", "?", "!") or i == len(words) - 1:
            rows.append({"s": cur[0]["s"], "e": cur[-1]["e"], "text": "".join(x["w"] for x in cur).strip(), "words": cur})
            cur = []
    return rows


def write_rows(out, rows):
    (out / "vo-words.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (out / "vo-transcript.txt").write_text("".join(f"[{r['s']:7.2f}] {r['text']}\n" for r in rows), encoding="utf-8")


def sync(out, heard):
    """v4 gives word times up to 0.45 s off: keep the script's words, take the times transcribe.py heard."""
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    rows = load(Path(out) / "vo-words.json")

    def letters(words):  # every letter with its own (start, end) inside the word
        o = []
        for n, w in enumerate(words):
            t = [c for c in w["w"].lower() if c.isalnum()]
            d = (w["e"] - w["s"]) / max(1, len(t))
            o += [(c, w["s"] + i * d, w["s"] + (i + 1) * d, n) for i, c in enumerate(t)]
        return o
    words = [w for r in rows for w in r["words"]]
    a, b = letters(words), letters([w for r in load(heard) for w in r["words"]])
    got = {}
    for i, j, k in difflib.SequenceMatcher(None, [x[0] for x in a], [x[0] for x in b], False).get_matching_blocks():
        for q in range(k):
            got.setdefault(a[i + q][3], []).append(b[j + q][1:3])
    size = [sum(c.isalnum() for c in w["w"]) for w in words]
    ok = {n for n, g in got.items() if len(g) >= .6 * size[n]}
    if len(ok) < .8 * len(words):
        sys.exit(f"only {len(ok)} of {len(words)} words were heard: is it the same voice? Nothing was changed.")
    for n, w in enumerate(words):
        if n in ok:
            w["s"], w["e"] = round(got[n][0][0], 2), round(got[n][-1][1], 2)
    for w, nxt in zip(words, words[1:]):  # words not heard keep their time, but never overlap
        nxt["s"] = max(nxt["s"], w["s"] + .04)
        w["e"] = round(min(max(w["e"], w["s"] + .04), nxt["s"]), 2)
        nxt["s"], nxt["e"] = round(nxt["s"], 2), round(max(nxt["e"], nxt["s"] + .04), 2)
    for r in rows:
        r["s"], r["e"] = r["words"][0]["s"], r["words"][-1]["e"]
    write_rows(Path(out), rows)
    print(f"{len(ok)} of {len(words)} words timed from the sound")


def part_file(out, spoken, voice, model):
    name = hashlib.sha256(json.dumps([spoken, voice, model, SETTINGS]).encode()).hexdigest()[:16]
    return out / "parts" / f"{name}.json"


def make(script, out, voice, model, key, spend=None, redo=()):
    out = Path(out)
    pars = [split_marks(p) for p in paragraphs(Path(script).read_text(encoding="utf-8-sig"))]
    if not pars:
        sys.exit("the script is empty")
    if any(len(sp) > 5000 for sp, _ in pars):
        sys.exit("a paragraph is over 5000 letters: split it with an empty line")
    if any(not 1 <= r <= len(pars) for r in redo):
        sys.exit(f"--redo: the script has paragraphs 1 to {len(pars)}")
    files = [part_file(out, sp, voice, model) for sp, _ in pars]
    todo = [i for i, f in enumerate(files) if i + 1 in redo or not f.exists()]
    # shortcut: counts 1 credit per letter; Flash/Turbo models cost half, so they are over-counted
    need = sum(len(pars[i][0]) for i in todo)
    print(f"{len(pars)} paragraphs, {sum(len(sp) for sp, _ in pars)} letters; to make: {len(todo)} paragraphs = up to {need} credits")
    left = None
    if key and need:
        try:
            sub = json.loads(call("/user/subscription", key))
            left = sub["character_limit"] - sub["character_count"]
            print(f"credits left this month: {left}")
        except (RuntimeError, KeyError, ValueError) as e:
            print(f"credits left: unknown ({e})")
    if need and spend is None:
        print(f"nothing was made. After the user's OK, run it again with --spend {need}")
        return
    if need and need > spend:
        sys.exit(f"STOP: this needs {need} credits, only {spend} were approved. Nothing was made.")
    if left is not None and need > left:
        sys.exit(f"STOP: this needs {need} credits, only {left} are left. Nothing was made.")
    if need and not key:
        sys.exit("no API key yet: run  python elevenlabs.py --setup")
    (out / "parts").mkdir(parents=True, exist_ok=True)
    for i in todo:
        body = {"text": pars[i][0], "model_id": model, "voice_settings": SETTINGS}
        if "v3" not in model:  # keeps the tone flowing between paragraphs
            body |= {k: pars[j][0] for k, j in (("previous_text", i - 1), ("next_text", i + 1)) if 0 <= j < len(pars)}
        try:
            raw = call(f"/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128", key, body)
        except RuntimeError as e:
            sys.exit(f"paragraph {i + 1} failed: {e}\nFinished paragraphs are saved; running it again does not pay for them twice.")
        if files[i].exists():
            os.replace(files[i], files[i].with_suffix(".prev"))  # paid for: keep the take it replaces
        tmp = files[i].with_suffix(".tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, files[i])
        print(f"  paragraph {i + 1}: done")

    pcm, words, t, untimed = [], [], 0.0, []
    with tempfile.TemporaryDirectory() as d:
        for n, ((spoken, marks), f) in enumerate(zip(pars, files), 1):
            r = json.loads(f.read_bytes())
            mp3 = Path(d) / "part.mp3"
            mp3.write_bytes(base64.b64decode(r["audio_base64"]))
            x = decode(mp3)
            timed = words_of(spoken, marks, r.get("alignment"))
            if timed is None:
                untimed.append(n)
            words += [[w, t + s, t + e] for w, s, e in timed or []]
            pcm += [x, np.zeros(int(GAP * SR), np.float32)]
            t += (len(pcm[-2]) + len(pcm[-1])) / SR
        joined = np.concatenate(pcm)
        whole = Path(d) / "whole.mp3"
        encode(joined, whole)
        # -36: a cloned voice has breath and room sound at about -46 between words, peaks near -37
        spans = plan(detect_silences(str(whole), -36, 0.25), len(joined) / SR, 0.25, GAP, 0.3)
    voice_out = render(joined, spans)
    encode(voice_out, out / "vo.mp3")
    if untimed:  # the voice is paid for: keep it, but never write wrong word times
        for f in ("vo-words.json", "vo-transcript.txt"):
            (out / f).unlink(missing_ok=True)
        print(f"{out / 'vo.mp3'} is ready, but ElevenLabs gave no matching word times for paragraph {untimed}: "
              "run transcribe.py on it instead")
        return
    rows = rows_of([[w, moved(s, spans), moved(e, spans)] for w, s, e in words])
    write_rows(out, rows)
    print(f"{out / 'vo.mp3'}: {len(voice_out) / SR:.1f}s, {len(words)} words timed")


def setup():
    print("ElevenLabs setup. The key stays on this computer. It is not shown while you paste it.")
    key = getpass.getpass("API key: ").strip()
    voice = input("Voice ID: ").strip()
    if not key or not re.fullmatch(r"\w+", voice):
        sys.exit("the key or the voice ID is empty or wrong. Nothing was saved.")
    try:
        print("voice found:", json.loads(call(f"/voices/{voice}", key))["name"])
    except (RuntimeError, KeyError, ValueError) as e:
        sys.exit(f"could not check it. Nothing was saved. {e}")
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.touch(mode=0o600)
    CONFIG.write_text(json.dumps({"key": key, "voice": voice}), encoding="utf-8")
    print("saved. You are ready.")


def main():
    if "--setup" in sys.argv:
        return setup()
    if "--sync" in sys.argv:
        return sync(*sys.argv[sys.argv.index("--sync") + 1:][:2])
    p = argparse.ArgumentParser()
    p.add_argument("script"); p.add_argument("out")
    p.add_argument("--spend", type=int, help="most credits the user approved")
    p.add_argument("--redo", type=int, nargs="+", default=[], help="paragraph numbers to say again")
    p.add_argument("--voice", help="another voice ID")
    p.add_argument("--model", default="eleven_v4")
    a = p.parse_args()
    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    voice = a.voice or cfg.get("voice", "")
    if voice and not re.fullmatch(r"\w+", voice):
        sys.exit("wrong voice ID")
    if a.spend is not None and not voice:
        sys.exit("no voice yet: run  python elevenlabs.py --setup")
    make(a.script, a.out, voice, a.model, cfg.get("key"), a.spend, a.redo)


def selftest():
    """A pretend ElevenLabs on this computer: every letter = a 0.05 s beep, 1 s of quiet after a full stop."""
    global API
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    calls, credits, broken = [], [1000], [False]

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *_): pass

        def send(self, code, obj):
            self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(obj).encode())

        def do_GET(self):
            self.send(200, {"character_limit": credits[0], "character_count": 0})

        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.headers["xi-api-key"] == "k"
            if broken[0]:
                return self.send(401, {"detail": "quota_exceeded"})
            calls.append(b)
            s, e, x, t = [], [], [], 0.0
            for c in b["text"]:
                s.append(t); t += .05; e.append(t)
                x.append(np.sin(np.arange(int(.05 * SR)) * .06) * (0 if c in " ." else .3))
                if c == ".":
                    t += 1; x.append(np.zeros(SR))
            f = Path(d) / "fake.mp3"
            encode(np.concatenate(x), f)
            self.send(200, {"audio_base64": base64.b64encode(f.read_bytes()).decode(),
                            "alignment": {"characters": list(b["text"]), "character_start_times_seconds": s,
                                          "character_end_times_seconds": e}})

    def stops(*a, **k):
        try:
            make(*a, **k)
        except SystemExit as e:
            return str(e)
        raise AssertionError("did not stop")

    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    API = f"http://127.0.0.1:{srv.server_port}"
    with tempfile.TemporaryDirectory() as d:
        sc, out = Path(d) / "s.md", Path(d) / "o"
        sc.write_text("# T\n## Script\nAko si {CiriaQ|Siria Kyu}. Kaya mo\nito.\n\nHuli na po.\n## Notes\nno", encoding="utf-8")
        make(sc, out, "v", "m", "k")
        assert not calls and not out.exists()  # no --spend = nothing is made
        need = len("Ako si Siria Kyu. Kaya mo ito.") + len("Huli na po.")
        assert "approved" in stops(sc, out, "v", "m", "k", need - 1)
        credits[0] = need - 1
        assert "are left" in stops(sc, out, "v", "m", "k", need)
        credits[0] = 1000
        assert not calls
        make(sc, out, "v", "m", "k", need)
        assert len(calls) == 2 and calls[0]["next_text"] == "Huli na po." and "previous_text" not in calls[0]
        rows = json.loads((out / "vo-words.json").read_text(encoding="utf-8"))
        assert [r["text"] for r in rows] == ["Ako si CiriaQ.", "Kaya mo ito.", "Huli na po."], rows
        # the times must match the real sound after the pauses were cut
        x = np.abs(decode(out / "vo.mp3"))
        for w in (w for r in rows for w in r["words"]):
            a, b = int((w["s"] + .015) * SR), int((w["s"] + .045) * SR)
            assert x[a:b].max() > .1, w
        for r, n in zip(rows, rows[1:]):
            gap = n["s"] - (r["e"] - .05)  # the full stop itself is 0.05 s of quiet
            assert .08 < gap < .2, gap  # 1 s pause -> about 0.12 s
        make(sc, out, "v", "m", "k")
        assert len(calls) == 2  # same script = nothing paid again
        sc.write_text(sc.read_text(encoding="utf-8").replace("Huli", "Dulo"), encoding="utf-8")
        make(sc, out, "v", "m", "k", 11)
        assert len(calls) == 3 and calls[2]["text"] == "Dulo na po."  # only the changed paragraph
        make(sc, out, "v", "m", "k", 30, [1])
        assert len(calls) == 4 and len(list(out.glob("parts/*.prev"))) == 1
        f = part_file(out, "Dulo na po.", "v", "m")
        good = f.read_bytes()
        f.write_text(json.dumps(json.loads(good) | {"alignment": None}), encoding="utf-8")
        make(sc, out, "v", "m", "k")
        assert (out / "vo.mp3").exists() and not (out / "vo-words.json").exists()
        f.write_bytes(good)
        broken[0] = True
        assert "quota_exceeded" in stops(sc, out, "v", "m", "k", 11, [2])
        assert len(list(out.glob("parts/*.json"))) == 3  # a failed redo keeps the old take
    srv.shutdown()
    with tempfile.TemporaryDirectory() as d:  # --sync: script spelling stays, times come from the sound
        W = lambda *ws: [{"s": 0, "e": 9, "text": "x", "words": [{"w": w, "s": a, "e": b, "p": 1.0} for w, a, b in ws]}]
        write_rows(Path(d), W((" Ma-hack?", 1.3, 1.4), (" Oo", 1.4, 1.6), (" CiriaQ", 1.7, 2.0), (" login.", 2.4, 2.5), (" Tapos", 2.5, 2.9)))
        h = Path(d) / "h.json"
        h.write_text(json.dumps(W((" ma", 1.0, 1.2), (" hack", 1.2, 1.4), (" oo", 1.4, 1.6), (" syria", 1.7, 1.9), (" q", 1.9, 2.0),
                                  (" login", 2.05, 2.5), (" tapos", 2.6, 2.9))), encoding="utf-8")
        sync(d, h)
        got = json.loads((Path(d) / "vo-words.json").read_text(encoding="utf-8"))[0]
        assert [(w["w"], w["s"], w["e"]) for w in got["words"]] == [
            (" Ma-hack?", 1.0, 1.4), (" Oo", 1.4, 1.6), (" CiriaQ", 1.78, 2.0), (" login.", 2.05, 2.5), (" Tapos", 2.6, 2.9)], got
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
