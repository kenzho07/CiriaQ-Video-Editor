"""AFFILIATE PRO: product videos (IT, gadgets, computer parts) on a dark "tech lab" stage - PRO MODE's presenter and header with
red active-word captions, plus scenes that show the real product photo. Nothing here changes how the product looks.

photo-story.py runs it (through pro.py) for a src/story.json with "look": "affiliate" and "topic": "Affiliate video" (the disclosure
that stays on screen). Beats are PRO MODE poses. All templates of scene.py / pro.py work; the extra ones ("at" / "done" = words):
  swap     hook: 2-3 "items", struck out at "done" (optional), "result": {"label", "at"}, one photo at the right
  xray     1-3 photos one after the other; a scan line crosses each, then its pins point at real parts
  specs    2-3 "items": "number" big, "label" = what it means; "tag" = who says so (default "Ayon sa seller")
  verdict  1-3 "items" (icon, label, note, tone); optional "meter": {"label", "unit", "limit", "limit_label", "value", "at"} - the bar passes the limit line
  cta      "ask": {"icon", "label", "at"}, "button": {"label", "at"}
photos: "photos": [{"src": "a.jpg", "on": "word", "label": "1. Charger na siya", "pins": [{"label": "Saksakan", "at": "word", "x": 58, "y": 78, "lx": 40, "ly": 90}]}]
        x, y = the part, lx, ly = the middle of its label, all in % of the picture. xray pictures are cut to 960x520, swap to 460x520.
usage: <py> affiliate.py --selftest
       <py> affiliate.py --hero <pose.png> <product.jpg> <out.png>      (the mascot + the product card, the "hero" of a cover)
"""
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pro as P  # noqa: E402
import scene as S  # noqa: E402

INK, RED, TEAL, GREY, LINE, CARD = "#F3F7FB", "#FF4D55", "#2FE0CF", "#A9B8C8", "#2C3A4D", "#141B27"
BOX = {"swap": (460, 520), "xray": (960, 520)}
CSS = f"""
#root {{ color: {INK}; }}
.P-s {{ color: {GREY}; }}
.kit-ground {{ background: linear-gradient(#ffffff08 2px, transparent 2px) 0 0/90px 90px, linear-gradient(90deg, #ffffff08 2px, transparent 2px) 0 0/90px 90px,
  radial-gradient(circle at 82% 8%, #0E3A40 0, transparent 42%), radial-gradient(circle at 4% 62%, #3A1018 0, transparent 40%), #0B0F17 !important; }}
.P-card {{ background: {CARD}; box-shadow: 0 0 0 3px {LINE}; border-radius: 26px; }}
.P-bar {{ background: #0B0F17; color: {GREY}; }}
.P-lens {{ background: {TEAL}; color: #0B0F17; }}
.P-line {{ background: {RED}; }}
.P-shot {{ position: absolute; inset: 0; overflow: hidden; border-radius: 30px; box-shadow: 0 0 0 4px {TEAL}, 0 0 80px #2FE0CF44; }}
.P-scan {{ position: absolute; top: 0; bottom: 0; left: 0; width: 150px; background: linear-gradient(90deg, transparent, #2FE0CF66 92%, {TEAL}); }}
.P-pin {{ position: absolute; padding: 12px 22px; border-radius: 14px; background: #0B0F17; box-shadow: 0 0 0 3px {TEAL}; font-weight: 700; font-size: 38px; line-height: 1; letter-spacing: -.02em; white-space: nowrap; }}
.P-num {{ font-weight: 800; letter-spacing: -.045em; line-height: 1; color: {TEAL}; white-space: nowrap; }}
"""


