"""Write compositions/m-captions.html - the user's approved captions: the word being SPOKEN grows and turns white on a red
box, its neighbour stays small and white with a black outline. Sits beside the presenter (centre x 665, y 1440), so the
character is never covered and TikTok's username/description (y > 1540) never covers the words. 9:16 films only.
A film without the m-presenter overlay (photo story, "no mascot") gets them centred and bigger.

usage (film root): <py> <skill>/scripts/build-captions.py [--selftest]
Reads film.json + src/timing/vo-words.json + src/timing/fixes.json (optional, from wordcheck.py: spelling on screen only)
and adds the overlay to film.json. Scenes must leave x 420-920, y 1330-1540 empty.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

from PIL import ImageFont

CX, CY, MAXW, BASE = 665, 1440, 440, 58
BIG_KEY, BIG = 1.9, 1.4  # growth of the group's key word / of any other spoken word
RED = "#D82D31"
FONT = Path(__file__).resolve().parent.parent / "assets/fonts/geist-var.woff2"


def glued(rows, fixes=()):
    """Flat [[text, start, end]]; "24" "-7" are glued back together, fixes replace spans by time."""
    out = []
    for w in (w for r in rows for w in r["words"]):
        t = w["w"].strip()
        if out and t.startswith("-"):
            out[-1] = [out[-1][0] + t, out[-1][1], w["e"]]
        elif t:
            out.append([t, w["s"], w["e"]])
    for f in fixes:
        hit = [i for i, w in enumerate(out) if w[1] >= f["s"] - .01 and w[2] <= f["e"] + .01]
        if hit:
            a, b, new = out[hit[0]][1], out[hit[-1]][2], f["to"].split()
            step = (b - a) / len(new)
            out[hit[0]:hit[-1] + 1] = [[n, a + i * step, a + (i + 1) * step] for i, n in enumerate(new)]
        else:
            near = [f"{w[0]} {w[1]:.2f}-{w[2]:.2f}" for w in out if w[1] < f["e"] + .5 and w[2] > f["s"] - .5]
            print(f"WARNING: the fix \"{f['to']}\" at {f['s']}-{f['e']} changed nothing; it must cover whole words. "
                  f"Words there: {', '.join(near) or 'none'}")
    return out


def spoken(rows, fixes=()):
    """[(TEXT, start, end, ends_sentence)] in capitals, without the marks around a word."""
    return [(re.sub(r"^[^\w#@]+|[^\w?!%+]+$", "", t).upper(), s, e, t[-1] in ".?!") for t, s, e in glued(rows, fixes)
            if re.search(r"\w", t)]


def groups(words):
    """Two rows at most: short neighbours share a row ("TO THE"), a sentence end or a pause > 0.35s starts a new group."""
    chunks = []
    for t, s, e, end in words:
        c = chunks[-1] if chunks else None
        if c and not c[3] and s - c[2] < .35 and len(t) <= 3 and len(c[0]) <= 3:
            chunks[-1] = [f"{c[0]} {t}", c[1], e, end]
        else:
            chunks.append([t, s, e, end])
    out = []
    for c in chunks:
        g = out[-1] if out else None
        if g and len(g) < 2 and not g[-1][3] and c[1] - g[-1][2] < .35:
            g.append(c)
        else:
            out.append([c])
    return out


def main():
    global CX, CY, MAXW, BASE
    f = json.loads(Path("film.json").read_text(encoding="utf-8"))
    alone = not any(o["id"] == "m-presenter" for o in f.get("overlays", []))
    if alone:
        CX, CY, MAXW, BASE = 540, 1400, 860, 78
    if f["width"] > f["height"]:
        sys.exit("captions are laid out for 9:16 films only")
    total = round(sum(s[1] * 60 / f["bpm"] * f.get("beats_per_bar", 4) for s in f["scenes"]), 4)
    fx = Path("src/timing/fixes.json")
    words = spoken(json.loads(Path("src/timing/vo-words.json").read_text(encoding="utf-8")),
                   json.loads(fx.read_text(encoding="utf-8")) if fx.exists() else ())
    gs = groups(words)
    font = ImageFont.truetype(str(FONT), 100)
    font.set_variation_by_axes([900])
    fit = lambda t: MAXW / font.getlength(t) * 100
    asc, desc = font.getmetrics()
    base = .54 + (asc - desc) / 200  # baseline inside the row, em

    def outline(t):  # SVG, because a CSS text stroke grows spikes on sharp corners
        w = font.getlength(t) / 100 + .4
        return (f'<svg class="cw" aria-hidden="true" style="width:{w:.3f}em" viewBox="0 0 {w * 100:.1f} 108"><text x="{w * 50:.1f}" '
                f'y="{base * 100:.1f}" text-anchor="middle">{escape(t)}</text></svg>')
    html, js = [], []
    for n, g in enumerate(gs):
        t0 = max(0, g[0][1] - .05)
        t1 = min(gs[n + 1][0][1] - .05 if n + 1 < len(gs) else total, g[-1][2] + .5)
        key = max(range(len(g)), key=lambda i: len(g[i][0]))
        small = [min(BASE, fit(c[0])) for c in g]
        big = [min(BASE * (BIG_KEY if i == key and " " not in c[0] else BIG), fit(c[0])) for i, c in enumerate(g)]

        def pose(on):  # y and scale of every row while row `on` is spoken
            size = [big[i] if i == on else small[i] for i in range(len(g))]
            gap = 10 if len(g) > 1 else 0
            y, out = CY - (sum(s * 1.08 for s in size) + gap) / 2, []
            for i, s in enumerate(size):
                out.append((round(y + s * .54, 1), round(s / big[i], 4)))
                y += s * 1.08 + gap
            return out
        rows = "".join(f'<div class="cr" id="mc{n}-{i}" style="font-size:{big[i]:.1f}px">{outline(c[0])}'
                       f'<span class="cb" id="mc{n}-{i}b" data-layout-allow-overlap>{escape(c[0])}</span></div>'
                       for i, c in enumerate(g))
        html.append(f'<div class="cg" id="mc{n}">{rows}</div>')
        js.append([round(t0, 3), round(t1, 3), [[round(max(t0, c[1] - .03) if i else t0, 3), pose(i)] for i, c in enumerate(g)]])
    doc = f"""<!-- Generated by talking-explainer/scripts/build-captions.py - fix a word in src/timing/fixes.json, never here. -->
