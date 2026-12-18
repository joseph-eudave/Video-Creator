"""Live audio panels (scope, spectrum, envelope) under the OpenGL renderer the lessons use.

Manim 0.22's OpenGL VGroup refuses the Cairo VMobject, so every live panel used to fail and fall back to a
statement (lessons 1-5 of Topic 1 and the compressor video showed a label where the waveform should be)."""
import re
from pathlib import Path

import numpy as np
import pytest

LIVE = Path(__file__).resolve().parents[1] / "pipeline" / "visuals" / "live.py"


def test_no_bare_cairo_vmobject_in_live_panels():
    src = LIVE.read_text(encoding="utf-8")
    assert not re.search(r"=\s*VMobject\(", src) and "def _vm(" in src


class _Clip:
    sr, dur = 48000, 1.0

    def at(self, t, n):
        return np.sin(np.arange(n) / 20.0)


@pytest.mark.parametrize("renderer", ["cairo", "opengl"])
def test_scope_spectrum_and_envelope_build_on_both_renderers(renderer, monkeypatch):
    manim = pytest.importorskip("manim")
    import sys
    sys.path.insert(0, str(LIVE.parent))
    import live
    monkeypatch.setattr(manim.config, "renderer", renderer)
    g, u = live.scope(_Clip(), 4, 2, "#FFAA00", "#888888", 440)
    u(0.5)
    assert len(g[2].points) > 0
    live.spectrum(_Clip(), 4, 2, "#FFAA00", "#888888")[1](0.5)
    curve = lambda e, t: (np.linspace(0, t, 50), np.linspace(0, 1, 50))  # noqa: E731
    live.envelope({"a": .1, "d": .1, "s": .7, "r": .2}, 1.0, 4, 2, "#FFAA00", "#888888", curve)[1](0.5)


class _Sine:
    sr, dur = 48000, 1.0
    x = np.sin(np.arange(48000) / 5.0) * 0.9

    def at(self, t, n):
        i = int(t * self.sr)
        seg = self.x[i:i + n]
        return np.pad(seg, (0, n - len(seg)))


@pytest.mark.parametrize("renderer", ["cairo", "opengl"])
def test_a_shrunken_panel_draws_inside_its_frame(renderer, monkeypatch):
    """Two-panel shots shrink the group with fit(); the live trace used to keep its build size and spill out."""
    manim = pytest.importorskip("manim")
    import sys
    sys.path.insert(0, str(LIVE.parent))
    import live
    monkeypatch.setattr(manim.config, "renderer", renderer)
    for build, line_i in ((lambda: live.scope(_Sine(), 4, 2, "#FFAA00", "#888888", 440), 2),
                          (lambda: live.spectrum(_Sine(), 4, 2, "#FFAA00", "#888888"), 3)):
        g, u = build()
        g.scale(0.5).shift([1.5, -0.7, 0])
        u(0.5)
        frame, pts = g[0], g[line_i].points
        assert frame.get_left()[0] - 1e-3 <= pts[:, 0].min() and pts[:, 0].max() <= frame.get_right()[0] + 1e-3
        assert frame.get_bottom()[1] - 1e-3 <= pts[:, 1].min() and pts[:, 1].max() <= frame.get_top()[1] + 1e-3