class Affiliate(P.Pro):
    def shots(self, x, w, h):
        """The photos, one over the other, slow zoom + scan line; then the pins of each."""
        ps = self.spec["photos"]
        at = [self.t(p["at"]) for p in ps]
        body = ""
        for i, p in enumerate(ps):
            if not Path(p["src"]).is_file():
                raise SystemExit(f"{self.sid}: {p['src']} is missing")
            end = at[i + 1] if i + 1 < len(ps) else self.dur
            over = ""
            for k, n in enumerate(p.get("pins", [])):
                a, (px, py, lx, ly) = self.t(n["at"]), (n[q] * s / 100 for q, s in (("x", w), ("y", h), ("lx", w), ("ly", h)))
                half = len(n["label"]) * 10.5 + 26
                if not (half <= lx <= w - half and 40 <= ly <= h - 40):
                    raise SystemExit(f"{self.sid}: the label '{n['label']}' leaves the picture")
                over += (f'<svg class="P-svg" style="left:0;top:0" width="{w}" height="{h}">{self.line(f"n{i}{k}", [(round(px), round(py)), (round(lx), round(ly))], TEAL, 5, a, .3)}</svg>'
                         f'<div class="P-a" id="{self.P}d{i}{k}" style="left:{px - 13:.0f}px;top:{py - 13:.0f}px;width:26px;height:26px;box-sizing:border-box;border-radius:50%;background:{TEAL};border:5px solid #0B0F17"></div>'
                         f'<div class="P-a" style="left:{lx - 300:.0f}px;top:{ly - 31:.0f}px;width:600px;display:flex;justify-content:center"><div class="P-pin" id="{self.P}q{i}{k}" style="position:static">{escape(n["label"])}</div></div>')
                self.js += [f"pop('d{i}{k}', {a});", f"pop('q{i}{k}', {round(a + .2, 3)});"]
            if p.get("label"):
                over += f'<div class="P-pin" id="{self.P}t{i}" style="left:24px;top:24px;background:{TEAL};color:#0B0F17;font-size:44px">{escape(p["label"])}</div>'
                self.js.append(f"pop('t{i}', {round(at[i] + .15, 3)});")
            body += (f'<div id="{self.P}p{i}" style="position:absolute;inset:0"><img class="P-pic" id="{self.P}m{i}" src="{p["src"]}" alt="">'
                     f'<div class="P-scan" id="{self.P}s{i}"></div>{over}</div>')
            # pins point at parts, so a pinned picture stands still once the first pin is there
            still = min([self.t(n["at"]) for n in p.get("pins", [])] or [end])
            self.js.append(f"show('m{i}', {{ scale: 1.12 }}, {{ scale: 1 }}, {{ duration: {round(max(.4, still - at[i]), 2)}, ease: 'power2.out' }}, {at[i]});")
            self.js.append(f"show('s{i}', {{ x: -160, opacity: 1 }}, {{ x: {w}, opacity: 1 }}, {{ duration: .9, ease: 'power1.inOut' }}, {at[i]});")
            if i:
                self.js.append(f"show('p{i}', {{ opacity: 0 }}, {{ opacity: 1 }}, {{ duration: .18, ease: 'power1.out' }}, {at[i]});")
                self.js.append(f"tl.set('#{self.P}p{i - 1}', {{ opacity: 0 }}, {round(at[i] + .2, 3)});")
        self.box("pic", x, 510, w, h, f'<div class="P-shot">{body}</div>', "rise", at[0])

    def swap(self, items):
        self.shots(560, *BOX["swap"])
        h = 372 // len(items)
        for i, it in enumerate(items):
            line = ""
            if it.get("done"):
                self.js.append(f"grow('l{i}', 'scaleX', {self.t(it['done'])}, .35);")
                line = f'<div class="P-line" id="{self.P}l{i}"></div>'
            self.box(f"i{i}", 60, 510 + i * (h + 6), 470, h - 6, f'<div class="P-card"></div><div class="P-in" style="padding:0 24px">{self.chip(it, 72)}{self.lab({"label": it["label"]}, 300, 46)}</div>'
                     + line, "rise", self.t(it["at"]))
        r = self.spec["result"]
        self.box("res", 60, 900, 470, 130, f'<div class="P-card" style="background:{TEAL};box-shadow:none"></div><div class="P-in P-col" style="color:#0B0F17"><div class="P-lab" style="font-size:62px">{escape(r["label"])}</div></div>', "pop", self.t(r["at"]))

    def xray(self, _):
        self.shots(60, *BOX["xray"])

    def specs(self, items):
        h = 440 // len(items)
        for i, it in enumerate(items):
            px = min(120, round(430 / len(it["number"]) / .56))
            self.box(f"i{i}", 60, 510 + i * (h + 10), 960, h, f'<div class="P-card"></div><div class="P-in" style="padding:0 40px"><div class="P-num" style="width:440px;font-size:{px}px">{escape(it["number"])}</div>{self.lab({"label": it["label"]}, 420, 46)}</div>', "rise", self.t(it["at"]))
        self.box("tag", 60, 980, 960, 50, f'<div class="P-s" style="text-align:center">{escape(self.spec.get("tag", "Ayon sa seller"))}</div>', "rise", self.t(items[0]["at"]))

    def verdict(self, items):
        m, y = self.spec.get("meter"), 510
        h = (300 if m else 510) // len(items) - 14
        for i, it in enumerate(items):
            ink = S.TONE[it.get("tone", "ok")][0]
            self.box(f"i{i}", 60, y, 960, h, f'<div class="P-card" style="box-shadow:0 0 0 3px {ink}"></div><div class="P-in">{self.chip({"tone": "ok", **it}, min(96, h - 30))}<div>{self.lab({"tone": it.get("tone", "ok"), "label": it["label"]}, 740, 46)}<div class="P-s" style="color:{INK};margin-top:8px">{escape(it.get("note", ""))}</div></div></div>', "rise", self.t(it["at"]))
            y += h + 14
        if m:
            a, room = self.t(m["at"]), 860
            top = max(m["value"], m["limit"]) * 1.12
            lim, val = round(room * m["limit"] / top), round(room * m["value"] / top)
            self.js += [f"grow('mv', 'scaleX', {round(a + .3, 3)}, 1.1);", f"rise('ml', {round(a + .1, 3)});"]
            self.box("met", 60, y, 960, 1030 - y, f'<div class="P-card" style="box-shadow:0 0 0 3px {RED}"></div><div class="P-a P-t" style="left:36px;top:26px;color:{RED};font-size:44px">{escape(m["label"])}</div>'
                     f'<div class="P-a" style="left:36px;bottom:34px;width:{room}px;height:46px;border-radius:12px;background:#0B0F17"></div>'
                     f'<div class="P-a" id="{self.P}mv" style="left:36px;bottom:34px;width:{val}px;height:46px;border-radius:12px;background:{RED};transform-origin:0 50%"></div>'
                     f'<div class="P-a" id="{self.P}ml" style="left:{36 + lim - 3}px;bottom:22px;width:6px;height:70px;background:{INK}"></div>'
                     f'<div class="P-a P-s" style="right:{960 - 36 - lim + 14}px;bottom:92px;color:{INK}">{escape(m["limit_label"])}</div>'
                     f'<div class="P-a P-t" style="right:36px;top:26px;font-size:44px">mga {m["value"]} {escape(m["unit"])}</div>', "rise", a)

    def cta(self, _):
        ask, b = self.spec["ask"], self.spec["button"]
        self.box("ask", 60, 510, 960, 190, f'<div class="P-card" style="box-shadow:0 0 0 3px {TEAL}"></div><div class="P-in" style="justify-content:center">{self.chip({"tone": "ok", **ask}, 110)}{self.lab({"label": ask["label"]}, 690, 58)}</div>', "rise", self.t(ask["at"]))
        a = self.t(b["at"])
        self.box("btn", 60, 740, 960, 190, f'<div class="P-card" style="background:#E02B33;box-shadow:0 0 70px #E02B3366"></div><div class="P-in P-col">{self.lab({"label": b["label"]}, 860, 76)}</div>', "pop", a)
        self.js.append(f"pulse('btn', {round(a + 1.1, 3)});")




