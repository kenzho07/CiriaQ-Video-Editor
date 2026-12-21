"""Write a paste-ready Lucide icon sheet (inline SVG, colour = currentColor) for scene workers.

CiriaQ edition: replaces the original Solar sheet. Lucide (https://lucide.dev) is ISC-licensed - NO credit line
is needed in the video description.
usage: <py> <skill>/scripts/lucide-snippets.py <out.html> [--stroke 1.75] [name ...]
  Fetches lucide-static with `npm pack` into a temp dir (no install). No names = the default explainer set.
  Unknown names are listed, never guessed - browse https://lucide.dev/icons for others.
One style (stroke icons). Hero icons: wrap in a tinted chip (`.ap-glass` / accent bg) for the Apple two-tone look.
"""
import argparse, pathlib, re, subprocess, tarfile, tempfile

DEFAULT = ["search", "scan-search", "circle-check", "circle-x", "trending-up", "star", "lock", "lock-open",
           "coffee", "wind", "eye", "message-circle-more", "file-search", "credit-card", "square-plus", "hammer",
           "book-open", "copy", "calendar", "timer", "app-window", "code-xml", "code", "arrow-right",
           "triangle-alert", "store", "users", "cpu", "shield-check", "handshake", "sparkles", "bug"]


def clean(svg, stroke):
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
    svg = re.sub(r'\s(width|height)="24"', "", svg, count=2)
    svg = re.sub(r'stroke-width="[^"]*"', f'stroke-width="{stroke}"', svg, count=1)
    return re.sub(r'class="[^"]*"', 'class="lucide" width="64" height="64" aria-hidden="true"', svg, count=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("names", nargs="*")
    ap.add_argument("--stroke", default="1.75")
    a = ap.parse_args()
    names = a.names or DEFAULT

    tmp = pathlib.Path(tempfile.mkdtemp())
    subprocess.run("npm pack lucide-static", cwd=tmp, shell=True, check=True, capture_output=True)
    tgz = next(tmp.glob("lucide-static-*.tgz"))
    with tarfile.open(tgz) as t:
        t.extractall(tmp, filter="data")
    icons = tmp / "package" / "icons"

    rows, missing = [], []
    for n in names:
        f = icons / f"{n}.svg"
        if not f.exists():
            missing.append(n); continue
        rows.append(f"<!-- {n} -->\n{clean(f.read_text(encoding='utf-8'), a.stroke)}")

    ver = tgz.stem.split("-")[-1]
    head = (f"<!-- Lucide icons (ISC licence - no credit needed), lucide-static {ver}. Copy the <svg> inline; size "
            "with width/height, colour with `color:`. Hero icons sit in a tinted chip. Only these icons in this film. -->\n")
    pathlib.Path(a.out).write_text(head + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{a.out}: {len(rows)} icons (lucide)" + (f"; NOT FOUND: {', '.join(missing)}" if missing else ""))
