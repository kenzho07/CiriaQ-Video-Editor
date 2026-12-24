"""PHOTO STORY: a script + one or more pictures per paragraph -> a complete 9:16 film, with or without the presenter.

usage (film root): <py> <skill>/scripts/photo-story.py --voice <folder> [--plan]
                   <py> <skill>/scripts/photo-story.py --selftest
--voice = the folder with vo.mp3 + vo-words.json (elevenlabs.py after --sync, or a cleaned recording after transcribe.py).
--plan  = only check the pictures and print which one shows when; nothing is built.
Reads src/story.json, prepares the pictures (turned upright, max 2160 px) in assets/photos, writes film.json, src/scenes.json,
src/hype.json and the presenter track, then runs every builder up to index.html. Next: precheck.py, render-final.mjs.

src/story.json - one part per spoken paragraph, in order. A time is a WORD of that paragraph ("AI"; "AI#2" = the 2nd one; its
first letters are enough) or global seconds:
{"photos": "E:/.../raw/<Video Title>", "script": "E:/.../script.txt", "mascot": true,
 "parts": [
  {"photo": "1.jpg", "headline": [["Can't edit?", "Alam", "bad"]], "beats": [["enter"], ["think", "marunong", 0.4]]},
  {"photo": ["2a.jpg", {"src": "2b.png", "on": "animation", "move": "left", "focus": [50, 20], "fit": "whole"}]},
  {"scene": {"template": "tiles", "hub": {"icon": "bot", "at": "kailangan"}, "items": [{"icon": "file-text", "label": "Docs", "at": "docs"}]}},
  {"end": ["The Next Generation/Developers", "Follow for more tutorials"], "beats": [["wink"]]}]}
scene     a part without a picture: any template of scene.py, its "at" / "done" / "zoom" may be words (needs the mascot)
script    paragraphs with an empty line between; its words must be the words of vo-words.json
headline  as in scene.py, optional: without it the picture gets that room too
beats     [mood, word, hold] for the presenter (hype.py --list); ignored without a mascot. "closeup" only in a part without a picture
music     a mood of scripts/music.py (upbeat, corporate, chill, cinematic, energetic); not given = upbeat, corporate in PRO MODE
look      "affiliate" = AFFILIATE PRO (affiliate.py: dark product look, photos with pins), else as "pro".
          "pro" = PRO MODE (pro.py: calm business look, more scene templates). Add "topic" (header text); beats are then poses:
          [pose, word], e.g. ["present", "dashboard"] - idle, present, point, think, thumbs-up, wave. Not given = HYPE MODE
fit       "crop" fills the frame, "whole" shows everything on a blurred copy; not given = whole when a crop would lose over 40%
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE, KIT = HERE.parents[1] / "spatial-film/scripts", HERE.parents[1] / "explainer-kit/scripts"
POSE = {"enter": "celebrate", "think": "think", "wink": "thumbs-up", "flex": "point", "point": "present", "idea": "celebrate",
        "win": "celebrate", "shock": "celebrate", "money": "celebrate"}  # the other moods: idle
MOVES = ("in", "left", "out", "right")
CALM = ("idle", "present", "point", "think", "thumbs-up", "wave")
QUIET = {"whoosh": ("whoosh", .05), "pop": ("click", .1), "ping": ("ping", .08)}  # PRO MODE sounds
norm = lambda w: re.sub(r"\W", "", w.lower())


def paragraphs(script, words):
    """The timed words of every paragraph of the script."""
    out, i = [], 0
    text = re.sub(r"\{([^{}|]+)\|[^{}|]+\}", r"\1", script)
    for p in (p.split() for p in re.split(r"\n\s*\n", text) if p.strip()):
        # a mark with spaces ({R2 D2|...}) is one timed word but several here, so compare letters, not word counts
        want, got, first = "".join(map(norm, p)), "", i
        while i < len(words) and len(got) < len(want):
            got += norm(words[i]["w"]); i += 1
        if got != want:
            sys.exit(f"script and voice differ in the paragraph \"{' '.join(p)[:60]}...\"\n  script: {want[:200]}\n  voice:  {got[:200]}")
        out.append(words[first:i])
    if i < len(words):
        sys.exit(f"the voice says more than the script: \"{words[i]['w'].strip()}\" at {words[i]['s']}")
    return out


def space(beats):
    """A move that starts just before the last one ends waits for it (0.3 s at most; hype.py stops on a bigger clash)."""
    sys.path.insert(0, str(ENGINE))
    from hype import MOODS, MOVES as ACTS
    end = 0
    for b in beats:
        if b["mood"] not in MOODS:
            sys.exit(f"unknown mood \"{b['mood']}\" - pick from {', '.join(MOODS)}")
        if 0 < end - b["at"] <= .3:
            b["at"] = round(end + .01, 2)
        end = b["at"] + sum(b.get("hold", MOODS[b["mood"]][5]) if k[0] == "H" else k[0] for k in ACTS[MOODS[b["mood"]][1]])
    return beats


def calm(beats, last, total):
    """PRO MODE poses: the asked ones, a change after 4 s without any, a wave on the end card."""
    poses = [[0, "idle"]]
    for i, b in enumerate(beats):
        if b["mood"] not in CALM:
            sys.exit(f"PRO MODE has no pose \"{b['mood']}\" - pick from {', '.join(CALM)}")
        if b["at"] < poses[-1][0]:
            sys.exit(f"the pose \"{b['mood']}\" at {b['at']} comes before the one at {poses[-1][0]}")
        poses.append([b["at"], b["mood"]])
        t, end = b["at"] + 4, beats[i + 1]["at"] if i + 1 < len(beats) else total
        while t < end - 1.5:
            poses.append([round(t, 2), "idle" if poses[-1][1] != "idle" else "present"])
            t += 4
    poses = [p for p in poses if p[0] < last + .6] + [[round(last + .7, 2), "wave"]]
    return [p for i, p in enumerate(poses) if not i or p[1] != poses[i - 1][1]]


def when(cue, para):
    if isinstance(cue, (int, float)):
        return cue
    word, _, nth = cue.partition("#")
    hits = [w["s"] for w in para if norm(w["w"]).startswith(norm(word))]
    if not norm(word) or len(hits) < int(nth or 1):
        sys.exit(f"\"{cue}\" is not in: {''.join(w['w'] for w in para).strip()}")
    return hits[int(nth or 1) - 1]


def prepare(src, n, box, fit, folder):
    """Upright jpg for the film + a blurred copy when the whole picture must show; returns (src, bg or None, notes)."""
    from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError
    try:
        im = ImageOps.exif_transpose(Image.open(src))
    except FileNotFoundError:
        sys.exit(f"{src} is missing")
    except UnidentifiedImageError:
        sys.exit(f"{src} cannot be read as a picture (iPhone HEIC? save it as JPG or PNG)")
    im = im.convert("RGBA")
    flat = Image.new("RGB", im.size, "white")
    flat.paste(im, mask=im.getchannel("A"))
    a, b = flat.width / flat.height, box[0] / box[1]
    kept = min(a / b, b / a)
    whole = fit == "whole" or (fit != "crop" and kept < .6)
    up = (min if whole else max)(box[0] / flat.width, box[1] / flat.height)
    note = [f"{'whole picture on a blurred copy' if whole else f'cropped, {kept:.0%} stays'}"]
    if whole and a < .8 and b > 1.5:
        note.append("tall picture in a wide frame: leave out the headline and it gets bigger")
    if up > 1.5:
        note.append(f"SMALL ({flat.width}x{flat.height}): it is enlarged {up:.1f}x and will look soft")
    flat.thumbnail((2160, 2160 if whole else 3840))
    out, bg = folder / f"p{n}.jpg", folder / f"p{n}-bg.jpg"
    flat.save(out, quality=92)
    if whole:
        s = ImageOps.fit(flat, (box[0] // 4, box[1] // 4)).filter(ImageFilter.GaussianBlur(14))
        s.point(lambda v: int(v * .82)).resize((box[0], box[1])).save(bg, quality=85)
    return out.as_posix(), bg.as_posix() if whole else None, note


def plan(story, paras, root=Path(".")):
    """story.json + timed words -> (film scenes, scenes.json, hype beats, poses, cues, total, report lines)."""
    parts, mascot, pro = story["parts"], story.get("mascot", True), story.get("look") in ("pro", "affiliate")
    if pro and not mascot:
        sys.exit("PRO MODE needs the mascot")
    if len(parts) != len(paras):
        sys.exit(f"story.json has {len(parts)} parts, the script has {len(paras)} paragraphs - one part per paragraph")
    starts = [0.0] + [round(p[0]["s"] - .14, 2) for p in paras[1:]]
    total = round(paras[-1][-1]["e"] + 3, 2)
    scenes, specs, beats, cues, report, n = [], {}, [], [], [], 0
    folder = root / "assets/photos"
    folder.mkdir(parents=True, exist_ok=True)
    for i, (part, para) in enumerate(zip(parts, paras)):
        s, d = starts[i], round((starts + [total])[i + 1] - starts[i], 2)
        sid = f"s{i + 1:02d}-{'end' if part.get('end') else 'scene' if part.get('scene') else 'photo'}"
        scenes.append([sid, d])
        head = [w if w == "/" else [w[0], round(max(s + .12, when(w[1], para) - .05), 2), *w[2:]] for w in part.get("headline", [])]
        if i:
            cues.append([sid, .08, "whoosh", .1])
        if part.get("end"):
            tag, button = part["end"]
            specs[sid] = {"template": "endcard", "at": round(s + .25, 2), "tagline": [tag, round(s + 1.25, 2)], "button": [button, round(s + 2.6, 2)]}
            cues += [[sid, .25, "impact", .06], [sid, 1.25, "pop", .09], [sid, 2.6, "ping", .16]]
            report.append(f"{s:6.2f}s  end card")
        elif part.get("scene"):
            if not mascot:
                sys.exit(f"part {i + 1}: \"scene\" needs the mascot, a film without one is pictures only")
            at = lambda c: round(max(s + .12, when(c, para) - .05), 2)
            spec = json.loads(json.dumps(part["scene"]))
            things = spec.get("items", []) + ([spec["hub"]] if "hub" in spec else [])
            for it in things:
                it.update({k: at(it[k]) for k in ("at", "done") if k in it})
                cues.append([sid, round(it["at"] - s, 2), "pop", .12])
                if "done" in it:
                    cues.append([sid, round(it["done"] - s, 2), "ping", .12])
            for ph in spec.get("photos", []):  # AFFILIATE PRO: product photos with pins
                n += 1
                src, _, note = prepare(Path(story["photos"], ph["src"]), n, (460, 520) if spec["template"] == "swap" else (960, 520), "crop", folder)
                ph.update(src=src, at=at(ph.pop("on")))
                report.append(f"{ph['at']:6.2f}s  {Path(src).name}  {'; '.join(note)}")
                cues.append([sid, round(ph["at"] - s, 2), "whoosh", .13])
                for pin in ph.get("pins", []):
                    pin["at"] = at(pin["at"])
                    cues.append([sid, round(pin["at"] - s, 2), "pop", .14])
            for k in ("result", "ask", "button", "meter"):
                if isinstance(spec.get(k), dict):
                    spec[k]["at"] = at(spec[k]["at"])
                    cues.append([sid, round(spec[k]["at"] - s, 2), "ping", .14])
            if "zoom" in spec:
                spec["zoom"] = at(spec["zoom"])
            specs[sid] = {**spec, **({"headline": head} if head else {})}
            report.append(f"{s:6.2f}s  {spec['template']} scene  \"{' '.join(w['w'].strip() for w in para[:6])}...\"")
        else:
            box = (1080, 1920) if not mascot else (940, 490) if head else (940, 748)
            items = []
            for k, ph in enumerate(part["photo"] if isinstance(part.get("photo"), list) else [part.get("photo")]):
                ph = {"src": ph} if isinstance(ph, str) else ph
                if not ph:
                    sys.exit(f"part {i + 1} has no photo and no end card")
                if k and "on" not in ph:
                    sys.exit(f"part {i + 1}: {ph['src']} needs \"on\": the word it appears on")
                n += 1
                src, bg, note = prepare(Path(story["photos"], ph["src"]), n, box, ph.get("fit"), folder)
                at = round(max(s, when(ph["on"], para) - .1), 2) if k else s
                items.append({"src": Path(src).relative_to(root).as_posix() if root != Path(".") else src, "at": at,
                              "move": ph.get("move", MOVES[(n - 1) % 4]), "focus": ph.get("focus", [50, 50]),
                              **({"bg": bg} if bg else {})})
                if k:
                    cues.append([sid, round(at - s, 2), "whoosh", .13])
                said = [w["w"].strip() for w in para if w["s"] >= at - .01][:6]
                report.append(f"{at:6.2f}s  {ph['src']}  \"{' '.join(said)}...\"  {'; '.join(note)}")
            specs[sid] = {"template": "photo", "items": items, **({"headline": head} if head else {}), **({} if mascot else {"full": True})}
            if not mascot:  # nobody acts, so the coloured words carry the sound
                cues += [[sid, round(w[1] - s, 2), "pop", .16] for w in head if w != "/" and len(w) > 2]
        for b in part.get("beats", []) if mascot else []:
            at = 0.0 if b[0] == "enter" else round(max(s + .1, (when(b[1], para) if len(b) > 1 else s + .3) - .08), 2)
            beats.append({"at": at, "mood": b[0], **({"hold": b[2]} if len(b) > 2 else {})})
    if mascot and not pro and not beats:
        sys.exit("a film with the mascot needs beats (story.json), or set \"mascot\": false")
    if pro:
        return scenes, specs, [], calm(beats, starts[-1], total), [[c[0], c[1], *QUIET[c[2]]] for c in cues if c[2] in QUIET], total, report
    space(beats)
    poses = [[0, "celebrate"]]
    for i, b in enumerate(beats):
        if i:
            poses.append([round(b["at"] - .08, 2), POSE.get(b["mood"], "idle")])
        if (beats[i + 1]["at"] if i + 1 < len(beats) else total) - b["at"] > 2.2:
            poses.append([round(b["at"] + 1.35, 2), "present" if poses[-1][1] != "present" else "idle"])
    if mascot and total - paras[-1][-1]["s"] > 1:
        poses.append([round(max(poses[-1][0] + .1, paras[-1][-1]["s"]), 2), "wave"])
    poses = [p for i, p in enumerate(poses) if not i or p[1] != poses[i - 1][1]]
    return scenes, specs, beats, poses, cues, total, report


def main():
    R = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    W = lambda p, d: Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    if not Path("film.json").exists() or "--voice" not in sys.argv:
        sys.exit("run it in a film folder: photo-story.py --voice <folder with vo.mp3 + vo-words.json>")
    voice, story = Path(sys.argv[sys.argv.index("--voice") + 1]), R("src/story.json")
    words = [w for r in R(voice / "vo-words.json") for w in r["words"]]
    paras = paragraphs(Path(story["script"]).read_text(encoding="utf-8-sig"), words)
    scenes, specs, beats, poses, cues, total, report = plan(story, paras)
    print(f"{total}s, {len(scenes)} scenes, {'with the mascot' if story.get('mascot', True) else 'pictures only'}\n" + "\n".join(report))
    if "--plan" in sys.argv:
        return
    mascot, pro = story.get("mascot", True), story.get("look") in ("pro", "affiliate")
    Path("src/timing").mkdir(parents=True, exist_ok=True)
    (Path("src/timing/vo-words.json")).write_bytes((voice / "vo-words.json").read_bytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice / "vo.mp3"), "-af", "apad=pad_dur=1", "-b:a", "192k", "assets/audio/vo.mp3"], check=True)
    W("src/scenes.json", specs)
    for old in Path("compositions").glob("s[0-9][0-9]-*"):  # this film's own generated scenes and the scaffold's examples
        old.unlink()
    f = R("film.json")
    layers = [{"id": "m-presenter", "track": 2, "z": 5}] if mascot else []
    f.update(width=1080, height=1920, bpm=60, beats_per_bar=1, scenes=scenes, cues=cues,
             overlays=layers + [{"id": "m-brand", "track": 3, "z": 6}, {"id": "m-captions", "track": 4, "z": 7}],
             audio=[{"id": "vo", "src": "assets/audio/vo-master.wav", "dur": round(words[-1]["e"] + .9, 2), "volume": 1, "track": 9}],
             bgm={"src": "assets/audio/bgm-duck.wav", "volume": 1})
    f["sfx"] = {k: v for k, v in f["sfx"].items() if not k.startswith("hype-")}
    W("film.json", f)
    hype = Path("src/hype.json")
    if mascot:
        hype.unlink(missing_ok=True) if pro else W(hype, beats)
        t = R("src/presenter-track.json")
        t.update(scale=.36, home={"x": 270, "feet": 1640}, enter={"from_x": 270, "at": 0.0, "dur": .1}, poses=poses, mirror=[], fx=[])
        t.pop("marks", None)
        if pro:  # waist-up; a small step right on the end card, or his waving hand is cut off
            end = round(total - scenes[-1][1], 2)
            t.update(scale=.72, home={"x": 300, "feet": 2255}, enter={"from_x": 300, "at": 0.0, "dur": .1}, bob={**t["bob"], "y": -5, "squash": .004},
                     marks=[{"at": round(end + .05, 2), "x": 350, "feet": 2255, "dur": .6, "ease": "power2.inOut"}])
        W("src/presenter-track.json", t)
    else:
        hype.unlink(missing_ok=True)
        Path("compositions/m-presenter.html").unlink(missing_ok=True)

    def run(script, *args):
        r = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            sys.exit(f"{Path(script).name} stopped:\n{(r.stdout + r.stderr).strip()[-900:]}")
        print("  " + (r.stdout.strip().splitlines() or [Path(script).name])[0])
    run(HERE.parents[2] / "scripts/music.py", "assets/audio/bed.wav", "--duration", total + 3, "--mood", story.get("music", "corporate" if pro else "upbeat"))
    run(ENGINE / "bgm-cut.py", "assets/audio/bed.wav", "assets/audio/bgm-edit.wav", "--len", total, "--a", 0, total + 3, "--fade-out", 2.6)
    run(KIT / "master-audio.py", "--len", total, *(["--bed-gain", -13] if pro else []))
    if mascot:
        if not pro:
            run(ENGINE / "hype.py")
        run(ENGINE / "build-presenter.py")
    if pro:
        run(HERE / "pro.py")
    else:
        run(HERE / "scene.py")
        run(KIT / "build-brand.py")
        run(HERE / "build-captions.py")
    run(ENGINE / "assemble.py")


def selftest():
    import tempfile
    from PIL import Image
    ws = [{"w": f" {w}", "s": i * .5, "e": i * .5 + .4} for i, w in enumerate("Dati, mano-mano ang AI at AI. Ngayon may CiriaQ na! Follow mo ako.".split())]
    paras = paragraphs("Dati, mano-mano ang AI at AI.\n\nNgayon may {CiriaQ|Siria Kyu} na!\n\nFollow mo ako.", ws)
    assert [len(p) for p in paras] == [6, 4, 3]
    assert when("AI", paras[0]) == 1.5 and when("AI#2", paras[0]) == 2.5 and when("mano", paras[0]) == .5 and when(9, paras[0]) == 9

    def stops(fn, *a):
        try:
            fn(*a)
        except SystemExit as e:
            return str(e)
        raise AssertionError("accepted")
    assert "differ" in stops(paragraphs, "Dati, iba ito.", ws)
    assert "says more" in stops(paragraphs, "Dati, mano-mano ang AI at AI.", ws)
    assert "is not in" in stops(when, "wala", paras[0])
    near = space([{"at": 0.0, "mood": "enter"}, {"at": .7, "mood": "no"}, {"at": .9, "mood": "no"}])
    assert near[1]["at"] == .84 and near[2]["at"] == .9  # a small clash waits, a big one is left for hype.py to report
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        Image.new("RGB", (1600, 1000), "red").save(d / "wide.png")
        Image.new("RGBA", (600, 1200), (0, 0, 0, 0)).save(d / "tall.png")
        story = {"photos": str(d), "parts": [
            {"photo": ["wide.png", {"src": "tall.png", "on": "AI"}], "headline": [["Old", "Dati", "bad"]], "beats": [["enter"], ["no", "mano"]]},
            {"photo": "tall.png", "beats": [["idea", "Ngayon"]]}, {"end": ["T", "B"], "beats": [["wink"]]}]}
        scenes, specs, beats, poses, cues, total, _ = plan(story, paras, d)
        assert abs(sum(s[1] for s in scenes) - total) < .02 and total == 9.4
        a = specs["s01-photo"]["items"]
        assert "bg" not in a[0] and "bg" in a[1] and a[1]["at"] == 1.4, a  # a tall picture is not cut to a wide frame
        assert Image.open(d / "assets/photos/p2.jpg").getpixel((5, 5))[0] > 250  # see-through became white, not black
        assert [b["at"] for b in beats] == [0.0, .42, 2.96, 5.08] and poses[-1][1] == "wave"
        drawn = {**story["parts"][1], "scene": {"template": "hero", "items": [{"icon": "bot", "at": "CiriaQ", "done": "na"}]}}
        mixed = plan({**story, "parts": [story["parts"][0], drawn, story["parts"][2]]}, paras, d)
        assert mixed[1]["s02-scene"]["items"][0] == {"icon": "bot", "at": 3.95, "done": 4.45} and ["s02-scene", 1.09, "pop", .12] in mixed[4]
        alone = plan({**story, "mascot": False}, paras, d)
        assert alone[1]["s01-photo"]["full"] and not alone[2] and any(c[2] == "pop" for c in alone[4])
        quiet = plan({**story, "look": "pro", "parts": [{**story["parts"][0], "beats": [["point", "mano"]]}, {**story["parts"][1], "beats": []}, {**story["parts"][2], "beats": []}]}, paras, d)
        assert quiet[3] == [[0, "idle"], [.42, "point"], [4.42, "idle"], [5.56, "wave"]] and not quiet[2] and all(c[2] in ("whoosh", "click", "ping") for c in quiet[4]), quiet[3:5]
        assert "no pose" in stops(plan, {**story, "look": "pro"}, paras, d)
        assert "one part per" in stops(plan, {**story, "parts": story["parts"][:2]}, paras, d)
        assert "is missing" in stops(plan, {**story, "parts": [{"photo": "x.jpg"}] * 3}, paras, d)
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
