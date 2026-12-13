"""Turn a photo into data/portrait.txt (ASCII art used in the "whoami" panel).

Run locally once, commit the text file:
    pip install pillow
    python scripts/make_portrait.py path/to/photo.jpg [--cols 120] [--invert]

The daily workflow only reads portrait.txt, so it never needs Pillow.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
RAMP = " .'`^,:;-~=+*cxoO%#@"  # sparse -> dense; bright pixels get dense glyphs (drawn light-on-dark)
CHAR_ASPECT = 0.55             # monospace glyph width / line height


def portrait(path, cols, invert, gamma, blur):
    img = Image.open(path).convert("L")
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))  # tames halftone / screentone noise
    img = ImageOps.autocontrast(img, cutoff=2)
    if invert:
        img = ImageOps.invert(img)
    img = img.point(lambda v: 255 * (v / 255) ** gamma)
    rows = max(1, round(cols * img.height / img.width * CHAR_ASPECT))
    img = img.resize((cols, rows), Image.LANCZOS)
    px = img.load()
    last = len(RAMP) - 1
    lines = []
    for y in range(rows):
        lines.append("".join(RAMP[round(px[x, y] / 255 * last)] for x in range(cols)).rstrip())
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--cols", type=int, default=120)
    ap.add_argument("--invert", action="store_true", help="swap light and dark")
    ap.add_argument("--gamma", type=float, default=0.8, help="<1 brightens, >1 darkens")
    ap.add_argument("--blur", type=float, default=0.4)
    a = ap.parse_args()
    out = ROOT / "data" / "portrait.txt"
    out.write_text(portrait(a.photo, a.cols, a.invert, a.gamma, a.blur))
    print(f"wrote {out}")
