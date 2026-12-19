"""Manim renderer toggle (engines.visuals.manim.renderer): Cairo by default, OpenGL on request."""
from pathlib import Path

from core import build

ROOT = Path(__file__).resolve().parents[1]


def _ctx(renderer=None):
    manim = {"version": "0.22.1"}
    if renderer is not None:
        manim["renderer"] = renderer
    return build.Ctx({"engines": {"visuals": {"manim": manim}}}, Path("."), {}, ["en"])


def test_renderer_defaults_to_cairo_and_refuses_unknown_names():
    assert build._renderer(_ctx()) == "cairo"
    assert build._renderer(_ctx("opengl")) == "opengl"
    assert build._renderer(_ctx("vulkan")) == "cairo"


def test_only_opengl_changes_the_visuals_cache_key(tmp_path, monkeypatch):
    d = tmp_path / "01-x"
    d.mkdir()
    (d / "script.en.json").write_text('{"segments": []}', encoding="utf-8")
    L = build.Lesson("01-x", d, {})
    monkeypatch.setattr(build, "_fps", lambda ctx, L, lang: 30)
    monkeypatch.setattr(build, "_burn_captions", lambda ctx, o: True)
    plain, _, _ = build.STAGE_OBJS["visuals"].plan(_ctx(), L, "en")
    cairo, _, _ = build.STAGE_OBJS["visuals"].plan(_ctx("cairo"), L, "en")
    gl, _, _ = build.STAGE_OBJS["visuals"].plan(_ctx("opengl"), L, "en")
    assert plain == cairo and "renderer" not in cairo          # Cairo renders made before the toggle stay cached
    assert gl["renderer"] == "opengl" and gl != cairo


def test_the_scene_has_no_opengl_breaking_calls():
    src = (ROOT / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    calls = [ln for ln in src.splitlines() if ".set_z_index(" in ln and "hasattr" not in ln]
    assert not calls, "use z(m, n): OpenGL mobjects have no set_z_index"
    code = [ln.split("#")[0] for ln in src.splitlines()]
    assert not [ln for ln in code if "move_to(" in ln and "aligned_edge" in ln.split("move_to(", 1)[1]], \
        "move_to(aligned_edge=...) fails on OpenGL rectangles in Manim 0.22"
    assert "GrowFromEdge(" not in src, "GrowFromEdge fails under OpenGL: use GrowFromPoint(m, m.get_bottom())"


def test_a_lesson_scene_can_pin_its_renderer(tmp_path, monkeypatch):
    d = tmp_path / "01-x"
    d.mkdir()
    (d / "script.en.json").write_text('{"segments": []}', encoding="utf-8")
    pinned = build.Lesson("01-x", d, {"visuals": {"renderer": "cairo"}})
    plain = build.Lesson("01-x", d, {})
    assert build._renderer(_ctx("opengl"), pinned) == "cairo"     # ImageMobject scenes need Cairo
    assert build._renderer(_ctx("opengl"), plain) == "opengl"
    assert build._renderer(_ctx(), build.Lesson("01-x", d, {"visuals": {"renderer": "opengl"}})) == "opengl"
    monkeypatch.setattr(build, "_fps", lambda ctx, L, lang: 30)
    monkeypatch.setattr(build, "_burn_captions", lambda ctx, o: True)
    params, _, _ = build.STAGE_OBJS["visuals"].plan(_ctx("opengl"), pinned, "en")
    assert "renderer" not in params
