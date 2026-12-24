"""Check a film BEFORE the ~10 min render: what the presenter, captions or logo would cover, what leaves the safe area,
empty scenes, stale overlays, and audio that would stick or stop early. 9:16 films only.

usage (film root): <py> <skill>/scripts/precheck.py [--at 3.2,18.0] [--selftest]
Run after assemble.py. Exit 1 = do not render yet. Writes precheck.jpg (problem areas in red) under .hyperframes/work/precheck.
It takes stills of the film with and without its overlays; where an overlay hides scene ink, that is a cover-up. It samples
3 moments per scene, so add fast ones with --at. It does not judge taste: still look at precheck.jpg.
"""
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "spatial-film/scripts"))
W, H = 1080, 1920
OUT = Path(".hyperframes/work/precheck")


DARK = False  # AFFILIATE PRO: light text on a dark stage


def ink(im):
    """Text, icons and coloured shapes; not white cards, soft shadows or the grey ground."""
    a = im.astype(np.int16)
    if DARK:
        return (a.mean(2) > 110) | ((a.max(2) - a.min(2)) > 90)
    return (a.mean(2) < 170) | ((a.max(2) - a.min(2)) > 60)


def judge(full, bare):
    """[(problem, pixel mask)] for one moment: full = with overlays, bare = scenes only."""
    k, overlay, out = ink(bare), np.abs(full.astype(np.int16) - bare).max(2) > 40, []
    hit = k & overlay
    if hit.sum() > (800 if DARK else 250):  # dark: the thin edges of pins on a photo differ a little, that is no cover
        ys, xs = np.nonzero(hit)
        x, y = int(np.median(xs)), int(np.median(ys))
        who = "logo" if y < 250 else "presenter" if x < 420 or y < 1300 else "captions"
        out.append((f"the {who} covers scene content near x {x}, y {y} ({hit.sum()} px)", hit))
    edge = k.copy()
    edge[150:1540, 40:1040] = False
    if edge.sum() > 250:
        ys, xs = np.nonzero(edge)
        out.append((f"content outside the safe area near x {int(np.median(xs))}, y {int(np.median(ys))}", edge))
    if k.sum() < 3000:
        out.append(("the scene is almost empty", np.zeros_like(k)))
    return out


