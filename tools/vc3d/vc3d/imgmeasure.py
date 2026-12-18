"""Measure sizes on a reference photo, scaled by one cited dimension.

Works on photos of an object on a plain light background, seen straight from the
side (an "elevation"). The silhouette's width is read row by row and scaled so the
object's full height equals a cited fact (for example the spec sheet's length).
The result is a width profile: (height above the object's base in mm, width in mm).

Use it for sizes no spec sheet gives (where a band sits, how much a handle
tapers). Record each number you use as a ``measured_from_image`` fact, with the
method string this module returns, so anyone can repeat the measurement.

Perspective, lens distortion and a tilted object all add error, so treat these
facts as medium confidence at best and compare against stated facts where both
exist (the report does this automatically).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image


@dataclass
class Profile:
    z: np.ndarray        # mm above the object's base (bottom of the silhouette)
    width: np.ndarray    # mm
    mm_per_px: float
    bbox_px: tuple       # left, top, right, bottom of the silhouette

    def width_at(self, z0: float, z1: float | None = None) -> float:
        """Widest silhouette width between heights z0 and z1 (mm)."""
        z1 = z0 if z1 is None else z1
        lo, hi = min(z0, z1), max(z0, z1)
        sel = (self.z >= lo - self.mm_per_px / 2) & (self.z <= hi + self.mm_per_px / 2)
        return float(self.width[sel].max()) if sel.any() else 0.0

    def save_csv(self, path: str | Path) -> None:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["z_mm", "width_mm"])
            for z, wd in zip(self.z, self.width):
                w.writerow([round(float(z), 2), round(float(wd), 2)])


def silhouette(path: str | Path, threshold: int = 225, dark_bg: bool = False) -> np.ndarray:
    """True where the object is. Light background by default (pixels darker than threshold)."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    if dark_bg:
        return a.max(axis=2) > (255 - threshold)
    return a.min(axis=2) < threshold


def mask_profile(mask: np.ndarray, height_mm: float | None = None,
                 mm_per_px: float | None = None) -> Profile:
    """Width profile of a mask, scaled by the object's height or by a known mm/px."""
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    if not len(rows):
        raise ValueError("empty silhouette")
    top, bottom = int(rows.min()), int(rows.max())
    if mm_per_px is None:
        if height_mm is None:
            raise ValueError("give height_mm or mm_per_px")
        mm_per_px = height_mm / (bottom - top + 1)
    zs, ws = [], []
    for r in range(top, bottom + 1):
        c = np.where(mask[r])[0]
        width_px = (c.max() - c.min() + 1) if len(c) else 0
        zs.append((bottom - r + 0.5) * mm_per_px)
        ws.append(width_px * mm_per_px)
    order = np.argsort(zs)  # rows run top to bottom; store heights increasing
    return Profile(np.array(zs)[order], np.array(ws)[order], mm_per_px,
                   (int(cols.min()), top, int(cols.max()), bottom))


def image_profile(path: str | Path, height_mm: float, threshold: int = 225) -> Profile:
    return mask_profile(silhouette(path, threshold), height_mm=height_mm)


def method_string(image_id: str, scale_fact: str, z0: float, z1: float, threshold: int = 225) -> str:
    return (f"vc3d.imgmeasure: silhouette of image '{image_id}' (pixels with any channel < {threshold}), "
            f"scaled so its height equals fact '{scale_fact}'; widest width between "
            f"z={z0:g} and z={z1:g} mm above the base")


def compare(ref: Profile, model: Profile, step_mm: float = 1.0, skip_ends_mm: float = 2.0) -> dict:
    """Width difference between two profiles on a common height grid (model minus reference)."""
    top = min(ref.z.max(), model.z.max())
    grid = np.arange(skip_ends_mm, top - skip_ends_mm, step_mm)
    rw = np.interp(grid, ref.z, ref.width)
    mw = np.interp(grid, model.z, model.width)
    diff = mw - rw
    i = int(np.argmax(np.abs(diff)))
    rel = np.abs(diff) / np.maximum(rw, 1e-6)
    return {
        "heights_compared": int(len(grid)),
        "mean_abs_diff_mm": round(float(np.mean(np.abs(diff))), 2),
        "max_abs_diff_mm": round(float(abs(diff[i])), 2),
        "max_diff_at_z_mm": round(float(grid[i]), 1),
        "share_within_5pct": round(float(np.mean(rel <= 0.05)), 3),
        "height_ratio_model_over_ref": round(float(model.z.max() / ref.z.max()), 4),
        "grid": grid.round(2).tolist(),
        "ref_width": rw.round(2).tolist(),
        "model_width": mw.round(2).tolist(),
    }
