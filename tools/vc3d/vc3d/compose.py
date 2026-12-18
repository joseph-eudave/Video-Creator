"""Side-by-side comparison pictures (Pillow only, no Blender)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = (24, 26, 31)
FG = (235, 238, 244)
MUTED = (150, 158, 172)
REF_COL = (255, 120, 90)
MODEL_COL = (90, 200, 255)


FONTS = ["/usr/share/fonts/opentype/inter/Inter-Regular.otf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
         "/System/Library/Fonts/Supplemental/Arial.ttf"]


def _font(size):
    """A real font with accents (names like Günther), else Pillow's built-in one."""
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # old Pillow
        return ImageFont.load_default()


def crop_to_mask(img: Image.Image, mask: np.ndarray, pad: int = 6) -> Image.Image:
    rows = np.where(mask.any(1))[0]
    cols = np.where(mask.any(0))[0]
    box = (max(0, cols.min() - pad), max(0, rows.min() - pad),
           min(img.width, cols.max() + pad + 1), min(img.height, rows.max() + pad + 1))
    return img.crop(box)


def crop_to_anchors(img: Image.Image, anchors_json: str | Path, pad: float = 0.01) -> Image.Image:
    a = json.loads(Path(anchors_json).read_text())
    l = min(v["left"] for v in a.values()) - pad
    r = max(v["right"] for v in a.values()) + pad
    t = min(v["top"] for v in a.values()) - pad
    b = max(v["bottom"] for v in a.values()) + pad
    W, H = img.size
    return img.crop((int(max(0, l) * W), int(max(0, t) * H), int(min(1, r) * W), int(min(1, b) * H)))


def fit_height(img: Image.Image, h: int) -> Image.Image:
    return img.resize((max(1, round(img.width * h / img.height)), h), Image.LANCZOS)


def fill_rows(mask: np.ndarray) -> np.ndarray:
    """Fill each row between its leftmost and rightmost pixel (closes see-through mesh)."""
    out = np.zeros_like(mask)
    for r in np.where(mask.any(1))[0]:
        c = np.where(mask[r])[0]
        out[r, c.min():c.max() + 1] = True
    return out


def mask_image(mask: np.ndarray) -> Image.Image:
    return Image.fromarray((mask * 255).astype(np.uint8))


def overlay(ref_mask: np.ndarray, model_mask: np.ndarray, h: int) -> Image.Image:
    """Both silhouettes at the same height, bottoms and centres aligned.
    Reference only = orange, model only = blue, both = light grey."""
    def norm(m):
        m = fill_rows(m)
        im = crop_to_mask(mask_image(m), m, pad=0)
        return np.asarray(fit_height(im, h)) > 127
    r, m = norm(ref_mask), norm(model_mask)
    w = max(r.shape[1], m.shape[1]) + 20
    canvas = np.zeros((h, w, 3), np.uint8)
    canvas[:] = BG

    def place(a):
        out = np.zeros((h, w), bool)
        x0 = (w - a.shape[1]) // 2
        out[:, x0:x0 + a.shape[1]] = a
        return out
    r, m = place(r), place(m)
    canvas[r & ~m] = REF_COL
    canvas[m & ~r] = MODEL_COL
    canvas[r & m] = (205, 210, 218)
    return Image.fromarray(canvas)


