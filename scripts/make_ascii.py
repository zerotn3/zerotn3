#!/usr/bin/env python3
"""Convert an image into colored ASCII art JSON for the neofetch profile card.

Usage (no global pip install needed):
    uv run --with pillow python3 scripts/make_ascii.py path/to/avatar.png
    # or: python3 scripts/make_ascii.py https://avatars.githubusercontent.com/u/19245852?v=4

Each cell stores [char, "#rrggbb"]. scripts/build_card.py reads assets/avatar.json
using only the Python standard library.
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import urllib.request

from PIL import Image, ImageEnhance, ImageOps

# Sparse to dense ramp — brighter pixels use denser glyphs (dark card background)
RAMP = "  .,:;i1tfLCG08@"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def open_source(src: str) -> Image.Image:
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "profile-card-builder"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return Image.open(io.BytesIO(resp.read())).convert("RGB")
    return Image.open(src).convert("RGB")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate colored ASCII avatar JSON.")
    ap.add_argument("image", help="Local image path or HTTP(S) URL")
    ap.add_argument("--cols", type=int, default=49)
    ap.add_argument("--rows", type=int, default=22)
    ap.add_argument("--out", default=str(ROOT / "assets" / "avatar.json"))
    args = ap.parse_args()

    img = open_source(args.image)
    img = ImageOps.fit(img, (img.width, int(img.width * args.rows / args.cols * 2.24)))
    img = ImageEnhance.Contrast(img).enhance(1.35)
    img = ImageEnhance.Color(img).enhance(1.25)
    img = img.resize((args.cols, args.rows), Image.LANCZOS)
    gray = ImageOps.autocontrast(img.convert("L"), cutoff=2)

    rows = []
    for y in range(args.rows):
        row = []
        for x in range(args.cols):
            lum = gray.getpixel((x, y)) / 255.0
            ch = RAMP[min(int(lum * len(RAMP)), len(RAMP) - 1)]
            r, g, b = img.getpixel((x, y))
            # Mild quantization to merge adjacent same-color characters in SVG
            r, g, b = (min(255, (v // 12) * 12 + 6) for v in (r, g, b))
            row.append([ch, f"#{r:02x}{g:02x}{b:02x}"])
        rows.append(row)

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    print(f"wrote {out_path} ({args.cols}x{args.rows})")


if __name__ == "__main__":
    main()
