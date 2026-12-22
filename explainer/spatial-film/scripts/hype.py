"""HYPE MODE: big cartoon acting for the presenter - one mood word per beat sets the expression, the body move, the comic
effect and the sound together. Imported by build-presenter.py when src/hype.json exists.

src/hype.json (GLOBAL seconds, on the spoken word):  [{"at": 3.7, "mood": "no"}, {"at": 13.6, "mood": "shock", "hold": 1.2}]
  "hold" = how long the expression stays (default per mood); "shake": true also shakes the scene (big hits only, needs scene.py);
  "sfx": "name" or false replaces the mood's sound.
usage (film root): <py> <engine>/scripts/hype.py            writes the sounds + cues into film.json (then build-presenter.py,
                                                             scene.py, assemble.py)
                   <py> <engine>/scripts/hype.py --list | --selftest
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

INK = "#0B1E3F"
# mood: eyes, move, effect, sound, volume, default hold - and when to use it
MOODS = {
    "enter":   ("happy", "slam", "dust", "slam", .36, .8, "first appearance: he drops in from above"),
    "closeup": ("wide", "closeup", "bigburst", "whip", .34, 1.6, "hook question to the viewer: his face fills the screen (empty stage only)"),
    "shock":   ("wide", "jump", "excl", "boing", .3, 1.1, "surprise, 'what if', a big number"),
    "no":      ("concerned", "no", "cross", "buzzer", .12, 1.2, "'hindi', mistakes, myths"),
    "angry":   ("focused", "stomp", "vein", "punch", .24, 1.1, "a problem, 'stop!'"),
    "tired":   ("sleepy", "droop", "zzz", "slide_down", .11, 1.6, "boring, slow, the old way"),
    "think":   ("thinking", "lean", "quest", "hmm", .24, 1.4, "a question, 'paano kung'"),
    "idea":    ("sparkle", "hop", "bulb", "idea", .24, 1.3, "the solution, 'ito ang sikreto'"),
    "flex":    ("focused", "lunge", "speed", "whip", .26, 1.1, "power, speed, 'kaya niya'"),
    "win":     ("sparkle", "spin", "confetti", "tada", .28, 1.5, "done, success, celebration"),
    "wink":    ("wink", "lean", "stars", "sparkle", .3, 1.1, "a secret, a joke, the call to follow"),
    "money":   ("sparkle", "hop", "coins", "kaching", .34, 1.3, "income, savings, price"),
    "scared":  ("concerned", "tremble", "sweat", "tremble", .12, 1.3, "danger, risk, 'ingat'"),
    "point":   ("happy", "lunge", "burst", "bonk", .32, 1.0, "look at this"),
}
# (seconds, x, y, rotation, scaleX, scaleY, ease); "H" = hold until the beat's end
MOVES = {
    "slam": [(0, 0, -1500, -6, .9, 1.15, ""), (.26, 0, 0, 0, .95, 1.08, "power2.in"), (.07, 0, 0, 0, 1.28, .68, "power1.out"),
             (.13, 0, -34, 0, .93, 1.1, "power2.out"), (.12, 0, 0, 0, 1.08, .93, "power2.in"), (.25, 0, 0, 0, 1, 1, "back.out(3)")],
    "jump": [(.09, 0, 0, 0, 1.13, .84, "power2.out"), (.16, 0, -74, 0, .92, 1.12, "power3.out"), (.15, 0, 0, 0, .97, 1.05, "power2.in"),
             (.07, 0, 0, 0, 1.15, .85, "power1.out"), (.3, 0, 0, 0, 1, 1, "back.out(3)")],
    "hop": [(.08, 0, 0, 0, 1.08, .9, "power2.out"), (.13, 0, -46, 4, .95, 1.08, "power3.out"), (.13, 0, 0, 0, 1.08, .92, "power2.in"),
            (.11, 0, -20, -3, .98, 1.04, "power2.out"), (.11, 0, 0, 0, 1.05, .95, "power2.in"), (.22, 0, 0, 0, 1, 1, "back.out(3)")],
    "spin": [(.1, 0, 0, 0, 1.12, .84, "power2.out"), (.12, 0, -56, 0, .05, 1.1, "power2.out"), (.08, 0, -78, 0, -1, 1.1, "none"),
             (.08, 0, -78, 0, .05, 1.1, "none"), (.1, 0, -40, 0, 1, 1.06, "none"), (.12, 0, 0, 0, 1, 1, "power2.in"),
             (.07, 0, 0, 0, 1.16, .84, "power1.out"), (.3, 0, 0, 0, 1, 1, "back.out(3)")],
    "no": [(.09, -20, 0, -5, 1, 1, "sine.inOut")] + [(.11, s * 20, 0, s * 5, 1, 1, "sine.inOut") for s in (1, -1, 1, -1)] + [(.16, 0, 0, 0, 1, 1, "back.out(2)")],
    "stomp": [(.12, 0, -30, -3, .96, 1.06, "power2.out"), (.08, 0, 0, 0, 1.16, .82, "power3.in"), (.2, 0, 0, 0, 1, 1, "back.out(3)"),
              (.1, 0, -20, 3, .97, 1.05, "power2.out"), (.08, 0, 0, 0, 1.12, .87, "power3.in"), (.22, 0, 0, 0, 1, 1, "back.out(3)")],
    "droop": [(.55, 6, 0, 5, 1.05, .9, "power2.inOut"), ("H", 6, 0, 7, 1.06, .885, "sine.inOut"), (.28, 0, 0, 0, 1, 1, "back.out(2)")],
    "lean": [(.26, -8, 0, -8, 1, 1, "back.out(2.4)"), ("H", -10, 0, -9, 1, 1.01, "sine.inOut"), (.28, 0, 0, 0, 1, 1, "back.out(2)")],
    "lunge": [(.13, -26, 0, -7, .95, 1.03, "power2.out"), (.1, 44, 0, 9, 1.12, .95, "power4.in"), ("H", 38, 0, 6, 1.05, .98, "sine.out"),
              (.28, 0, 0, 0, 1, 1, "back.out(2)")],
    "tremble": [(.045, s * 7, 0, s * 1.2, 1.01, .98, "none") for s in (1, -1) * 11] + [(.15, 0, 0, 0, 1, 1, "power2.out")],
    "closeup": [(.12, 0, 0, 0, 1.1, .88, "power2.out"), (.2, 270, 350, 0, 2.3, 2.3, "back.out(1.5)"), ("H", 270, 366, 1.5, 2.4, 2.4, "sine.inOut"),
                (.2, 0, 0, 0, .95, 1.06, "power3.in"), (.07, 0, 0, 0, 1.18, .82, "power1.out"), (.3, 0, 0, 0, 1, 1, "back.out(3)")],
}
SHAKES = {"slam", "stomp"}


def text(t, fill, size):
    return (f'<text x="0" y="0" text-anchor="middle" dominant-baseline="central" font-family="Geist" font-weight="900" font-size="{size}" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{size * .12:.0f}" stroke-linejoin="round" paint-order="stroke fill">{t}</text>')


STAR = "M0-34 L8-9 34 0 8 9 0 34-8 9-34 0-8-9Z"
SHAPE = f'stroke="{INK}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"'


def fx(kind):
    """(behind?, [(svg, x, y, [(sec, dx, dy, rot, scale, opacity, ease), ...]), ...]); x, y from the feet, head centre at y -470."""
    pop = lambda life=.9, dy=-18: [(0, 0, 14, -16, .2, 1, ""), (.2, 0, 0, 6, 1.18, 1, "back.out(2.5)"), (.12, 0, 0, 0, 1, 1, "power1.out"),
                                   (life, 0, dy, 0, 1, 1, "sine.inOut"), (.18, 0, dy - 16, 0, .5, 0, "power2.in")]
    if kind == "burst":
        lines = "".join(f'<path d="M{math.cos(a) * r0:.0f} {math.sin(a) * r0:.0f}L{math.cos(a) * r1:.0f} {math.sin(a) * r1:.0f}" stroke="#FFC400" stroke-width="13" stroke-linecap="round"/>'
                        for i in range(14) for a in [i * math.tau / 14] for r0, r1 in [(135, 205 if i % 2 else 175)])
        return True, [(lines, 0, -470, [(0, 0, 0, -8, .45, 1, ""), (.22, 0, 0, 0, 1.08, 1, "power3.out"), (.3, 0, 0, 5, 1.2, 0, "power2.in")])]
    if kind == "bigburst":  # behind the enlarged head of a close-up
        lines = "".join(f'<path d="M{math.cos(a) * 300:.0f} {math.sin(a) * 300:.0f}L{math.cos(a) * r1:.0f} {math.sin(a) * r1:.0f}" stroke="#FFC400" stroke-width="22" stroke-linecap="round"/>'
                        for i in range(18) for a in [i * math.tau / 18] for r1 in [400 if i % 2 else 350])
        return True, [(lines, 270, -770, [(0, 0, 0, 0, .3, 0, ""), (.2, 0, 0, 0, .3, 0, "none"), (.2, 0, 0, 0, 1, 1, "back.out(2)"), (.9, 0, 0, 14, 1.04, 1, "none"), (.25, 0, 0, 18, .8, 0, "power2.in")])]
    if kind == "dust":
        c = lambda s: f'<g fill="#fff" {SHAPE}><circle r="26"/><circle cx="{s * 34}" cy="6" r="18"/><circle cx="{s * 58}" cy="12" r="11"/></g>'
        return True, [(c(s), s * 60, -22, [(0, 0, 0, 0, .2, 0, ""), (.24, 0, 0, 0, .2, 0, "none"), (.01, 0, 0, 0, .3, 1, "none"), (.3, s * 80, -14, 0, 1.15, 1, "power3.out"), (.25, s * 100, -30, 0, .7, 0, "power1.in")]) for s in (-1, 1)]
    if kind == "speed":
        return True, [(f'<path d="M0 0H-{l}" stroke="#0071E3" stroke-width="{w}" stroke-linecap="round"/>', -70, y,
                       [(0, 120, 0, 0, 1, 0, ""), (.13, 90, 0, 0, 1, 0, "none"), (.12, 10, 0, 0, 1, 1, "power3.out"), (.35, -60, 0, 0, 1, 0, "power2.in")])
                      for y, l, w in ((-430, 100, 10), (-350, 150, 14), (-262, 110, 9), (-170, 140, 12), (-90, 90, 9))]
    if kind == "excl":
        return False, [(text("!", "#FF3B30", 170), 150, -520, pop()), (text("!", "#FFC400", 110), 226, -474, pop(.8))]
    if kind == "quest":
        return False, [(text("?", "#2D8CFF", 160), 158, -520, pop(1.0, -26)), (text("?", "#FFC400", 96), 236, -466, pop(.9, -34)), (text("?", "#fff", 74), -140, -540, pop(.8, -30))]
    if kind == "cross":
        x = f'<path d="M-44-44 44 44M44-44-44 44" stroke="{INK}" stroke-width="46" stroke-linecap="round"/><path d="M-44-44 44 44M44-44-44 44" stroke="#FF3B30" stroke-width="28" stroke-linecap="round"/>'
        return False, [(x, 178, -500, pop(.75, 0))]
    if kind == "vein":
        v = f'<path d="M-12-44Q-10-12-44-12M12-44Q10-12 44-12M-12 44Q-10 12-44 12M12 44Q10 12 44 12" fill="none" stroke="#FF3B30" stroke-width="13" stroke-linecap="round"/>'
        beat = [(0, 0, 0, 0, .2, 1, "")] + [(.12, 0, 0, 0, s, 1, "sine.inOut") for s in (1.2, .9, 1.15, .9, 1.1, .95)] + [(.2, 0, 0, 0, .4, 0, "power2.in")]
        return False, [(v, 104, -548, beat)]
    if kind == "zzz":
        return False, [(text("Z", "#8AB8FF", s), x, y, [(0, 0, 0, -10, .2, 0, ""), (.01 + d, 0, 0, -10, .2, 0, "none"), (.25, 8, -14, 8, 1, 1, "back.out(2)"), (.8, 30, -60, -6, 1.1, 1, "sine.inOut"), (.25, 40, -84, 6, 1, 0, "power1.in")])
                       for x, y, s, d in ((104, -486, 60, .3), (168, -552, 80, .55), (250, -634, 100, .8))]
    if kind == "bulb":
        b = (f'<g {SHAPE}><path d="M-20 34C-20 14-44 6-44-24A44 44 0 0 1 44-24C44 6 20 14 20 34Z" fill="#FFD60A"/><path d="M-18 34H18V50H-18Z" fill="#D9DEE8"/></g><path d="M-14-20 0-8 14-20" fill="none" {SHAPE}/>'
             + "".join(f'<path d="M{math.cos(a) * 64:.0f} {math.sin(a) * 64 - 16:.0f}L{math.cos(a) * 86:.0f} {math.sin(a) * 86 - 16:.0f}" stroke="#FFC400" stroke-width="9" stroke-linecap="round"/>' for a in [math.pi + i * math.pi / 6 for i in range(7)]))
        return False, [(b, 164, -520, pop(1.0, -14))]
    if kind == "stars":
        return False, [(f'<path d="{STAR}" fill="#FFD60A" {SHAPE} transform="scale({s})"/>', x, y,
                        [(0, 0, 0, -60, 0, 1, ""), (.01 + d, 0, 0, -60, 0, 1, "none"), (.22, 0, 0, 10, 1.2, 1, "back.out(3)"), (.5, 0, -10, 40, .9, 1, "sine.inOut"), (.2, 0, -10, 90, 0, 1, "power2.in")])
                       for x, y, s, d in ((138, -516, 1.5, .1), (206, -440, 1, .22), (-134, -540, 1.1, .3))]
    if kind == "sweat":
        d = f'<path d="M0-26C16-4 18 6 18 12A18 18 0 0 1-18 12C-18 6-16-4 0-26Z" fill="#6EC6FF" {SHAPE}/>'
        return False, [(d, x, -540, [(0, 0, 0, r, .2, 0, ""), (.01 + w, 0, 0, r, .2, 0, "none"), (.12, dx * .4, -14, r, 1, 1, "power2.out"), (.4, dx, 70, r, 1, 1, "power1.in"), (.12, dx, 86, r, .5, 0, "none")])
                       for x, dx, r, w in ((-92, -44, 24, 0), (96, 46, -24, .15), (-84, -58, 34, .45), (90, 60, -34, .6))]
    if kind == "coins":
        c = f'<circle r="34" fill="#FFC400" {SHAPE}/>' + text("₱", "#fff", 40)
        return False, [(c, 60 + i * 26, -420, [(0, 0, 0, 0, .3, 0, ""), (.01 + i * .06, 0, 0, 0, .3, 0, "none"), (.3, 50 + i * 14, -170 + (i % 3) * 34, 160, 1, 1, "power2.out"), (.45, 90 + i * 26, 150, 330, 1, 1, "power2.in"), (.1, 92 + i * 26, 170, 350, .6, 0, "none")]) for i in range(6)]
    if kind == "confetti":
        out, col = [], ("#FF3B30", "#FFC400", "#2D8CFF", "#34C759", "#AF52DE", "#FF9500")
        for i in range(44):  # two cannons at the bottom corners, over the whole frame
            side = -1 if i % 2 else 1
            r1, r2 = (i * 37 % 100) / 100, (i * 61 % 100) / 100
            dx, up = (230 + 620 * r1) * side, -(760 + 760 * r2)
            shape = f'<rect x="-13" y="-8" width="26" height="16" rx="3" fill="{col[i % 6]}" stroke="{INK}" stroke-width="3"/>' if i % 3 else f'<circle r="10" fill="{col[i % 6]}" stroke="{INK}" stroke-width="3"/>'
            out.append((shape, -250 if side > 0 else 790, -120, [(0, 0, 0, 0, .6, 0, ""), (.12 + .1 * r2, 0, 0, 0, .6, 0, "none"), (.55, dx * .72, up, 300 * r1, 1.2, 1, "power3.out"), (1.0, dx, up + 640, 900 * r1 + 200, 1, 1, "power1.in"), (.25, dx, up + 800, 1000 * r1 + 200, 1, 0, "none")]))
        return False, out
    raise SystemExit(f"unknown effect {kind}")


def trim(frames, room):
    """Cut an effect that would still be on screen when the next beat starts, with a quick fade."""
    out, t = [], 0
    for k in frames:
        if t + k[0] > room - .12:
            last = out[-1]
            return out + [(.1, last[1], last[2], last[3], last[4], 0, "none")]
        out.append(k)
        t += k[0]
    return out


def load(total):
    beats = json.loads(Path("src/hype.json").read_text(encoding="utf-8"))
    end = 0
    for b in beats:
        if b.get("mood") not in MOODS:
            raise SystemExit(f"hype.json: unknown mood {b.get('mood')!r} - pick from {', '.join(MOODS)}")
        b["hold"] = b.get("hold", MOODS[b["mood"]][5])
        b["len"] = round(sum(b["hold"] if k[0] == "H" else k[0] for k in MOVES[MOODS[b["mood"]][1]]), 3)
        if b["at"] < end - 1e-6:
            raise SystemExit(f"hype.json: the {b['mood']} at {b['at']} starts before the last move ends ({end:.2f})")
        if b["at"] + b["len"] > total:
            raise SystemExit(f"hype.json: the {b['mood']} at {b['at']} runs past the film's end")
        end = b["at"] + b["len"]
    return beats


def build(P, total, geo, eyes, scale, pose_at, swaps):
    """(html behind the body, eye patches, html in front, timeline lines) for build-presenter.py."""
    behind, front, js, eye_html = [], [], [], []
    beats = load(total)
    js.append("function hk(id, a, f) { var t = a, p = { x: 0, y: 0, rotation: 0, scaleX: 1, scaleY: 1 }; f.forEach(function (k, i) { var v = { x: k[1], y: k[2], rotation: k[3], scaleX: k[4], scaleY: k[5] };"
              " if (!k[0]) { tl.set(id, v, t); } else { tl.fromTo(id, p, Object.assign({ duration: k[0], ease: k[6], immediateRender: false, force3D: true }, v), t); t += k[0]; } p = v; }); }")
    js.append("function hf(id, a, f) { var t = a, p = null; gsap.set(id, { opacity: 0, scale: .01 }); f.forEach(function (k) { var v = { x: k[1], y: k[2], rotation: k[3], scale: Math.max(.01, k[4]), opacity: k[5] };"
              " if (!k[0]) { tl.set(id, v, t); } else { tl.fromTo(id, p, Object.assign({ duration: k[0], ease: k[6], immediateRender: false, force3D: true }, v), t); t += k[0]; } p = v; }); tl.set(id, { opacity: 0 }, t); }")
    used, n = set(), 0
    for i, b in enumerate(beats):
        emo, move, effect = MOODS[b["mood"]][:3]
        room = (beats[i + 1]["at"] if i + 1 < len(beats) else total) - b["at"]
        away = {"closeup": (.1, b["len"] - .37), "slam": (0, .24)}.get(move)  # no ground shadow while he is off the ground
        if away:
            js.append(f"tl.set(q('shadow'), {{ opacity: 0 }}, {b['at'] + away[0]:.3f}); tl.set(q('shadow'), {{ opacity: 1 }}, {b['at'] + away[1]:.3f});")
        keys = [[b["hold"] if k[0] == "H" else k[0], *k[1:]] for k in MOVES[move]]
        js.append(f"hk(q('act'), {b['at']}, {json.dumps(keys)});")
        back, parts = fx(effect)
        for svg, x, y, frames in parts:
            (behind if back else front).append(f'        <svg id="{P}-h{n}" class="{P}-h" style="left:{x}px; top:{y}px;" width="1" height="1" aria-hidden="true">{svg}</svg>')
            js.append(f"hf(q('h{n}'), {b['at']}, {json.dumps(trim(frames, room))});")
            n += 1
        a, z = b["at"], min(total, b["at"] + max(b["hold"], b["len"] - .2))
        cuts = [a] + [t for t in swaps if a < t < z] + [z]
        for t0, t1 in zip(cuts, cuts[1:]):
            pose = pose_at(t0 + 1e-6)
            if pose in eyes:
                used.add((pose, emo))
                js.append(f"tl.set(q('e-{pose}-{emo}'), {{ opacity: 1 }}, {t0:.3f}); tl.set(q('e-{pose}-{emo}'), {{ opacity: 0 }}, {t1:.3f});")
    for pose, emo in sorted(used):
        e, g = eyes[pose], geo[pose]
        eye_html.append(f'          <img id="{P}-e-{pose}-{emo}" class="{P}-p" src="assets/mascot/eyes/{pose}/{emo}.png" alt="" style="width:{e["w"] * scale:.1f}px; height:{e["h"] * scale:.1f}px; '
                        f'left:{(e["x"] - g["ax"]) * scale:.1f}px; top:{(e["y"] - g["h"]) * scale:.1f}px;">')
    return behind, eye_html, front, js


def shake_times(beats):
    """Seconds at which the scene shakes: heavy landings, or any beat with "shake": true."""
    out = []
    for b in beats:
        move = MOODS[b["mood"]][1]
        if b.get("shake", move in SHAKES):
            hit = {"slam": .26, "stomp": .2, "jump": .4, "spin": .6, "lunge": .23}.get(move, 0)
            out.append(round(b["at"] + hit, 3))
    return out


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from film import load as film
    f = film()
    beats = load(f["total"])
    spec = importlib.util.spec_from_file_location("sfx", Path(__file__).resolve().parents[3] / "scripts/sfx.py")
    sfx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sfx)
    raw = json.loads(Path("film.json").read_text(encoding="utf-8"))
    raw["cues"] = [c for c in raw.get("cues", []) if not c[2].startswith("hype-")]  # a re-run replaces its own cues
    Path("assets/audio/sfx").mkdir(parents=True, exist_ok=True)
    for b in beats:
        name = b.get("sfx", MOODS[b["mood"]][3])
        if not name:
            continue
        if name not in sfx.EFFECTS:
            sys.exit(f"hype.json: no sound {name!r} (python scripts/sfx.py --list)")
        sfx.write_wav(f"assets/audio/sfx/{name}.wav", sfx.EFFECTS[name]())
        raw["sfx"][f"hype-{name}"] = [f"{name}.wav", MOODS[b["mood"]][4]]
        s = [s for s in f["scene_list"] if s["start"] <= b["at"] + 1e-6][-1]
        raw["cues"].append([s["id"], round(b["at"] - s["start"], 3), f"hype-{name}", MOODS[b["mood"]][4]])
    Path("film.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    gap = max(b["at"] - a["at"] for a, b in zip(beats, beats[1:])) if len(beats) > 1 else 0
    print(f"{len(beats)} hype beats, longest gap {gap:.1f}s, {len({b['mood'] for b in beats})} moods; scene shakes at {shake_times(beats)}")


if __name__ == "__main__":
    if "--list" in sys.argv:
        for k, v in MOODS.items():
            print(f"{k:8} {v[6]}")
    elif "--selftest" in sys.argv:
        for k, v in MOODS.items():
            last = MOVES[v[1]][-1]
            assert last[1:6] == (0, 0, 0, 1, 1), f"{k}: the move must end at rest"
            assert all(len(f) == 7 for _, _, _, fr in fx(v[2])[1] for f in fr), k
        assert trim([(0, 1, 0, 0, 1, 1, ""), (.2, 2, 0, 0, 1, 1, "x"), (.9, 3, 0, 0, 1, 1, "x")], .5)[-1][:2] == (.1, 2)
        assert shake_times([{"at": 1, "mood": "enter"}, {"at": 5, "mood": "no"}]) == [1.26]
        print("selftest ok")
    else:
        main()
