"""SCENE ART: draw a video's pictures from its script (free, local, no AI service): HTML pages -> PNG with headless Chrome.

usage: python scene_art.py <pages folder> <out folder>     pages 1.html, 2.html, 2b.html ... -> 1.png, 2.png, 2b.png + <pages>/sheet.jpg
A page = only what goes inside <body>, 1880x1496 px (the mascot layout's picture frame x2). Start from templates/scene-art/.
  first line <!-- light --> = light page, otherwise dark.   {{video 72 #6fb4ff}} = Lucide icon, size, colour (lucide.dev/icons)
  classes: bar (title row) card row frame chip tag box wave (see CSS below)
Stops on an unknown icon and never overwrites a picture it did not draw itself.   --selftest
"""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
from featured import CHROME

TE = Path(__file__).parents[1] / "explainer/talking-explainer"
W, H = 1880, 1496
ICON = re.compile(r"\{\{([a-z0-9-]+) (\d+) ([^}\s]+)\}\}")
CSS = """@font-face{font-family:G;src:url("%s");font-weight:100 900}*{box-sizing:border-box;margin:0}
html,body{width:1880px;height:1496px;overflow:hidden}
body{font:600 56px/1.2 G,sans-serif;color:#eef3fb;background:#0c1220;padding:64px;display:flex;flex-direction:column;gap:44px;position:relative}
body.light{background:#eef2f8;color:#152033}
.bar{display:flex;align-items:center;gap:26px;font-size:66px;font-weight:750;letter-spacing:-.02em}
.card{background:#182236;border-radius:34px;padding:40px 44px;display:flex;gap:32px;align-items:center}.light .card{background:#fff;box-shadow:0 10px 34px #1b2b4a1c}
.wave{display:flex;align-items:center;gap:9px;flex:1}.wave i{flex:1;border-radius:9px}.row{display:flex;gap:44px}
small{font-size:46px;font-weight:550;color:#9fb0c9}.light small{color:#55647c}
.frame{position:relative;background:linear-gradient(#26334a,#141c2b);border-radius:34px;display:flex;justify-content:center;padding:26px;overflow:hidden}
.chip{display:grid;place-items:center;border-radius:28px;flex:none}.box{position:absolute;border:9px solid;border-radius:20px}
.tag{position:absolute;font-size:52px;font-weight:700;padding:14px 28px;border-radius:18px;white-space:nowrap;color:#fff}"""


def put_icons(page, icons):
    return ICON.sub(lambda m: icons[m[1]].replace('width="64" height="64"', f'width="{m[2]}" height="{m[2]}" style="color:{m[3]};flex:none"'), page)


def main(src, out):
    pages = {p.stem: p.read_text(encoding="utf-8") for p in sorted(src.glob("*.html"))}
    if not pages:
        sys.exit(f"no .html pages in {src}")
    theirs = [n for n in pages if (out / f"{n}.png").exists() and not (src / f".{n}.drawn").exists()]
    if theirs:
        sys.exit(f"{out} already has {', '.join(theirs)}.png that this tool did not draw: use another folder or name")
    chrome = next(filter(None, map(shutil.which, CHROME)), None) or sys.exit("no Chrome/Edge found: install Google Chrome from https://google.com/chrome")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        names = sorted({m[0] for p in pages.values() for m in ICON.findall(p)}); icons = {}
        if names:
            sheet = Path(td, "icons.html")
            subprocess.run([sys.executable, str(TE / "scripts/lucide-snippets.py"), str(sheet), *names], capture_output=True)
            icons = dict(re.findall(r"<!-- ([\w-]+) -->\s*(<svg.*?</svg>)", sheet.read_text(encoding="utf-8") if sheet.exists() else "", re.S))
            if set(names) - set(icons):
                sys.exit(f"icons not found: {', '.join(sorted(set(names) - set(icons)))} (see https://lucide.dev/icons)")
        css = CSS % (TE / "assets/fonts/geist-var.woff2").as_uri(); drawn = []
        for n, p in pages.items():
            page, shot = Path(td, f"{n}.html"), Path(td, f"{n}.png")
            page.write_text(f'<!doctype html><meta charset="utf-8"><style>{css}</style><body class="{"light" if p.lstrip().startswith("<!-- light -->") else ""}">{put_icons(p, icons)}</body>', encoding="utf-8")
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={Path(td, 'chrome')}",
                            f"--window-size={W},{H + 200}", "--virtual-time-budget=2000", f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=90)
            if not shot.exists():
                sys.exit(f"Chrome did not draw {n}")
            im = Image.open(shot).convert("RGB").crop((0, 0, W, H)); im.save(out / f"{n}.png"); (src / f".{n}.drawn").touch(); drawn.append(im)
    sheet = Image.new("RGB", (1900, 768 * ((len(drawn) + 1) // 2) - 20), "white")
    for i, im in enumerate(drawn):
        sheet.paste(im.resize((940, 748)), (i % 2 * 960, i // 2 * 768))
    sheet.save(src / "sheet.jpg", quality=90)
    print(f"{len(drawn)} pictures in {out}; look at {src / 'sheet.jpg'}")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        got = put_icons("a{{video 72 #fff}}b", {"video": '<svg width="64" height="64">'})
        assert got == 'a<svg width="72" height="72" style="color:#fff;flex:none">b', got
        print("selftest ok"); sys.exit()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