<template>
<style>
@font-face {{ font-family: 'Geist'; font-weight: 100 900; src: url('assets/fonts/geist-var.woff2') format('woff2'); }}
#root {{ position: absolute; inset: 0; width: 1080px; height: 1920px; overflow: hidden; }}
.cg {{ position: absolute; left: {CX}px; top: 0; opacity: 0; }}
.cr {{ position: absolute; left: 0; top: 0; font-family: 'Geist', sans-serif; font-weight: 900; line-height: 1; white-space: nowrap; color: #fff; will-change: transform; }}
.cw {{ display: block; height: 1.08em; overflow: visible; }}
.cw text {{ font: 900 100px 'Geist', sans-serif; fill: #fff; stroke: #000; stroke-width: 20px; stroke-linejoin: round; paint-order: stroke fill; }}
.cb {{ position: absolute; inset: 0; padding: .04em .2em; border-radius: .18em; background: {RED}; opacity: 0; }}
</style>
<div id="root" data-composition-id="m-captions" data-width="1080" data-height="1920">
  <div id="m-captions-layer" class="clip" data-start="0" data-duration="{total}" data-track-index="1" style="position:absolute; inset:0;">
{chr(10).join(html)}
  </div>
</div>
<script>
(function () {{
  var G = {json.dumps(js, separators=(",", ":"))};
  var tl = gsap.timeline({{ paused: true }});
  G.forEach(function (g, n) {{
    var last = null;
    tl.set('#mc' + n, {{ opacity: 1 }}, g[0]);
    g[2].forEach(function (step, on) {{
      step[1].forEach(function (p, i) {{
        var id = '#mc' + n + '-' + i, from = last ? last[i] : [p[0], i === on ? p[1] * .6 : p[1]];
        if (!last) gsap.set(id, {{ xPercent: -50, yPercent: -50, y: from[0], scale: from[1] }});
        tl.fromTo(id, {{ y: from[0], scale: from[1] }}, {{ y: p[0], scale: p[1], duration: .17, ease: i === on ? 'back.out(1.6)' : 'power2.out', immediateRender: false }}, step[0]);
        tl.set(id + 'b', {{ opacity: i === on ? 1 : 0 }}, step[0]);
      }});
      last = step[1];
    }});
    tl.set('#mc' + n, {{ opacity: 0 }}, g[1]);
  }});
  window.__timelines = window.__timelines || {{}};
  window.__timelines['m-captions'] = tl;
}})();
</script>
</template>
"""
    Path("compositions/m-captions.html").write_text(doc, encoding="utf-8")
    if not any(o["id"] == "m-captions" for o in f.setdefault("overlays", [])):
        f["overlays"].append({"id": "m-captions", "track": 4, "z": 7})
        Path("film.json").write_text(json.dumps(f, indent=2), encoding="utf-8")
    print(f"compositions/m-captions.html: {len(words)} words in {len(gs)} groups, {'centred' if alone else 'beside the presenter'}")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        rows = [{"words": [{"w": w, "s": s, "e": s + .2} for w, s in
                           ((" 24", 0), ("-7", .2), (" na", .5), (" hardcoded", .8), (" to", 2), (" the", 2.2), (" end.", 2.4), (" Ok", 2.7))]}]
        w = spoken(rows, [{"s": .8, "e": 1.0, "to": "Heartcoded"}])
        assert [x[0] for x in w] == ["24-7", "NA", "HEARTCODED", "TO", "THE", "END", "OK"], w
        assert [[c[0] for c in g] for g in groups(w)] == [["24-7", "NA"], ["HEARTCODED"], ["TO THE", "END"], ["OK"]]
        print("selftest ok")
    else:
        main()
