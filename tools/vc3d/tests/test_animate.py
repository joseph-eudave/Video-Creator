"""Quick checks of the teardown helpers (no rendering)."""
import numpy as np
import pytest

animate = pytest.importorskip("vc3d.animate")


def test_sound_is_silent_until_start(tmp_path):
    y = animate.make_sound(tmp_path / "s.wav", 12.0, 7.0)
    sr = 48000
    assert np.abs(y[: int(6.9 * sr)]).max() == 0
    assert np.abs(y[int(7.0 * sr):]).max() > 0.5
    assert (tmp_path / "s.wav").stat().st_size > 12 * sr


def test_envelope_follows_loudness(tmp_path):
    y = animate.make_sound(tmp_path / "s.wav", 12.0, 7.0)
    env = animate.envelope(y, 48000, 288)
    assert env.max() == pytest.approx(1.0)
    assert env[: 7 * 24 - 1].max() == 0
    assert env[int(7.32 * 24)] > 0.5  # first drum hit


def test_fit_holds_every_point():
    from mathutils import Vector
    pts = [Vector((x, y, z)) for x in (-10, 10) for y in (-10, 10) for z in (0, 100)]
    d = Vector((0.6, -1, 0.2)).normalized()
    c, dist = animate.fit(pts, d, 70, 36, 720 / 1280, 1.1, top=0.1, bottom=0.2)
    assert dist > 100 and 0 < c.z < 100
