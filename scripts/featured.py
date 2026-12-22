"""Featured image / thumbnail for a finished video: hook question + huge 2-line keyword + "before -> after" strip
+ the hero (mascot cutout or a video frame) + logo. Renders templates/featured-image/featured.html in headless
Chrome (free, local, no API key) and writes <out>.jpg (1280x720, <2MB) and <out minus .jpg>_2560.jpg.
--portrait: a 1080x1920 cover for TikTok/Reels/Shorts instead (templates/featured-image/featured-916.html).

usage:
  python scripts/featured.py --out "thumbnail/<Video Title>/<name>_thumb.jpg" --hero <png|jpg> [--frame]
      --hook "Developer ka pa ba sa <b>AI era?</b>" --top DEV --bottom EVOLUTIONIST
      [--from "Manual coder" --to "AI-powered dev"] [--logo <png>] [--accent "#3EE06A"] [--word-px 104]
      [--portrait]   (portrait default --word-px 132 fits a 12-letter line)
      [--variants covers.json]   3 covers to choose from: a list of overrides, e.g. [{"hook": "..", "top": "..", "bottom": "..",
                 "hero": "..", "accent": "#FFD60A", "bg": "#1A0B0B", "glow": "#6A1212"}, ..] -> <out>_A/_B/_C.jpg + <out>_options.jpg
  --frame   hero is a video frame (fills the left, fades out) instead of a transparent cutout.
  <b>..</b> in --hook colours that part cyan. Keep --bottom <= 12 letters at 104px (lower --word-px if longer).
"""
import argparse, html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

SKILL = Path(__file__).resolve().parent.parent
TPL = SKILL / "templates" / "featured-image" / "featured.html"
FONT = SKILL / "explainer" / "talking-explainer" / "assets" / "fonts" / "geist-var.woff2"
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
          str(Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe"),
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
          "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]  # Linux: names on PATH
CODE = '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>'          # lucide code
TREND = '<path d="M16 7h6v6"/><path d="m22 7-8.5 8.5-5-5L2 17"/>'      # lucide trending-up
ARROW = '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>'                # lucide arrow-right

def svg(paths, cls="", w="2.5"):
    return (f'<svg {cls} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')

def rgba(hex_, a):
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"

def safe_hook(s):
    """Escape everything, then allow back only <b>/</b> (the coloured part) and <br>."""
    return html.escape(s).replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>").replace("&lt;br&gt;", "<br>")

def fill(a):
    strip = ""
    if a.frm and a.to:
        arrow = svg(ARROW, 'class="arrow"', "3")
        strip = (f'<div class="strip"><div class="chip old">{svg(CODE)}{html.escape(a.frm)}</div>'
                 f'{arrow}<div class="chip new">{svg(TREND)}{html.escape(a.to)}</div></div>')
    logo = f'<img class="logo" src="{Path(a.logo).resolve().as_uri()}" alt="">' if a.logo else ""
    v = {"FONT": FONT.as_uri(), "BG": a.bg, "BG_GLOW": a.glow, "ACCENT": a.accent,
         "ACCENT_A55": rgba(a.accent, .55), "ACCENT_A12": rgba(a.accent, .12), "WORD_PX": str(a.word_px),
         "HERO": Path(a.hero).resolve().as_uri(), "HERO_CLASS": "frame" if a.frame else "", "LOGO_TAG": logo,
         "HOOK": safe_hook(a.hook), "TOP": html.escape(a.top), "BOTTOM": html.escape(a.bottom), "STRIP": strip}
    out = (TPL.with_name("featured-916.html") if a.portrait else TPL).read_text(encoding="utf-8")
    for k, val in v.items():
        out = out.replace("{{" + k + "}}", val)
    left = re.findall(r"\{\{\w+\}\}", out)
    assert not left, f"unfilled placeholders: {left}"
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True); ap.add_argument("--hero", required=True)
    ap.add_argument("--frame", action="store_true"); ap.add_argument("--hook", required=True)
    ap.add_argument("--top", required=True); ap.add_argument("--bottom", required=True)
    ap.add_argument("--from", dest="frm"); ap.add_argument("--to"); ap.add_argument("--logo")
    ap.add_argument("--accent", default="#3EE06A"); ap.add_argument("--word-px", type=int)
    ap.add_argument("--portrait", action="store_true")
    ap.add_argument("--bg", default="#0B1530"); ap.add_argument("--glow", default="#12406a"); ap.add_argument("--variants")
    a = ap.parse_args()
    if not a.variants:
        return make(a)
    outs = []
    for letter, over in zip("ABCDEF", json.loads(Path(a.variants).read_text(encoding="utf-8"))):
        v = {"frm" if k == "from" else k: x for k, x in over.items()}
        unknown = set(v) - set(vars(a))
        if unknown:
            sys.exit(f"variant {letter}: unknown {', '.join(sorted(unknown))}")
        out = Path(a.out).with_name(f"{Path(a.out).stem}_{letter}.jpg")
        make(argparse.Namespace(**{**vars(a), **v, "out": str(out)})); outs.append(out)
    ims = [Image.open(o).resize((360, 640) if a.portrait else (640, 360)) for o in outs]
    sheet = Image.new("RGB", (sum(i.width for i in ims) + 12 * (len(ims) - 1), ims[0].height), "white")
    for n, i in enumerate(ims):
        sheet.paste(i, (n * (i.width + 12), 0))
    pick = Path(a.out).with_name(Path(a.out).stem + "_options.jpg")
    sheet.save(pick, quality=90)
    print(f"{pick}: left to right {', '.join('ABCDEF'[:len(ims)])}")

def make(a):
    a.word_px = a.word_px or (132 if a.portrait else 104)
    W, H = (1080, 1920) if a.portrait else (1280, 720)
    chrome = next(filter(None, map(shutil.which, CHROME)), None)
    if not chrome:
        sys.exit("no Chrome/Edge found: install Google Chrome from https://google.com/chrome")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        page, shot = Path(td, "featured.html"), Path(td, "shot.png")
        page.write_text(fill(a), encoding="utf-8")
        # window taller than 720: headless Chrome's viewport is shorter than --window-size
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={W},{H + 200}", "--force-device-scale-factor=2", "--virtual-time-budget=3000",
                        f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=120)
        if not shot.exists():
            sys.exit("Chrome did not write a screenshot")
        im = Image.open(shot).convert("RGB").crop((0, 0, 2 * W, 2 * H))
        extra = out.parent / "extra"; extra.mkdir(exist_ok=True)  # the user's folder shows only the finished cover
        shutil.copy(page, extra / (out.stem + ".html"))  # keep the filled page so it can be tweaked and re-shot
    im.resize((W, H), Image.LANCZOS).save(out, quality=92)
    big = extra / (out.stem + f"_{2 * W}.jpg")
    im.save(big, quality=92)
    print(f"{out} ({W}x{H}, {out.stat().st_size // 1024} KB) + extra/{big.name}")

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        assert safe_hook('a <b>x</b><br> <script>') == 'a <b>x</b><br> &lt;script&gt;'
        assert rgba("#3EE06A", .5) == "rgba(62,224,106,0.5)"
        print("selftest ok"); sys.exit()
    main()
