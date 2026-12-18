import numpy as np

from vc3d import imgmeasure as im


def _cone_mask(h=200, w=100):
    """A dark shape 200 px tall whose width grows from 20 px (bottom) to 80 px (top)."""
    m = np.zeros((h, w), bool)
    for row in range(h):
        width = 20 + 60 * (h - 1 - row) / (h - 1)
        c, half = w / 2, width / 2
        m[row, int(round(c - half)):int(round(c + half))] = True
    return m


def test_profile_scales_to_height():
    p = im.mask_profile(_cone_mask(), height_mm=100)
    assert abs(p.mm_per_px - 0.5) < 0.01
    assert np.all(np.diff(p.z) > 0)          # sorted bottom to top
    assert abs(p.width_at(0, 3) - 10) < 1.5   # 20 px * 0.5
    assert abs(p.width_at(97, 100) - 40) < 1.5


def test_compare_identical_is_zero():
    p = im.mask_profile(_cone_mask(), height_mm=100)
    r = im.compare(p, p)
    assert r["mean_abs_diff_mm"] < 1e-6


def test_compare_detects_difference():
    a = im.mask_profile(_cone_mask(), height_mm=100)
    b = im.mask_profile(_cone_mask(w=140)[:, :], height_mm=100)
    wider = np.zeros_like(_cone_mask())
    wider[:, 10:90] = True
    c = im.mask_profile(wider, height_mm=100)
    assert im.compare(a, c)["mean_abs_diff_mm"] > 5
    assert im.compare(a, b)["mean_abs_diff_mm"] < 1
