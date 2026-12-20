"""Finish a thumbnail: crop/scale the generated image to the target size and set the title text
ourselves (exact spelling in every language, brand colours), instead of trusting model-rendered text.

  compose(base_png, out_png, text="WHY IS THE SKY BLUE?", size=(1280, 720), accent="#FF9F1C")
Layout: image fills the frame; a navy gradient on the text side; 2-5 word title, max 2 lines,
heavy weight, amber highlight bar. Readable at 160 px wide (the size YouTube shows on phones).
"""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

NAVY = (15, 23, 38)
INK = (244, 241, 234)
FONT_CANDIDATES = ["Inter-ExtraBold.ttf", "Inter-Bold.ttf", "AtkinsonHyperlegible-Bold.ttf", "arialbd.ttf",
                   "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]


def _font(size: int, font_dir: Path | None = None):
    dirs = [font_dir] if font_dir else []
    dirs += [Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/dejavu"),
             Path("/usr/share/fonts/truetype/liberation")]
    for name in FONT_CANDIDATES:
        for d in dirs:
            if d and (d / name).exists():
                return ImageFont.truetype(str(d / name), size)
    return ImageFont.load_default(size)


def _hex(c: str):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def compose(base: Path, out: Path, text: str | None, size=(1280, 720), accent="#FF9F1C",
            side: str = "left", font_dir: Path | None = None) -> Path:
    img = ImageOps.fit(Image.open(base).convert("RGB"), size, Image.LANCZOS)
    w, h = size
    if text:
        # gradient on the text side so white text always reads
        grad = Image.new("L", (w, 1))
        for x in range(w):
            f = (1 - x / (w * 0.62)) if side == "left" else ((x - w * 0.38) / (w * 0.62))
            grad.putpixel((x, 0), int(255 * max(0.0, min(1.0, f)) * 0.85))
        mask = grad.resize((w, h))
        img = Image.composite(Image.new("RGB", size, NAVY), img, mask)
        d = ImageDraw.Draw(img)
        words = text.upper().strip()
        size_px = int(h * 0.16)
        cols = 14
        while len(textwrap.wrap(words, cols)) > 2:      # widen instead of cutting words ("...VENCE A LA" lost
            cols += 2                                   # "DENSIDAD", 2026-12-19); the font shrinks to fit below
        lines = textwrap.wrap(words, cols)
        font = _font(size_px, font_dir)
        while max(d.textlength(l, font=font) for l in lines) > w * 0.52 and size_px > 30:
            size_px -= 4
            font = _font(size_px, font_dir)
        x0 = int(w * 0.06) if side == "left" else int(w * 0.94 - max(d.textlength(l, font=font) for l in lines))
        y = int(h * 0.5 - len(lines) * size_px * 0.6)
        for i, line in enumerate(lines):
            if i == len(lines) - 1:                              # highlight bar under the last line
                tw = d.textlength(line, font=font)
                d.rectangle([x0 - 8, y + size_px * 0.62, x0 + tw + 8, y + size_px * 1.12], fill=_hex(accent))
            d.text((x0 + 3, y + 3), line, font=font, fill=(0, 0, 0))
            d.text((x0, y), line, font=font, fill=INK)
            y += int(size_px * 1.15)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out
