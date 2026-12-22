"""Scene templates: turn src/scenes.json into finished 9:16 scene files, so no worker has to write HTML.

usage (film root): <py> <skill>/scripts/scene.py [scene-id ...]      (no id = every scene in src/scenes.json)
                   <py> <skill>/scripts/scene.py --selftest
Every time is in GLOBAL seconds (the word times of src/timing/words.txt). film.json must already hold the scenes.

{"s03-versus": {"template": "versus",
   "headline": [["Chatbot", 22.3, "api"], ["vs", 22.9], "/", ["AI agent", 23.4, "wh"]],      "/" = new line, max 2
   "items": [{"icon": "message-circle", "label": "Chatbot", "note": "Gives an answer", "at": 24.9, "tone": "api"}],
   "zoom": 25.2, "emph": [25.6, 0]}}                                    camera push at; [time, item index] pulse

tones: wh blue, ok green, api orange, bad red, ink black (default wh). "at" = when it appears, "done" = when it is ticked.
templates (items):
  hero       1 big round icon + optional 1-2 chips under it           items[0] = the icon; "number" shows big text instead;
             no items = headline only, for a HYPE MODE close-up
  versus     2 stacked cards, "note" = a bubble on the card
  chat       window with 2-4 message bubbles ("side": "left" for the AI)      "title" = the window's name
  tiles      hub icon ("hub") + 2-4 tiles that join it, "done" ticks a tile
  checklist  window with 2-5 rows, "done" ticks a row                  "title"
  steps      2-3 rising blocks (weak -> strong)
  result     1 report window with a growing chart + 1-3 finished items "title"
  strike     1-2 bars, "done" draws a line through a bar
  photo      1-3 pictures one after the other (written by photo-story.py): "src", "at", "move" in|out|left|right|up|down,
             "focus" [x%, y%] = what must stay in view, "bg" = blurred copy: the whole picture shows on it, nothing is cropped;
             "full": true = the picture fills the screen (a film without a presenter)
  endcard    logo, "tagline", "button" (both [text, time]); "at" = when the logo lands
Icons are Lucide names from references/icons-lucide.html; a missing one is reported with the command that adds it.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

TONE = {"wh": ("#0066CC", "#DCEBFB"), "ok": ("#1B7F37", "#DDF3E2"), "api": ("#B64400", "#FDEBDD"),
        "bad": ("#C4161C", "#FBE1E2"), "ink": ("#1D1D1F", "#E8E8ED")}
MAX = {"hero": 3, "versus": 2, "chat": 4, "tiles": 4, "checklist": 5, "steps": 3, "result": 3, "strike": 2, "photo": 3, "endcard": 0}
MIN = {"hero": 0, "versus": 2, "chat": 2, "tiles": 2, "checklist": 2, "steps": 2, "result": 1, "strike": 1, "photo": 1, "endcard": 0}
LIGHT = {"wh": "#7CC4FF", "ok": "#6BE38A", "api": "#FFB36B", "bad": "#FF8A80"}  # headline tones on a photo
TICK = '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>'

CSS = """
@font-face { font-family: 'Geist'; font-weight: 100 900; src: url('assets/fonts/geist-var.woff2') format('woff2'); }
@font-face { font-family: 'Montserrat'; font-weight: 700; src: url('assets/brand/montserrat-700.woff2') format('woff2'); }
#root { position: absolute; inset: 0; width: 1080px; height: 1920px; overflow: hidden; font-family: 'Geist', sans-serif; color: #1D1D1F; }
.P-cam { position: absolute; inset: 0; transform-origin: 540px 780px; will-change: transform; }
.P-box { position: absolute; will-change: transform, opacity; }
.P-head { position: absolute; left: 60px; top: 262px; width: 960px; text-align: center; font-weight: 700; letter-spacing: -.035em; line-height: 1.12; white-space: nowrap; }
.P-w { display: inline-block; will-change: transform, opacity, filter; }
.P-card { position: absolute; inset: 0; border-radius: 32px; background: #fff; box-shadow: 0 0 0 1px rgba(0,0,0,.05), 0 4px 10px rgba(0,0,0,.05), 0 26px 50px -14px rgba(0,0,0,.2); }
.P-in { position: absolute; inset: 0; display: flex; align-items: center; gap: 24px; padding: 0 32px; box-sizing: border-box; }
.P-col { flex-direction: column; justify-content: center; text-align: center; gap: 18px; }
.P-chip { position: relative; flex: none; display: grid; place-items: center; border-radius: 28%; }
.P-lens { flex: none; display: grid; place-items: center; border-radius: 50%; background: #0071E3; color: #fff; box-shadow: 0 18px 36px -10px rgba(0,113,227,.55); }
.P-lab { font-weight: 700; letter-spacing: -.03em; line-height: 1.08; }
.P-note { margin-left: auto; padding: 20px 28px; border-radius: 26px; font-weight: 600; font-size: 38px; line-height: 1.12; letter-spacing: -.02em; }
.P-tick { position: absolute; display: grid; place-items: center; width: 46px; height: 46px; border-radius: 50%; background: #1B8A3C; will-change: transform; }
.P-tick svg { width: 58%; height: 58%; }
.P-bar { position: absolute; left: 0; right: 0; top: 0; height: 58px; display: flex; align-items: center; gap: 10px; padding: 0 24px; border-radius: 32px 32px 0 0; background: #F2F2F5; color: #6E6E73; font-weight: 600; font-size: 28px; }
.P-bar i { width: 14px; height: 14px; border-radius: 50%; background: #C7C7CC; }
.P-frame { position: absolute; inset: 0; overflow: hidden; border-radius: 36px; background: #D9DBE1; }
.P-pic { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; will-change: transform; }
.P-plate { width: 100%; height: 100%; border-radius: 36px; background: #0E1016; }
.P-line { position: absolute; left: 24px; right: 24px; top: 50%; height: 10px; margin-top: -5px; border-radius: 5px; background: #1D1D1F; transform-origin: 0 50%; }
"""

JS = """
  function sp(r, d) { var z = d == null ? 1 : d, w = 2 * Math.PI / r, dur = z >= 1 ? 9.23 / w : -Math.log(.001) / (z * w), wd = w * Math.sqrt(Math.max(1e-6, 1 - z * z));
    return { duration: dur, ease: function (p) { if (p >= 1) return 1; var t = p * dur; if (z >= 1) return 1 - (1 + w * t) * Math.exp(-w * t);
      return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t)); } }; }
  function go(id, a, b, s, at) { tl.fromTo('#' + P + id, a, Object.assign({ force3D: true, immediateRender: false }, b, s), at); }
  function show(id, a, b, s, at) { gsap.set('#' + P + id, a); go(id, a, b, s, at); }
  function word(id, at) { show(id, { opacity: 0, y: 26, filter: 'blur(10px)' }, { opacity: 1, y: 0, filter: 'blur(0px)' }, sp(.5), at); }
  function rise(id, at) { show(id, { opacity: 0, y: 50 }, { opacity: 1, y: 0 }, sp(.55), at); }
  function pop(id, at) { show(id, { scale: 0, opacity: 0 }, { scale: 1, opacity: 1 }, sp(.45, .78), at); }
  function grow(id, axis, at, dur) { var a = {}, b = {}; a[axis] = 0; b[axis] = 1; show(id, a, b, { duration: dur, ease: 'power3.out' }, at); }
  function pulse(id, at) { go(id, { scale: 1 }, { scale: 1.06 }, sp(.3, .7), at); go(id, { scale: 1.06 }, { scale: 1 }, sp(.35), at + .36); }
  function push(at, back) { go('cam', { scale: 1 }, { scale: 1.045 }, { duration: 1.1, ease: 'sine.inOut' }, at); go('cam', { scale: 1.045 }, { scale: 1 }, { duration: 1, ease: 'sine.inOut' }, back); }
  function quake(at) { var p = [0, 0]; [[16, -12], [-14, 10], [11, 8], [-8, -6], [5, 3], [0, 0]].forEach(function (v, i) { go('cam', { x: p[0], y: p[1] }, { x: v[0], y: v[1] }, { duration: .05, ease: 'none' }, at + i * .05); p = v; }); }
  function pan(id, k, at, dur) { k.forEach(function (v, i) { if (i) go(id, k[i - 1], v, i === 1 ? { duration: .45, ease: 'power3.out' } : { duration: Math.max(.1, dur - .45), ease: 'none' }, i === 1 ? at : at + .45); }); }
  function out(id, at) { tl.to('#' + P + id, { opacity: 0, y: 24, duration: .28, ease: 'power2.in' }, at); }
"""


class Scene:
    """Collects HTML and timeline calls for one scene; coordinates are plain page pixels (stage: x 60-1020, y 520-1030)."""

    def __init__(self, sid, spec, start, dur, icons):
        self.sid, self.spec, self.start, self.dur, self.icons = sid, spec, start, dur, icons
        self.P, self.html, self.js, self.ids = sid + "-", [], [], []

    def t(self, g, what="time"):
        v = round(g - self.start, 3)
        if not -.05 <= v < self.dur:
            raise SystemExit(f"{self.sid}: {what} {g} is outside the scene ({self.start:.2f}-{self.start + self.dur:.2f})")
        return max(.12, v)

    def icon(self, name, size):
        if name not in self.icons:
            raise SystemExit(f"{self.sid}: icon '{name}' is not in references/icons-lucide.html - run lucide-snippets.py "
                             f"references/icons-lucide.html with every icon name the film needs")
        svg = re.sub(r'(width|height)="\d+"', lambda m: f'{m[1]}="{size}"', self.icons[name], count=2)
        return svg.replace('stroke-width="1.75"', 'stroke-width="2"')

    def chip(self, it, size):
        ink, tint = TONE[it.get("tone", "wh")]
        return (f'<div class="P-chip" style="width:{size}px;height:{size}px;background:{tint};color:{ink}">'
                f'{self.icon(it["icon"], round(size * .54))}</div>') if it.get("icon") else ""

    def lab(self, it, room, px):
        """The label in its tone, shrunk so its longest line fits `room` px."""
        lines = it["label"].split("/")
        px = min(px, round(room / max(len(l) for l in lines) / .54))
        if px < 30:
            raise SystemExit(f"{self.sid}: label '{it['label']}' is too long - shorten it or split it with /")
        return (f'<div class="P-lab" style="font-size:{px}px;color:{TONE[it.get("tone", "ink")][0]}">'
                + "<br>".join(escape(l.strip()) for l in lines) + "</div>")

    def box(self, id_, x, y, w, h, inner, enter="rise", at=None):
        self.html.append(f'<div class="P-box" id="{self.P}{id_}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{inner}</div>')
        self.ids.append(id_)
        self.js.append(f"{enter}('{id_}', {at});")

    def tick(self, id_, at, style):
        self.js.append(f"pop('{id_}', {at});")
        return f'<div class="P-tick" id="{self.P}{id_}" style="{style}">{TICK}</div>'

    def window(self, y, h, at, title):
        self.box("win", 80, y, 920, h, f'<div class="P-card"></div><div class="P-bar"><i></i><i></i><i></i>&nbsp; {escape(title)}</div>', "rise", at)

    # ---- templates ----
    def hero(self, items):
        if not items:
            return  # headline only: the stage stays free for a close-up
        top, rest = items[0], items[1:]
        a = self.t(top["at"])
        size = 230 if rest else 300
        y = 540 if rest else 600
        if self.spec.get("number"):
            n = self.spec["number"]
            px = min(300, round(900 / len(n) / .58))
            self.box("i0", 60, y, 960, size, f'<div class="P-in P-col"><div class="P-lab" style="font-size:{px}px;color:{TONE[top.get("tone", "wh")][0]}">{escape(n)}</div></div>', "pop", a)
        else:
            ink = TONE[top.get("tone", "wh")][0] if top.get("tone", "wh") != "wh" else "#0071E3"
            self.box("i0", 540 - size // 2, y, size, size, f'<div class="P-lens" style="width:100%;height:100%;background:{ink}">{self.icon(top["icon"], round(size * .5))}</div>', "pop", a)
        w = 880 if len(rest) == 1 else 450
        for i, it in enumerate(rest):
            x = 100 if len(rest) == 1 else 80 + i * 470
            self.box(f"i{i + 1}", x, 815, w, 190, f'<div class="P-card"></div><div class="P-in" style="justify-content:center">{self.chip(it, 100)}{self.lab(it, w - 210, 58)}</div>', "rise", self.t(it["at"]))

    def versus(self, items):
        for i, it in enumerate(items):
            note = ""
            if it.get("note"):
                ink, tint = TONE[it.get("tone", "wh")]
                self.js.append(f"pop('n{i}', {self.t(it.get('done', it['at'] + .6))});")
                note = f'<div class="P-note" id="{self.P}n{i}" style="background:{tint};color:{ink}">{escape(it["note"]).replace("/", "<br>")}</div>'
            self.box(f"i{i}", 80, 535 + i * 255, 920, 230, f'<div class="P-card"></div><div class="P-in">{self.chip(it, 140)}{self.lab(it, 330 if note else 680, 68)}{note}</div>', "rise", self.t(it["at"]))

    def chat(self, items):
        self.window(535, 490, max(.12, self.t(items[0]["at"]) - .4), self.spec.get("title", "AI chat"))
        step = 420 / len(items)
        for i, it in enumerate(items):
            ink, tint = TONE[it.get("tone", "wh" if it.get("side") == "left" else "api")]
            left = it.get("side") == "left"
            r = "30px 30px 30px 8px" if left else "30px 30px 8px 30px"
            h = min(92, round(step - 14))
            self.box(f"i{i}", 110, round(600 + i * step + (step - h) / 2), 860, h,
                     f'<div style="position:absolute;{"left" if left else "right"}:0;top:0;height:100%;box-sizing:border-box;padding:0 32px;display:flex;align-items:center;gap:18px;border-radius:{r};background:{tint};color:{ink}">'
                     f'{self.icon(it["icon"], 42) if it.get("icon") else ""}{self.lab({**it, "tone": it.get("tone", "wh" if left else "api")}, 680, 44)}</div>', "rise", self.t(it["at"]))

    def tiles(self, items):
        hub = self.spec["hub"]
        a = self.t(hub.get("at", items[0]["at"] - .6))
        self.box("hub", 455, 525, 170, 170, f'<div class="P-lens" style="width:100%;height:100%">{self.icon(hub["icon"], 88)}</div>', "pop", a)
        for i, it in enumerate(items):
            t = self.t(it["at"])
            x, y = 80 + (i % 2) * 475, 740 + (i // 2) * 150
            if len(items) == 3 and i == 2:
                x = 317
            tick = self.tick(f"k{i}", self.t(it["done"]), "right:-12px;top:-12px") if it.get("done") else ""
            self.box(f"i{i}", x, y, 445, 130, f'<div class="P-card"></div><div class="P-in" style="padding:0 24px;gap:20px">{self.chip(it, 80)}{self.lab(it, 290, 44)}</div>{tick}', "rise", t)

    def checklist(self, items):
        self.window(535, 490, max(.12, self.t(items[0]["at"]) - .4), self.spec.get("title", "AI agent"))
        step = 416 / len(items)
        size = min(76, round(step - 16))
        for i, it in enumerate(items):
            tick = self.tick(f"k{i}", self.t(it["done"]), f"right:10px;top:{round(step / 2 - 23)}px") if it.get("done") else ""
            self.box(f"i{i}", 110, round(602 + i * step), 860, round(step), f'<div class="P-in" style="padding:0 6px">{self.chip(it, size)}{self.lab(it, 640, 48)}</div>{tick}', "rise", self.t(it["at"]))

    def steps(self, items):
        n = len(items)
        w = (940 - (n - 1) * 20) // n
        for i, it in enumerate(items):
            h = round(250 + 230 * (i / (n - 1)))
            self.box(f"i{i}", 70 + i * (w + 20), 1025 - h, w, h, f'<div class="P-card"></div><div class="P-in P-col" style="padding:0 16px">{self.chip(it, 110)}{self.lab(it, w - 50, 56)}</div>', "rise", self.t(it["at"]))

    def result(self, items):
        a = max(.12, self.t(items[0]["at"]) - .5)
        bars = "".join(f'<div id="{self.P}b{i}" style="position:absolute;left:{52 + i * 86}px;bottom:44px;width:60px;height:{h}px;border-radius:12px;background:#0071E3;transform-origin:50% 100%"></div>' for i, h in enumerate((70, 120, 95, 180)))
        lines = "".join(f'<div style="position:absolute;left:40px;width:{w}px;top:{92 + i * 34}px;height:14px;border-radius:7px;background:#DCDCE1"></div>' for i, w in enumerate((330, 280, 310)))
        self.box("win", 70, 545, 430, 470, f'<div class="P-card"></div><div class="P-bar"><i></i><i></i><i></i>&nbsp; {escape(self.spec.get("title", "Report"))}</div>{lines}{bars}', "rise", a)
        self.js += [f"grow('b{i}', 'scaleY', {round(a + .35 + i * .12, 3)}, .6);" for i in range(4)]
        for i, it in enumerate(items):
            t = self.t(it["at"])
            self.box(f"i{i}", 525, 545 + i * 162, 485, 146, f'<div class="P-card"></div><div class="P-in" style="padding:0 24px;gap:20px">{self.chip({"tone": "ok", **it}, 84)}{self.lab(it, 320, 42)}</div>'
                     + self.tick(f"k{i}", self.t(it.get("done", it["at"] + .35)), "right:-10px;top:-12px"), "rise", t)

    def strike(self, items):
        h = 190
        y0 = 780 - (len(items) * h + (len(items) - 1) * 30) // 2
        for i, it in enumerate(items):
            line = ""
            if it.get("done"):
                self.js.append(f"grow('l{i}', 'scaleX', {self.t(it['done'])}, .4);")
                line = f'<div class="P-line" id="{self.P}l{i}"></div>'
            ink, tint = TONE[it.get("tone", "api")]
            self.box(f"i{i}", 100, y0 + i * (h + 30), 880, h, f'<div class="P-card" style="background:{tint}"></div><div class="P-in" style="justify-content:center;color:{ink}">{self.icon(it["icon"], 80) if it.get("icon") else ""}{self.lab({"tone": "api", **it}, 640, 64)}</div>{line}', "rise", self.t(it["at"]))

    def photo(self, items):
        full = self.spec.get("full")
        x, y, w, h = (0, 0, 1080, 1920) if full else (60, 520, 960, 510) if self.spec.get("headline") else (60, 262, 960, 768)
        at = [0 if full and i == 0 else self.t(it["at"]) for i, it in enumerate(items)]
        layers = ""
        for i, it in enumerate(items):
            for f in (it["src"], it.get("bg")):
                if f and not Path(f).is_file():
                    raise SystemExit(f"{self.sid}: {f} is missing")
            fx, fy = it.get("focus", (50, 50))
            whole = it.get("bg")
            back = f'<img class="P-pic" src="{whole}" alt="">' if whole else ""
            layers += (f'<div id="{self.P}p{i}" style="position:absolute;inset:0">{back}<img class="P-pic" id="{self.P}m{i}" src="{it["src"]}" alt="" '
                       f'style="object-fit:{"contain" if whole else "cover"};object-position:{fx}% {fy}%;transform-origin:{fx}% {fy}%"></div>')
            a, b = (.93, 1.0) if whole else (1.04, 1.16)
            side = {"left": ("xPercent", 1), "right": ("xPercent", -1), "up": ("yPercent", 1), "down": ("yPercent", -1)}.get(it.get("move", "in"))
            if side and not whole:  # 1.16 leaves 8% on every side, the pan uses 5
                keys = [{"scale": 1.3, side[0]: 5 * side[1]}, {"scale": 1.16, side[0]: 5 * side[1]}, {"scale": 1.16, side[0]: -5 * side[1]}]
                self.js.append(f"gsap.set('#{self.P}m{i}', {{ transformOrigin: '50% 50%' }});")
            else:
                a, b = (b, a) if it.get("move") == "out" else (a, b)
                keys = [{"scale": round(a + .14, 2)}, {"scale": a}, {"scale": b}]
            end = at[i + 1] + .2 if i + 1 < len(items) else self.dur
            self.js.append(f"gsap.set('#{self.P}m{i}', {json.dumps(keys[0])}); pan('m{i}', {json.dumps(keys)}, {at[i]}, {round(end - at[i], 3)});")
            if i:
                self.js.append(f"show('p{i}', {{ opacity: 0 }}, {{ opacity: 1 }}, {{ duration: .2, ease: 'power1.out' }}, {at[i]});")
        if full:  # hard cuts between scenes: a photo never fades to the empty ground
            self.html.append(f'<div class="P-frame" style="border-radius:0">{layers}</div>')
            if self.spec.get("headline"):
                first = min(w[1] for w in self.spec["headline"] if w != "/")  # a plate, so it reads on any picture
                self.html.append(f'<div class="P-box" id="{self.P}plate" style="left:60px;top:240px;width:960px;height:245px"><div class="P-plate"></div></div>')
                self.ids.append("plate")
                self.js.append(f"grow('plate', 'scaleX', {max(.12, round(self.t(first) - .1, 3))}, .35);")
        else:
            self.box("pic", x, y, w, h, f'<div class="P-card"></div><div class="P-frame" style="inset:10px;border-radius:26px">{layers}</div>', "rise", at[0])

    def endcard(self, _):
        s = self.spec
        logo = next((n for n in ("logo.png", "logo.svg") if Path("assets/brand", n).is_file()), None)
        if not logo:
            raise SystemExit("assets/brand/logo.png is missing")
        self.box("logo", 60, 290, 960, 340, f'<div class="P-in P-col"><img src="assets/brand/{logo}" alt="" style="height:340px;width:auto;display:block"></div>', "pop", self.t(s["at"]))
        text, at = s["tagline"]
        self.box("tag", 60, 665, 960, 150, f'<div class="P-in P-col">{self.lab({"label": text}, 900, 62)}</div>', "rise", self.t(at))
        text, at = s["button"]
        px = min(46, round(640 / len(text) / .56))
        self.box("btn", 60, 850, 960, 120, f'<div class="P-in P-col"><div style="padding:30px 52px;border-radius:999px;background:#D82D31;color:#fff;font:700 {px}px/1 Montserrat,sans-serif;white-space:nowrap;box-shadow:0 8px 0 #A81F23,0 26px 40px -14px rgba(168,31,35,.5)">{escape(text)}</div></div>', "rise", self.t(at))
        self.js.append(f"pulse('btn', {round(self.t(at) + 1, 3)});")

    def headline(self):
        lines, ids = [[]], []
        for w in self.spec.get("headline", []):
            if w == "/":
                lines.append([]); continue
            lines[-1].append(w)
        if len(lines) > 2:
            raise SystemExit(f"{self.sid}: a headline has 2 lines at most")
        longest = max(len(" ".join(w[0] for w in l)) for l in lines) or 1
        px = min(96 if len(lines) == 1 else 88, round(940 / longest / .53))
        if px < 54:
            raise SystemExit(f"{self.sid}: headline line of {longest} letters is too long (17-33 fit)")
        html = []
        for l in lines:
            row = []
            for w in l:
                n = f"h{len(ids)}"; ids.append(n)
                tone = (LIGHT.get(w[2], "#fff") if len(w) > 2 else "#fff") if self.spec.get("full") else TONE[w[2]][0] if len(w) > 2 else "#1D1D1F"
                row.append(f'<span class="P-w" id="{self.P}{n}" style="color:{tone}">{escape(w[0])}</span>')
                self.js.append(f"word('{n}', {self.t(w[1], 'headline word')});")
            html.append(f"<div>{' '.join(row)}</div>")
        pad = 45 if len(lines) == 1 else 0
        return f'<div class="P-head" style="font-size:{px}px;padding-top:{pad}px">{"".join(html)}</div>' if ids else "", ids

    def build(self, last=False):
        s, name = self.spec, self.spec["template"]
        items = s.get("items", [])
        if name not in MAX:
            raise SystemExit(f"{self.sid}: unknown template '{name}' ({', '.join(MAX)})")
        if not MIN[name] <= len(items) <= MAX[name]:
            raise SystemExit(f"{self.sid}: '{name}' takes {MIN[name]}-{MAX[name]} items, got {len(items)}")
        head, hids = self.headline()
        getattr(self, name)(items)
        D = self.dur
        if s.get("zoom"):
            z = self.t(s["zoom"])
            if z + 2.4 > D:
                raise SystemExit(f"{self.sid}: zoom at {s['zoom']} needs 2.4s before the scene ends")
            self.js.append(f"push({z}, {round(min(z + 2.4, D - 1.4), 3)});")
        if s.get("emph"):
            self.js.append(f"pulse('i{s['emph'][1]}', {self.t(s['emph'][0])});")
        for g in self.spec.get("_shakes", []):  # HYPE MODE landings
            if 0 <= g - self.start < D - .4:
                self.js.append(f"quake({round(g - self.start, 3)});")
        if not last:  # the last scene holds to the end
            self.js += [f"out('{i}', {round(D - .4, 3)});" for i in hids + self.ids]
        sid, P = self.sid, self.P
        full = f'data-start="0" data-duration="{D}"'
        body = "\n".join(self.html)
        doc = f"""<!-- Generated by talking-explainer/scripts/scene.py ({name}) - edit src/scenes.json, not this file. -->
<template>
<link rel="stylesheet" href="assets/kit.css">
<style>{CSS}</style>
<div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
  <div id="{P}ground" class="clip kit-ground" {full} data-track-index="0"></div>
  <div id="{P}stage" class="clip" {full} data-track-index="1" style="position:absolute;inset:0"><div class="P-cam" id="{P}cam">
{body}
  </div></div>
  <div id="{P}headbox" class="clip" {full} data-track-index="2" style="position:absolute;inset:0">{head}</div>
  <div id="{P}grain" class="clip kit-grain" {full} data-track-index="9"></div>
</div>
<script>
(function () {{
  var P = '{P}', tl = gsap.timeline({{ paused: true }});{JS}
  {chr(10).join('  ' + j for j in self.js).strip()}
  window.__timelines = window.__timelines || {{}};
  window.__timelines['{sid}'] = tl;
}})();
</script>
</template>
"""
        return doc.replace(".P-", f".{P}").replace('"P-', f'"{P}').replace(" P-", f" {P}")


def load_icons(p):
    return {m[1]: m[2].strip() for m in re.finditer(r"<!-- ([a-z0-9-]+) -->\s*(<svg.*?</svg>)", p.read_text(encoding="utf-8"), re.S)}


def main(only):
    f = json.loads(Path("film.json").read_text(encoding="utf-8"))
    specs = json.loads(Path("src/scenes.json").read_text(encoding="utf-8"))
    bar = 60 / f["bpm"] * f.get("beats_per_bar", 4)
    hp = Path("src/hype.json")
    if hp.exists():
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "spatial-film/scripts"))
        import hype
        shakes = hype.shake_times(json.loads(hp.read_text(encoding="utf-8")))
        for s in specs.values():
            s["_shakes"] = shakes
    icons, t = load_icons(Path("references/icons-lucide.html")), 0.0
    known = [s[0] for s in f["scenes"]]
    stray = [s for s in list(specs) + only if s not in known]
    if stray:
        sys.exit(f"not in film.json: {', '.join(stray)}")
    for sid, bars in f["scenes"]:
        d = round(bars * bar, 4)
        if sid in specs and (not only or sid in only):
            out = Path("compositions", f"{sid}.html")
            out.write_text(Scene(sid, specs[sid], round(t, 4), d, icons).build(sid == known[-1]), encoding="utf-8")
            print(f"{out} ({specs[sid]['template']}, {d}s)")
        t += d


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        ic = {"bot": '<svg width="64" height="64" stroke-width="1.75"></svg>'}
        ok = {"template": "versus", "headline": [["A", 10.5], "/", ["B", 11, "wh"]],
              "items": [{"icon": "bot", "label": "X", "at": 10.2}, {"icon": "bot", "label": "Y", "at": 12, "note": "n"}]}
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            here = os.getcwd()
            os.chdir(d)
            Path("a.jpg").write_bytes(b"x")
            pic = {"template": "photo", "items": [{"src": "a.jpg", "at": 10}, {"src": "a.jpg", "at": 12, "move": "left", "bg": "a.jpg"}]}
            h = Scene("s02-x", pic, 10, 5, ic).build()
            assert "rise('pic', 0.12)" in h and "show('p1'" in h and "object-fit:contain" in h and "out('pic'" in h
            h = Scene("s02-x", {**pic, "full": True, "headline": [["A", 11, "bad"]]}, 10, 5, ic).build()
            assert "grow('plate', 'scaleX', 0.9" in h and "out('pic'" not in h and "#FF8A80" in h
            try:
                Scene("s02-x", {"template": "photo", "items": [{"src": "no.jpg", "at": 10}]}, 10, 5, ic).build()
                raise AssertionError("accepted a missing photo")
            except SystemExit:
                pass
            finally:
                os.chdir(here)
        h = Scene("s02-x", ok, 10, 5, ic).build()
        assert "rise('i1', 2)" in h and "word('h1', 1)" in h and 'class="s02-x-card"' in h and "P-card" not in h
        for bad in ({"items": ok["items"][:1]}, {"template": "nope"}, {"headline": [["A", 99]]}, {"items": [{"icon": "zz", "label": "X", "at": 11}] * 2}):
            try:
                Scene("s02-x", {**ok, **bad}, 10, 5, ic).build()
            except SystemExit:
                continue
            raise AssertionError(f"accepted {bad}")
        print("selftest ok")
    else:
        main(sys.argv[1:])