def snap(folder, times, version, out):
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run(f'npx --yes hyperframes@{version} snapshot "{folder}" --at {",".join(map(str, times))} --no-end --describe false -o "{out}"',
                       shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    pics = sorted(out.glob("frame-*.png"), key=lambda p: int(p.name.split("-")[1]))  # frame-100 comes after frame-99
    if len(pics) != len(times):
        sys.exit(f"snapshot gave {len(pics)} of {len(times)} frames:\n{(r.stdout + r.stderr)[-800:]}")
    return [np.asarray(Image.open(p).convert("RGB").resize((W, H))) for p in pics]


def main():
    global DARK
    from film import load
    f = load()
    sj = Path("src/story.json")
    DARK = sj.exists() and json.loads(sj.read_text(encoding="utf-8")).get("look") == "affiliate"
    if f["width"] != W or f["height"] != H:
        sys.exit("precheck knows the 1080x1920 layout only")
    bad, total = [], f["total"]
    idx = Path("index.html").read_text(encoding="utf-8")
    m = re.search(r'data-composition-id="main"[^>]*data-duration="([\d.]+)"', idx)
    if not m or abs(float(m[1]) - total) > .01:
        bad.append("index.html is stale - run assemble.py")
    for o in f.get("overlays", []):
        p = Path("compositions", o["id"] + ".html")
        if not p.exists():
            bad.append(f"{p} is missing"); continue
        d = re.search(r'data-duration="([\d.]+)"', p.read_text(encoding="utf-8"))
        if "dur" not in o and d and abs(float(d[1]) - total) > .01:
            bad.append(f"{p} was built for {d[1]}s, the film is {total}s - rebuild it")
    cap = Path("compositions/m-captions.html")
    if not cap.exists():
        bad.append("no captions - run build-captions.py")
    elif any(p.exists() and p.stat().st_mtime > cap.stat().st_mtime for p in (Path("src/timing/fixes.json"), Path("src/timing/vo-words.json"))):
        bad.append("words changed after the captions were built - run build-captions.py")
    for src in {a["src"] for a in f.get("audio", [])} | ({f["bgm"]["src"]} if f.get("bgm") else set()):
        if not Path(src).exists():
            bad.append(f"{src} is missing")
    vo = Path("assets/audio/vo.mp3")
    if vo.exists():
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(vo), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        x = np.abs(np.frombuffer(raw, np.int16).astype(np.float32)) / 32768
        tail = (len(x) - 1 - np.nonzero(x > .01)[0][-1]) / 8000
        if tail < .7:
            bad.append(f"vo.mp3 ends {tail:.1f}s after the last word: the mouth will freeze open. Pad it with 1s of silence, rebuild the presenter")
        if len(x) / 8000 > total + .05:
            bad.append(f"the voice ({len(x) / 8000:.1f}s) is longer than the film ({total}s)")

    times = set()
    for s in f["scene_list"]:
        times |= {round(s["start"] + s["dur"] * .4, 2), round(s["start"] + s["dur"] * .7, 2), round(s["start"] + s["dur"] - .55, 2)}
    auto = set(times)  # a hand-picked --at may sit in a scene change, where empty is normal
    if "--at" in sys.argv:
        times |= {float(t) for t in sys.argv[sys.argv.index("--at") + 1].split(",")}
    times = sorted(t for t in times if 0 <= t < total)
    bare = OUT / "bare"
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree("assets", bare / "assets", ignore=shutil.ignore_patterns("audio"))
    shutil.copytree("compositions", bare / "compositions", ignore=shutil.ignore_patterns("m-*"))
    for p in (bare / "assets/photos").glob("*"):  # a photo is no text: only what lies on top of it must stay free
        Image.new("RGB", Image.open(p).size, (20, 27, 39) if DARK else (238, 238, 240)).save(p)
    photos = {p.stem for p in (bare / "compositions").glob("*.html") if "assets/photos/" in p.read_text(encoding="utf-8")}
    page = re.sub(r'\n[^\n]*<div id="m-[^\n]*</div>', "", idx)
    (bare / "index.html").write_text(re.sub(r"\n[^\n]*<audio [^\n]*</audio>", "", page), encoding="utf-8")
    if Path("hyperframes.json").exists():
        shutil.copy("hyperframes.json", bare)
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(lambda j: snap(j[0], times, f["hyperframes"], OUT / j[1]), ((Path("."), "full"), (bare, "scenes")))

    hp = Path("src/hype.json")
    party = [b["at"] for b in json.loads(hp.read_text(encoding="utf-8")) if b["mood"] == "win"] if hp.exists() else []
    cells = []
    for t, x, y in zip(times, a, b):
        im = x.copy()
        for why, mask in judge(x, y):
            sid = [s["id"] for s in f["scene_list"] if s["start"] <= t][-1]
            if "empty" in why and (t not in auto or sid in photos):
                continue
            if "presenter" in why and np.median(np.nonzero(mask)[0]) < 1000 and any(0 <= t - p < 2 for p in party):
                continue  # HYPE MODE confetti flies over the scene for a moment, on purpose
            bad.append(f"{t:6.2f}s  {why}")
            im[mask] = (255, 0, 0)
        cells.append(Image.fromarray(im).resize((270, 480)))
    cols = 9
    sheet = Image.new("RGB", (270 * cols, 480 * -(-len(cells) // cols)))
    for i, c in enumerate(cells):
        sheet.paste(c, (i % cols * 270, i // cols * 480))
    sheet.save(OUT / "precheck.jpg", quality=85)
    shutil.rmtree(bare)
    print(f"{len(times)} moments checked -> {OUT / 'precheck.jpg'} (9 per row: {', '.join(f'{t:g}' for t in times)})")
    print("\n".join("  X " + p for p in bad) if bad else "  OK, ready to render")
    sys.exit(bool(bad))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        g = np.full((H, W, 3), 240, np.uint8)
        s = g.copy(); s[600:700, 200:800] = (200, 40, 40)
        ok = s.copy(); ok[1100:1600, 100:400] = 30
        assert judge(ok, s) == []
        ko = s.copy(); ko[650:1600, 200:400] = 30
        assert "presenter covers" in judge(ko, s)[0][0]
        low = s.copy(); low[1700:1750, 200:500] = 0
        assert "safe area" in judge(low, low)[0][0] and "empty" in judge(g, g)[0][0]
        print("selftest ok")
    else:
        main()
