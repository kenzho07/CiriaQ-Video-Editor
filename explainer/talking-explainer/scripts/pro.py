"""PRO MODE: the calm business look for a talking explainer - a waist-up presenter who only talks, points and nods, navy + red on
white, charts that draw themselves, sentence captions beside his head. HYPE MODE stays the default; use this when the user says PRO MODE.

usage (film root): <py> <skill>/scripts/pro.py [--selftest]
photo-story.py runs it for a src/story.json with "look": "pro" and "topic": "LLMOps" (the small text at the top right). There
"beats" are poses, not moods: ["present", "word"] - idle, present, point, think, thumbs-up, wave. No src/hype.json.
Reads film.json, src/scenes.json, src/story.json, the word times; writes every scene, m-brand (header), m-captions, and calms m-presenter.

All templates of scene.py work here in the pro style. Extra ones (times as in scene.py):
  quote   a big statement: "headline" only
  trend   1 line chart: item "label" = its name, "note" = the callout, "at" = calm line, "done" = when it shoots up; "axis": ["Dati", "Ngayon"]
  kpi     2-4 dashboard cards with a small line; "move": "up" | "flat"
  bars    2 bars that grow at "done"; "share" 0-1 = how long, "note" = small text at the right
  flow    2-5 numbered steps under each other, "done" ticks a step, "note" = small text at the right
Made-up numbers never appear; a chart always carries "tag" (default "Sample data"). Set "tag" to the source when the data is real.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as S  # noqa: E402

NAVY, RED, GREEN, GREY, LINE = "#0B1530", "#C9252A", "#1B6E3C", "#566079", "#DCE1EA"
ON, OFF = f"color: '{RED}'", f"color: '{NAVY}'"  # caption word: spoken, not spoken
EXTRA = {"quote": (0, 0), "trend": (1, 1), "kpi": (2, 4), "bars": (2, 2), "flow": (2, 5)}
CSS = f"""
#root {{ color: {NAVY}; }}
.kit-ground {{ background: linear-gradient(180deg, #FFFFFF 0%, #F7F9FC 58%, #E9EEF6 100%) !important; }}
.kit-grain {{ display: none; }}
.P-head {{ text-align: left; line-height: 1.1; letter-spacing: -.032em; }}
.P-card {{ border-radius: 18px; box-shadow: 0 0 0 2px {LINE}, 0 18px 40px -22px rgba(11,21,48,.28); }}
.P-bar {{ border-radius: 18px 18px 0 0; color: {GREY}; }}
.P-chip {{ border-radius: 14px; }}
.P-lens {{ background: {NAVY}; box-shadow: none; }}
.P-note {{ border-radius: 12px; }}
.P-tick {{ background: {GREEN}; }}
.P-t {{ font-weight: 650; font-size: 38px; letter-spacing: -.02em; line-height: 1.1; white-space: nowrap; }}
.P-s {{ font-weight: 500; font-size: 32px; color: {GREY}; letter-spacing: -.01em; line-height: 1.2; white-space: nowrap; }}
.P-a {{ position: absolute; }}
.P-svg {{ position: absolute; overflow: visible; }}
"""
JS = """
  function word(id, at) { show(id, { opacity: 0, y: 14 }, { opacity: 1, y: 0 }, { duration: .5, ease: 'power3.out' }, at); }
  function rise(id, at) { show(id, { opacity: 0, y: 22 }, { opacity: 1, y: 0 }, { duration: .6, ease: 'power3.out' }, at); }
  function pop(id, at) { show(id, { scale: .92, opacity: 0 }, { scale: 1, opacity: 1 }, { duration: .4, ease: 'power3.out' }, at); }
  function draw(id, at, d) { show(id, { strokeDashoffset: 1 }, { strokeDashoffset: 0 }, { duration: d, ease: 'power1.inOut' }, at); show(id + 'v', { opacity: 0 }, { opacity: 1 }, { duration: .01 }, at); }
  function out(id, at) { tl.to('#' + P + id, { opacity: 0, duration: .26, ease: 'power1.in' }, at); }
"""
path = lambda pts: "M" + "L".join(f"{x} {y}" for x, y in pts)


class Pro(S.Scene):
    def line(self, id_, pts, color, w, at, dur):
        self.js.append(f"draw('{id_}', {round(at, 3)}, {dur});")
        return (f'<g id="{self.P}{id_}v"><path id="{self.P}{id_}" d="{path(pts)}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{color}" '
                f'stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/></g>')

    def small(self, it, key="note"):
        return escape(it.get(key, ""))

    def quote(self, _):
        if not self.spec.get("headline"):
            raise SystemExit(f"{self.sid}: a quote needs a headline")
        self.html.append(f'<div class="P-box" id="{self.P}bar" style="left:60px;top:690px;width:220px;height:8px;background:{RED};transform-origin:0 50%"></div>')
        self.ids.append("bar")
        self.js.append(f"grow('bar', 'scaleX', {self.t(self.spec['headline'][0][1])}, .9);")

    def trend(self, items):
        it = items[0]
        a, up = self.t(it["at"]), self.t(it["done"])
        old, new = self.spec.get("axis", ["Dati", "Ngayon"])
        calm = [(0, 236), (70, 226), (140, 240), (210, 222), (280, 234), (350, 226), (420, 232), (500, 226)]
        hot = [(500, 226), (560, 196), (620, 140), (680, 78), (740, 30), (800, 8)]
        c = S.TONE[it.get("tone", "bad")][0]
        grid = "".join(f'<path d="M0 {y}H820" stroke="{LINE}" stroke-width="2"/>' for y in (0, 88, 176, 264))
        call = ""
        if it.get("note"):
            self.js.append(f"rise('call', {round(up + .7, 2)});")
            call = f'<div class="P-a" id="{self.P}call" style="right:300px;top:142px;padding:14px 22px;border-radius:12px;background:{c};color:#fff;font-weight:650;font-size:34px;white-space:nowrap">{self.small(it)}</div>'
        self.box("win", 60, 510, 960, 510, f'<div class="P-card"></div><div class="P-a P-t" style="left:40px;top:36px">{self.small(it, "label")}</div>'
                 f'<div class="P-a P-s" style="right:40px;top:40px">{escape(self.spec.get("tag", "Sample data"))}</div>'
                 f'<svg class="P-svg" style="left:70px;top:150px" width="820" height="270" viewBox="0 0 820 270">{grid}{self.line("l1", calm, NAVY, 7, a + .3, round(max(.4, min(1.9, up - a - .3)), 2))}{self.line("l2", hot, c, 9, up, .9)}</svg>'
                 f'<div class="P-a P-s" style="left:70px;top:440px">{escape(old)}</div><div class="P-a P-s" style="right:70px;top:440px">{escape(new)}</div>{call}', "rise", a)

    def kpi(self, items):
        flat, up = [(0, 40), (60, 30), (120, 44), (180, 26), (240, 36), (340, 24)], [(0, 60), (70, 54), (140, 46), (200, 34), (270, 14), (340, 2)]
        for i, it in enumerate(items):
            a = self.t(it["at"])
            self.box(f"i{i}", 60 + i % 2 * 490, 510 + i // 2 * 265, 470, 245,
                     f'<div class="P-card"></div><div class="P-a" style="left:28px;top:28px;display:flex;align-items:center;gap:18px">{self.chip(it, 64)}{self.lab({"label": it["label"]}, 330, 38)}</div>'
                     f'<svg class="P-svg" style="left:34px;top:146px" width="400" height="64" viewBox="0 0 340 64">{self.line(f"s{i}", up if it.get("move") == "up" else flat, S.TONE[it.get("tone", "wh")][0], 6, a + .2, .9)}</svg>', "rise", a)

    def bars(self, items):
        for i, it in enumerate(items):
            c, note = S.TONE[it.get("tone", "wh")][0], it.get("note") or ("" if i else self.spec.get("tag", "Sample data"))
            self.js.append(f"grow('b{i}', 'scaleX', {self.t(it['done'])}, .8);")
            bar = "position:absolute;left:36px;top:140px;height:56px;border-radius:8px"
            self.box(f"i{i}", 60, 510 + i * 262, 960, 244, f'<div class="P-card"></div><div class="P-a P-t" style="left:36px;top:44px;font-size:46px;color:{c}">{self.small(it, "label")}</div>'
                     f'<div class="P-a P-s" style="right:36px;top:54px">{escape(note)}</div><div style="{bar};width:888px;background:#EEF1F6"></div>'
                     f'<div id="{self.P}b{i}" style="{bar};width:{round(888 * it["share"])}px;background:{c};transform-origin:0 50%"></div>', "rise", self.t(it["at"]))

    def flow(self, items):
        n, h = len(items), 496 // len(items)
        d = min(82, h - 18)
        ring = f"left:0;top:{(h - d) // 2}px;width:{d}px;height:{d}px;border-radius:50%;display:grid;place-items:center"
        self.box("win", 60, 510, 960, 516, '<div class="P-card"></div>', "rise", max(.12, round(self.t(items[0]["at"]) - .4, 3)))
        for i, it in enumerate(items):
            y, a, tick = 520 + i * h, self.t(it["at"]), ""
            if i:
                self.box(f"c{i}", 96 + d // 2 - 2, y - (h - d) // 2 + 2, 4, h - d - 4, f'<div style="width:100%;height:100%;background:{LINE}"></div>', "rise", a)
            if it.get("done"):
                self.js.append(f"pop('k{i}', {self.t(it['done'])});")
                tick = f'<div class="P-a" id="{self.P}k{i}" style="{ring};background:{GREEN if i == n - 1 else NAVY}"><div style="width:{d // 2}px;height:{d // 2}px">{S.TICK}</div></div>'
            face = self.icon(it["icon"], d // 2) if it.get("icon") else f'<b style="font-size:{d // 2}px">{i + 1}</b>'
            room = 760 - round(len(it.get("note", "")) * 17)  # the note is 32 px high
            self.box(f"i{i}", 96, y, 890, h, f'<div class="P-a" style="{ring};box-sizing:border-box;border:4px solid {NAVY};background:#fff;color:{NAVY}">{face}</div>{tick}'
                     f'<div class="P-a" style="left:{d + 34}px;top:0;height:100%;display:flex;align-items:center;white-space:nowrap">{self.lab({"label": it["label"]}, room, 44)}</div>'
                     f'<div class="P-a P-s" style="right:10px;top:0;height:100%;display:flex;align-items:center">{self.small(it)}</div>', "rise", a)

    def endcard(self, _):
        s = self.spec
        logo = next((n for n in ("logo.png", "logo.svg") if Path("assets/brand", n).is_file()), None)
        if not logo:
            raise SystemExit("assets/brand/logo.png is missing")
        self.box("logo", 60, 300, 960, 300, f'<div class="P-in P-col"><img src="assets/brand/{logo}" alt="" style="height:300px;width:auto;display:block"></div>', "pop", self.t(s["at"]))
        self.box("tag", 60, 640, 960, 170, f'<div class="P-in P-col">{self.lab({"label": s["tagline"][0], "tone": "wh"}, 900, 64)}</div>', "rise", self.t(s["tagline"][1]))
        px = min(40, round(700 / len(s["button"][0]) / .54))
        self.box("btn", 60, 850, 960, 110, f'<div class="P-in P-col"><div style="padding:28px 48px;border-radius:14px;background:{NAVY};color:#fff;font-weight:650;font-size:{px}px;line-height:1;white-space:nowrap">{escape(s["button"][0])}</div></div>', "rise", self.t(s["button"][1]))

    def headline(self):
        html, ids = super().headline()
        top = 190 if self.spec["template"] == "quote" else 0
        html = re.sub(r"font-size:(\d+)px;padding-top:(\d+)px", lambda m: f"font-size:{min(84 if top else 80, int(m[1]))}px;padding-top:{top or m[2]}px", html)
        return html.replace("#1D1D1F", NAVY), ids


def style():
    S.TONE = {"wh": (NAVY, "#E9EDF5"), "ink": (NAVY, "#E9EDF5"), "bad": (RED, "#FBEAEA"), "ok": (GREEN, "#E4F2E9"), "api": (GREY, "#EEF0F5")}
    if CSS not in S.CSS:
        S.CSS, S.JS = S.CSS + CSS, S.JS + JS
    for k, (a, b) in EXTRA.items():
        S.MIN[k], S.MAX[k] = a, b


def overlay(id_, total, css, body, js):
    Path(f"compositions/{id_}.html").write_text(f"""<!-- Generated by talking-explainer/scripts/pro.py - do not edit. -->
<template>
<style>
@font-face {{ font-family: 'Geist'; font-weight: 100 900; src: url('assets/fonts/geist-var.woff2') format('woff2'); }}
#root {{ position: absolute; inset: 0; width: 1080px; height: 1920px; overflow: hidden; }}
{css}
</style>
<div id="root" data-composition-id="{id_}" data-width="1080" data-height="1920">
  <div id="{id_}-layer" class="clip" data-start="0" data-duration="{total}" data-track-index="1" style="position:absolute;inset:0">
{body}
  </div>
</div>
<script>
(function () {{
  var tl = gsap.timeline({{ paused: true }});
  {js}
  window.__timelines = window.__timelines || {{}};
  window.__timelines['{id_}'] = tl;
}})();
</script>
</template>
""", encoding="utf-8")


def phrases(words):
    """[[(text, start, end), ...]]: up to 5 words or 30 letters; a comma, a full stop or a pause starts a new one."""
    out = []
    for t, s, e in words:
        g = out[-1] if out else None
        if g and len(g) < 5 and len(" ".join(w[0] for w in g) + " " + t) <= 30 and g[-1][0][-1] not in ".,!?:;" and s - g[-1][2] < .4:
            g.append((t, s, e))
        else:
            out.append([(t, s, e)])
    return out


def captions(words, total):
    gs, html, js = phrases(words), [], []
    for n, g in enumerate(gs):
        html.append(f'<div class="cg" id="mc{n}">' + " ".join(f'<span id="mc{n}-{i}">{escape(w[0])}</span>' for i, w in enumerate(g)) + "</div>")
        a, z = max(0, g[0][1] - .05), min(gs[n + 1][0][1] - .05 if n + 1 < len(gs) else total, g[-1][2] + .5)
        js.append(f"tl.set('#mc{n}', {{ opacity: 1 }}, {a:.3f}); tl.set('#mc{n}', {{ opacity: 0 }}, {z:.3f});")
        for i, w in enumerate(g):
            js.append(f"tl.set('#mc{n}-{i}', {{ {ON} }}, {max(a, w[1] - .03):.3f});")
            if i + 1 < len(g):
                js.append(f"tl.set('#mc{n}-{i}', {{ {OFF} }}, {g[i + 1][1] - .03:.3f});")
    overlay("m-captions", total, f""".cg {{ position: absolute; left: 540px; top: 1085px; width: 480px; height: 250px; display: flex; flex-wrap: wrap; gap: 0 .24em; align-content: center; opacity: 0;
  font: 700 58px/1.16 'Geist', sans-serif; letter-spacing: -.03em; color: {NAVY}; }} .cg span {{ border-radius: 12px; padding: 0 .1em; margin: 0 -.1em; }}""", "\n".join(html), "\n  ".join(js))
    return len(gs)


def header(name, topic, end, total):
    logo = next((n for n in ("logo.png", "logo.svg") if Path("assets/brand", n).is_file()), None)
    img = f'<img src="assets/brand/{logo}" alt="">' if logo else ""
    overlay("m-brand", total, f"""#hd {{ position: absolute; left: 60px; top: 150px; width: 960px; height: 72px; display: flex; align-items: center; gap: 18px; white-space: nowrap; font: 650 32px/1 'Geist', sans-serif; letter-spacing: -.02em; color: {NAVY}; }}
#hd img {{ height: 72px; width: auto; }} #hd span {{ margin-left: auto; font-weight: 500; color: {GREY}; }}
#rail {{ position: absolute; left: 60px; top: 236px; width: 960px; height: 4px; background: {LINE}; }} #prog {{ width: 100%; height: 100%; background: {RED}; transform-origin: 0 50%; }}""",
            f'<div id="hd">{img}{escape(name)}<span>{escape(topic)}</span></div><div id="rail"><div id="prog"></div></div>',
            f"tl.fromTo('#prog', {{ scaleX: 0 }}, {{ scaleX: 1, duration: {end:.2f}, ease: 'none' }}, 0); tl.to(['#hd', '#rail'], {{ opacity: 0, duration: .3 }}, {end - .1:.2f});")


def main():
    R = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    f, specs, story = R("film.json"), R("src/scenes.json"), R("src/story.json")
    if Path("src/hype.json").exists():
        sys.exit("src/hype.json is HYPE MODE - a PRO MODE film has none; build it with photo-story.py")
    make = Pro
    if story["look"] == "affiliate":
        import affiliate
        affiliate.style()
        make = affiliate.Affiliate
    else:
        style()
    icons, t = S.load_icons(Path("references/icons-lucide.html")), 0.0
    last = f["scenes"][-1][0]
    for sid, d in f["scenes"]:  # photo-story films: 60 bpm, 1 beat per bar, so bars are seconds
        Path("compositions", f"{sid}.html").write_text(make(sid, specs[sid], round(t, 4), d, icons).build(sid == last), encoding="utf-8")
        t += d
    total = round(t, 4)
    p = Path("compositions/m-presenter.html")
    h = p.read_text(encoding="utf-8")
    p.write_text(h.replace("{ scaleX: 1.04, scaleY: 0.95 }", "{ scaleX: 1, scaleY: 0.988 }").replace("back.out(2.2)", "power2.out"), encoding="utf-8")
    header(R("brand.json")["name"], story.get("topic", ""), total - f["scenes"][-1][1], total)
    from importlib import import_module
    fx = Path("src/timing/fixes.json")
    words = [(t, s, e) for t, s, e in import_module("build-captions").glued(R("src/timing/vo-words.json"), R(fx) if fx.exists() else ()) if re.search(r"\w", t)]
    print(f"PRO MODE: {len(specs)} scenes, header, {captions(words, total)} caption phrases")


def selftest():
    style()
    ic = {"bot": '<svg width="64" height="64" stroke-width="1.75"></svg>'}
    at = {"icon": "bot", "label": "X", "at": 11, "done": 12}
    for name, items in (("trend", [at]), ("kpi", [at] * 4), ("bars", [{**at, "share": .5}] * 2), ("flow", [at] * 5), ("checklist", [at] * 2)):
        h = Pro("s02-x", {"template": name, "items": items, "headline": [["A", 10.5]]}, 10, 5, ic).build()
        assert "P-card" not in h and "s02-x-card" in h and NAVY in h, name
    h = Pro("s02-x", {"template": "trend", "items": [at]}, 10, 5, ic).build()
    assert "Sample data" in h and "draw('l2', 2, 0.9)" in h
    assert "padding-top:190px" in Pro("s", {"template": "quote", "headline": [["A", 10.5]]}, 10, 5, ic).build()
    for bad in ({"template": "quote"}, {"template": "bars", "items": [at]}):
        try:
            Pro("s", bad, 10, 5, ic).build()
        except SystemExit:
            continue
        raise AssertionError(f"accepted {bad}")
    w = [(t, i * .3, i * .3 + .2) for i, t in enumerate("Hi, this is one two three four five.".split())]
    assert [len(g) for g in phrases(w)] == [1, 5, 2]
    print("selftest ok")


if __name__ == "__main__":
    import pro  # affiliate.py recolours this same module
    pro.selftest() if "--selftest" in sys.argv else pro.main()