def style():
    P.NAVY, P.RED, P.GREEN, P.GREY, P.LINE = INK, RED, TEAL, GREY, LINE
    P.ON, P.OFF = "color: '#fff', backgroundColor: '#E02B33'", f"color: '{INK}', backgroundColor: 'transparent'"
    P.style()
    S.TONE = {"wh": (INK, "#223044"), "ink": (INK, "#223044"), "ok": (TEAL, "#12343A"), "bad": (RED, "#3A1820"), "api": ("#FFB36B", "#3A2A18")}
    S.CSS += CSS
    for k, (a, b) in {"swap": (2, 3), "xray": (0, 0), "specs": (2, 3), "verdict": (1, 3), "cta": (0, 0)}.items():
        S.MIN[k], S.MAX[k] = a, b


def hero(pose, photo, out):
    from PIL import Image, ImageDraw, ImageOps
    im = Image.new("RGBA", (1080, 1540))
    m = Image.open(pose).convert("RGBA")
    m = m.resize((round(m.width * 1500 / m.height), 1500), Image.LANCZOS)
    im.alpha_composite(m, (max(0, 250 - m.width // 2) if m.width < 800 else 0, 40))
    card = ImageOps.fit(Image.open(photo).convert("RGB"), (460, 530), Image.LANCZOS)
    mask = Image.new("L", card.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 459, 529), 40, fill=255)
    ImageDraw.Draw(im).rounded_rectangle((518, 92, 994, 638), 48, fill=TEAL)
    im.paste(card, (526, 100), mask)
    im.save(out)


def selftest():
    import tempfile
    style()
    ic = {k: '<svg width="64" height="64" stroke-width="1.75"></svg>' for k in ("bot", "message-circle")}
    with tempfile.TemporaryDirectory() as d:
        src = Path(d, "a.jpg"); src.write_bytes(b"x")
        pin = {"label": "Port", "at": 11, "x": 50, "y": 50, "lx": 30, "ly": 80}
        shot = [{"src": src.as_posix(), "at": 10, "pins": [pin]}]
        it = {"icon": "bot", "label": "X", "at": 11, "done": 12, "number": "35W"}
        ok = [{"template": "swap", "items": [it] * 3, "photos": shot, "result": {"label": "Isa", "at": 13}}, {"template": "xray", "photos": shot}, {"template": "specs", "items": [it] * 2},
              {"template": "verdict", "items": [it] * 2, "meter": {"label": "L", "unit": "Wh", "limit": 100, "limit_label": "Hanggang 100", "value": 111, "at": 12}},
              {"template": "cta", "ask": {"label": "A?", "at": 11}, "button": {"label": "B", "at": 12}}]
        for s in ok:
            assert "s1-pic" in (h := Affiliate("s1", s, 10, 5, ic).build()) or "photos" not in s, s["template"]
            assert CARD in h
        for bad in ({"template": "xray", "photos": [{**shot[0], "pins": [{**pin, "lx": 1}]}]}, {"template": "xray", "photos": [{**shot[0], "src": "nope.jpg"}]}):
            try:
                Affiliate("s1", bad, 10, 5, ic).build()
            except SystemExit:
                continue
            raise AssertionError(f"accepted {bad}")
    print("selftest ok")


if __name__ == "__main__":
    hero(*sys.argv[2:5]) if "--hero" in sys.argv else selftest()
