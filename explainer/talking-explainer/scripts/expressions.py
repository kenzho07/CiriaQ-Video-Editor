"""Turn the mascot's emotion faces into eye + brow patches for every pose, so HYPE MODE can change its expression while the
lip sync keeps running underneath (blinks work the same way).

usage: <py> <skill>/scripts/expressions.py <mascot_dir>      (needs blink-fit.json + faces/<emotion>.png)
Writes eyes/<pose>/<emotion>.png + eyes-fit.json + _eyes-review.png (LOOK at it). Run once per character.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EMO = ["concerned", "focused", "happy", "sleepy", "sparkle", "thinking", "wide", "wink"]
TOP, BOT, L, R = .28, .565, .10, .92  # brows + glasses, as fractions of the neutral face
FIT_TOP, FIT_L = .36, .08              # blink-fit.py --band 0.36,0.57 measured its x, y from here


def hair(im):
    """(left, top) of the dark hair: the faces are cropped differently, the hair is always the same."""
    a = np.asarray(im).astype(int)
    m = (a[..., 3] > 200) & (a[..., :3].max(-1) < 75)
    m[int(im.height * .28):] = False
    ys, xs = np.nonzero(m)
    return int(np.percentile(xs, .5)), int(np.percentile(ys, .5))


def main(D):
    fit = json.loads((D / "blink-fit.json").read_text(encoding="utf-8"))
    neutral = Image.open(D / "faces/neutral.png").convert("RGBA")
    W, H = neutral.size
    x0, y0, x1, y1 = int(W * L), int(H * TOP), int(W * R), int(H * BOT)
    nx, ny = hair(neutral)
    faces = {}
    for e in EMO:
        p = D / f"faces/{e}.png"
        if p.exists():
            im = Image.open(p).convert("RGBA")
            ex, ey = hair(im)
            faces[e] = im.crop((x0 + ex - nx, y0 + ey - ny, x1 + ex - nx, y1 + ey - ny))
    h, w = y1 - y0, x1 - x0
    f = int(h * .13)
    ramp = np.linspace(0, 1, f)
    m = np.ones((h, w))
    m[:f] *= ramp[:, None]; m[-f:] *= ramp[::-1, None]; m[:, :f] *= ramp[None]; m[:, -f:] *= ramp[None, ::-1]
    out, tiles = {}, []
    for pose, r in fit.items():
        if not r.get("blink"):
            continue
        s = r["scale"]
        px, py = round(r["x"] + (x0 - int(W * FIT_L)) * s), round(r["y"] + (y0 - int(H * FIT_TOP)) * s)
        size = (round(w * s), round(h * s))
        body = Image.open(D / f"poses/{pose}.png").convert("RGBA")
        under = np.asarray(body.crop((px, py, px + size[0], py + size[1])))[..., 3]
        (D / f"eyes/{pose}").mkdir(parents=True, exist_ok=True)
        for e, im in faces.items():
            a = np.asarray(im).astype(np.float32).copy()
            a[..., 3] *= m
            p = np.asarray(Image.fromarray(a.astype(np.uint8), "RGBA").resize(size, Image.LANCZOS)).copy()
            p[..., 3] = np.minimum(p[..., 3], under)  # never outside the head
            patch = Image.fromarray(p, "RGBA")
            patch.save(D / f"eyes/{pose}/{e}.png", optimize=True)
            t = body.copy(); t.alpha_composite(patch, (px, py))
            c = r["x"] + (x1 - x0) * s / 2
            t = t.crop((int(c - 260), 0, int(c + 260), 560)); t.thumbnail((190, 205))
            bg = Image.new("RGB", (190, 205), "white"); bg.paste(t, (0, 0), t); tiles.append(bg)
        out[pose] = {"x": px, "y": py, "w": size[0], "h": size[1]}
    (D / "eyes-fit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    n = len(faces)
    sheet = Image.new("RGB", (190 * n, 205 * len(out)))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i % n * 190, i // n * 205))
    sheet.save(D / "_eyes-review.png")
    print(f"{len(out)} poses x {n} emotions ({', '.join(faces)}) -> {D / '_eyes-review.png'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