def side_by_side(panels: list[tuple[str, Image.Image]], title: str, notes: list[str],
                 out: str | Path, h: int = 900) -> Path:
    """Panels with captions, a title on top and a few note lines under them."""
    font_t, font_c, font_n = _font(34), _font(24), _font(22)
    imgs = [(cap, fit_height(im.convert("RGB"), h)) for cap, im in panels]
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    slots = [max(im.width, int(probe.textlength(cap, font=font_c)) + 10) for cap, im in imgs]
    gap, margin = 30, 40
    row_w = sum(slots) + gap * (len(slots) - 1)
    text_w = [probe.textlength(title, font=font_t)] + [probe.textlength(n, font=font_n) for n in notes]
    W = max(row_w + 2 * margin, 1100, int(max(text_w)) + 2 * margin)
    H = margin + 50 + h + 50 + 32 * len(notes) + margin
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    d.text((margin, margin), title, font=font_t, fill=FG)
    x = (W - row_w) // 2
    y = margin + 50
    for (cap, im), slot in zip(imgs, slots):
        canvas.paste(im, (x + (slot - im.width) // 2, y))
        cw = d.textlength(cap, font=font_c)
        d.text((x + (slot - cw) / 2, y + h + 10), cap, font=font_c, fill=MUTED)
        x += slot + gap
    ny = y + h + 50
    for line in notes:
        d.text((margin, ny), line, font=font_n, fill=FG)
        ny += 32
    out = Path(out)
    canvas.save(out)
    return out


def labelled(img_path: str | Path, anchors_json: str | Path, out: str | Path) -> Path:
    """Leader-line labels for every part, from a render's anchors file.

    Each part's dot sits on a point of it the camera can see (``px``/``py`` from the
    render; bbox edge as a fallback). Labels go in two columns, left and right of the
    object, spread out so they never overlap and never leave the picture.
    """
    img = Image.open(img_path).convert("RGBA")
    W, H = img.size
    anchors = json.loads(Path(anchors_json).read_text())
    font = _font(int(min(W, H) * 0.028))
    probe = ImageDraw.Draw(img)
    th = probe.textbbox((0, 0), "Hg", font=font)[3]
    gap = th * 1.55
    pad = int(W * 0.03)
    items = []
    for part, a in anchors.items():
        if "px" not in a or not a.get("visible", True):
            continue  # nothing of this part shows in the picture: no label pointing at nothing
        x = a.get("px", (a["left"] + a["right"]) / 2) * W
        y = a.get("py", a["y"]) * H
        text = a.get("label", part)
        tw = probe.textlength(text, font=font)
        items.append({"x": x, "y": y, "text": text, "tw": tw})
    # Side: by where the dot is, then balance the two columns.
    items.sort(key=lambda it: it["x"])
    half = (len(items) + 1) // 2
    for i, it in enumerate(items):
        it["right"] = i >= half
    if not items:
        img.convert("RGB").save(out)
        return Path(out)
    obj_l = max(min(a["left"] for a in anchors.values()), 0) * W
    obj_r = min(max(a["right"] for a in anchors.values()), 1) * W
    for right in (False, True):
        col = sorted([it for it in items if it["right"] == right], key=lambda it: it["y"])
        if not col:
            continue
        wmax = max(it["tw"] for it in col)
        if right:
            tx = min(max(obj_r + pad, W * 0.62), W - pad - wmax)
        else:
            tx = max(min(obj_l - pad - wmax, W * 0.38 - wmax), pad)
        # Spread vertically: keep order, push apart to `gap`, then fit inside the picture.
        ys = [it["y"] for it in col]
        for i in range(1, len(ys)):
            ys[i] = max(ys[i], ys[i - 1] + gap)
        over = ys[-1] - (H - pad - th)
        if over > 0:
            ys = [y - over for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                ys[i] = min(ys[i], ys[i + 1] - gap)
        shift = (pad + th) - ys[0]
        if shift > 0:
            ys = [y + shift for y in ys]
        for it, y in zip(col, ys):
            it["ty"], it["tx"] = y, tx
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    line = (150, 170, 200, 255)
    for it in items:
        tx, ty, tw = it["tx"], it["ty"], it["tw"]
        end_x = tx - 10 if it["right"] else tx + tw + 10
        box = [tx - 10, ty - th * 0.75, tx + tw + 10, ty + th * 0.75]
        d.rounded_rectangle(box, radius=int(th * 0.4), fill=(14, 17, 24, 170))
        d.line([(it["x"], it["y"]), (end_x, ty)], fill=line, width=3)
        d.ellipse([it["x"] - 6, it["y"] - 6, it["x"] + 6, it["y"] + 6], fill=line,
                  outline=(14, 17, 24, 255), width=2)
        d.text((tx, ty), it["text"], font=font, fill=(235, 240, 248, 255), anchor="lm")
    Image.alpha_composite(img, layer).convert("RGB").save(out)
    return Path(out)
