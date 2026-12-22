"""Animation styles (3D default, 2D, Manim) and the guards that stop a video quietly turning into text slides."""
import json
from types import SimpleNamespace

import pytest

from brain import prompts, schemas, writer
from core import build, config
from visuals import beats, styles, visual_gate, visual_report as vr


@pytest.fixture
def with_3d():
    """The Blender beats of the 3D toolbox (scene, assembly) and icons ship with this copy of the pipeline."""
    assert {"scene", "assembly", "icons"} <= set(beats.REQUIRED)


@pytest.fixture
def without_3d(monkeypatch):
    """A copy of the pipeline without the 3D toolbox beats."""
    for kind in ("scene", "assembly", "icons"):
        monkeypatch.delitem(beats.REQUIRED, kind, raising=False)


def seg(i, kind, **kw):
    return {"id": f"s{i:02d}", "narration": "Words here.", "visual": {"type": kind, **kw} if kind else None}


# ---------------------------------------------------------------- the style table
def test_3d_is_the_default_and_the_three_styles_exist():
    cfg = config.load()
    assert styles.default_id(cfg) == "3d" and styles.default_id({}) == "3d"
    assert {"3d", "2d", "manim"} <= set(styles.table(cfg))


def test_a_style_whose_main_beats_are_missing_stops_with_the_reason(without_3d):
    with pytest.raises(styles.StyleError, match="assembly, scene"):
        styles.resolve({}, "3d")
    with pytest.raises(styles.StyleError, match="not defined"):
        styles.resolve({}, "claymation")
    c = {x["id"]: x for x in styles.choices({})}
    assert not c["3d"]["ready"] and c["2d"]["ready"] and c["manim"]["ready"]
    assert styles.choices({})[0]["id"] == "3d"             # the default is listed first


def test_3d_resolves_once_the_blender_beats_exist(with_3d):
    s = styles.resolve({}, None)
    assert s["id"] == "3d" and s["main"] == ["assembly", "scene"]
    assert "statement" in s["allowed"] and "icons" in s["allowed"] and s["example"]["type"] == "assembly"
    seg = {"id": "s01", "narration": "The magnet sits behind the body.", "visual": s["example"]}
    assert beats.check([seg]) == []                         # the example the writer copies is a valid beat here


def test_styles_can_be_added_and_changed_from_config():
    cfg = {"engines": {"visuals": {"default_style": "chalk", "styles": {
        "_doc": "ignored",
        "chalk": {"label": "Chalkboard", "main": ["plot", "equation"], "max_text": 0.0},
        "2d": {"min_main": 0.8},
        "manim": {"enabled": False}}}}}
    assert set(styles.table(cfg)) == {"3d", "2d", "chalk"}
    s = styles.resolve(cfg, None)
    assert s["id"] == "chalk" and s["main"] == ["plot", "equation"] and s["example"] == {"type": "plot"}
    assert styles.resolve(cfg, "2d")["min_main"] == 0.8 and styles.resolve(cfg, "2d")["label"] == "2D"


# ---------------------------------------------------------------- the checker
def test_a_mostly_text_script_fails_the_style_check():
    st = styles.resolve({}, "manim")
    sc = {"segments": [seg(1, "statement", text="a"), seg(2, "statement", text="b"), seg(3, "plot", expr="x"),
                       seg(4, "keep"), seg(5, None)]}
    errs = " | ".join(visual_gate.check(sc, st))
    assert "4 of 5 segments show only text" in errs and "only 1 of 5 segments use a Manim main beat" in errs


def test_a_type_outside_the_style_is_named():
    st = styles.resolve({}, "2d")
    sc = {"segments": [seg(1, "diagram", nodes=["a", "b"]), seg(2, "manim", code="result = Dot()"),
                       seg(3, "steps", items=["x"])]}
    assert visual_gate.check(sc, st) == ["s02: visual type 'manim' is not part of the 2D style "
                                         "(use one of: icons, diagram, steps, compare, timeline, bars, keyboard)"]


def test_a_good_script_passes():
    st = styles.resolve({}, "manim")
    sc = {"segments": [seg(1, "plot", expr="sin(x)"), seg(2, "equation", tex="E"), seg(3, "statement", text="ok"),
                       seg(4, "sum_of", terms=["sin(x)"])]}
    assert visual_gate.check(sc, st) == []


def test_without_a_style_only_the_text_share_is_checked():
    sc = {"segments": [seg(1, "statement", text="a"), seg(2, "statement", text="b"), seg(3, "bars", labels=[], values=[])]}
    assert visual_gate.check(sc, None) == ["2 of 3 segments show only text (s01, s02); at most 1 may - give them an "
                                           "animated beat"]
    assert visual_gate.check({"segments": [seg(1, "statement", text="hi")]}, None) == []


def test_repair_fixes_only_certain_type_spellings():
    st = styles.resolve({}, "2d")
    sc = {"segments": [seg(1, "Flow", nodes=["a", "b"]), seg(2, "LIST", items=["x"]), seg(3, "3d"), seg(4, "banana")]}
    notes = visual_gate.repair(sc, st)
    assert [s["visual"]["type"] for s in sc["segments"]] == ["diagram", "steps", "3d", "banana"]
    assert len(notes) == 2                                  # 3d -> scene is not in the 2D style, so it is left alone


# ---------------------------------------------------------------- schema and prompt
def test_the_style_schema_requires_a_visual_of_an_allowed_type():
    st = styles.resolve({}, "manim")
    sch = schemas.for_style(schemas.WRITE_EN, st["allowed"])
    seg_schema = sch["properties"]["script"]["properties"]["segments"]["items"]
    assert "visual" in seg_schema["required"] and "plot" in seg_schema["properties"]["visual"]["properties"]["type"]["enum"]
    assert "visual" not in schemas.SEGMENT["required"]     # the shared schema is untouched
    bad = {"script": {"title": "t", "segments": [{"id": "s01", "narration": "x"},
                                                 {"id": "s02", "narration": "y", "visual": {"type": "slideshow"}}]}}
    p = " | ".join(schemas.problems(bad, sch))
    assert "missing 'visual'" in p and "'slideshow' is not one of" in p
    assert not any("missing 'visual'" in x for x in schemas.problems(bad, schemas.WRITE_EN))   # shared: optional


def test_the_writer_prompt_names_the_style_and_no_longer_shows_a_text_example():
    st = styles.resolve({}, "manim")
    t = prompts.write_en({"id": "01-x", "title": "t"}, "md", 100, 2.6, "n", {}, style=st)
    assert "ANIMATION STYLE: Manim" in t and "MAIN BEATS" in t
    assert '"visual": {"type": "plot"' in t
    plain = prompts.write_en({"id": "01-x", "title": "t"}, "md", 100, 2.6, "n", {})
    assert '"visual": {"type": "statement"' not in plain and "ANIMATION STYLE" not in plain
    assert "ANIMATION STYLE: Manim" in prompts.revise({}, ["x"], "md", st)


def test_writer_checks_include_the_style_gate(monkeypatch):
    monkeypatch.setattr(writer.validate, "check", lambda *a, **k: {"ok": True, "errors": [], "warnings": [], "stats": {}})
    monkeypatch.setitem(writer.STYLE, "style", styles.resolve({}, "manim"))
    sc = {"segments": [seg(1, "statement", text="a"), seg(2, "statement", text="b"), seg(3, "steps", items=["x"])]}
    r = writer._checked(sc, "en", {}, {})
    assert not r["ok"] and any("Manim main beat" in e for e in r["errors"])
    assert writer._schema(schemas.REVISE) is not schemas.REVISE


def test_planning_with_an_unknown_style_stops_before_any_brain_call(monkeypatch):
    monkeypatch.setattr(writer, "Brain", lambda *a, **k: pytest.fail("the brain must not be called"))
    with pytest.raises(styles.StyleError):
        writer.plan_topic({}, "how reverb works", style="claymation")


# ---------------------------------------------------------------- the build gates and the report
def _lesson(tmp_path, script, spec=None):
    d = tmp_path / "topics" / "t1" / "lessons" / "01-x"
    (d / "build" / "en" / "logs").mkdir(parents=True)
    (d / "script.en.json").write_text(json.dumps(script), encoding="utf-8")
    return SimpleNamespace(dir=d, spec=spec or {}, build_dir=lambda lang: d / "build" / lang,
                           script_file=lambda lang: d / f"script.{lang}.json",
                           script=lambda lang: json.loads((d / f"script.{lang}.json").read_text(encoding="utf-8")))


def _ctx(tmp_path, cfg=None):
    return SimpleNamespace(cfg=cfg or {}, topic={}, topic_dir=tmp_path / "topics" / "t1")


def test_visuals_stage_stops_a_text_only_script_before_rendering(tmp_path, monkeypatch):
    L = _lesson(tmp_path, {"animation_style": "manim", "segments": [seg(1, "statement", text="a"), seg(2, "keep"),
                                                                     seg(3, "statement", text="c")]})
    monkeypatch.setattr(build.Visuals, "render", lambda *a, **k: pytest.fail("must not render"))
    with pytest.raises(vr.VisualsBlocked, match="show only text"):
        build.Visuals().run(_ctx(tmp_path), L, "en", print)


def test_visuals_stage_stops_when_a_beat_fell_back_to_text(tmp_path, monkeypatch):
    L = _lesson(tmp_path, {"animation_style": "manim", "segments": [seg(1, "plot", expr="x"), seg(2, "bars", labels=["a"], values=[1])]})

    def fake_render(self, ctx, L, lang, log, orient, media, name):
        (L.build_dir(lang) / "logs" / f"fallbacks-{name}.json").write_text(
            json.dumps([{"id": "s02", "type": "bars", "why": "TypeError: boom"}]), encoding="utf-8")
        mp4 = media / "x.mp4"
        mp4.parent.mkdir(parents=True, exist_ok=True)
        mp4.write_bytes(b"0")
        return mp4
    monkeypatch.setattr(build.Visuals, "render", fake_render)
    monkeypatch.setattr(build.segclips, "enabled", lambda cfg: False)   # whole-lesson render (tests/test_video_editor.py: by scene)
    logs = []
    with pytest.raises(vr.VisualsBlocked, match="s02 bars: TypeError: boom"):
        build.Visuals().run(_ctx(tmp_path), L, "en", logs.append)
    assert any("s02 bars became text" in m for m in logs)
    r = build.Visuals().run(_ctx(tmp_path, {"engines": {"visuals": {"max_fallbacks": 1}}}), L, "en", print)
    assert r["fallbacks"] == 1


def test_the_render_tells_the_scene_where_to_record_fallbacks():
    src = open(build.__file__, encoding="utf-8").read()
    assert 'VC_FALLBACKS=str(b / "logs" / f"fallbacks-{name}.json")' in src
    scene = open(build.config.ROOT / "pipeline" / "visuals" / "lesson_scene.py", encoding="utf-8").read()
    assert scene.count("note_fallback(") >= 3 and "showing a statement instead" in scene


def test_old_visuals_logs_are_read_too(tmp_path):
    L = _lesson(tmp_path, {"segments": [seg(1, "plot", expr="x")]})
    (L.build_dir("en") / "logs" / "visuals.log").write_text(
        "[lesson_scene] s06: beat live failed (Only values of type OpenGLVMobject can be added); showing a statement instead\n",
        encoding="utf-8")
    assert vr.fallbacks(L.build_dir("en")) == [{"id": "s06", "type": "live",
                                               "why": "Only values of type OpenGLVMobject can be added"}]


def test_only_the_last_run_in_the_visuals_log_counts(tmp_path):
    L = _lesson(tmp_path, {"segments": [seg(1, "plot", expr="x")]})
    old = "[lesson_scene] s06: beat live failed (Only values of type OpenGLVMobject); showing a statement instead\n"
    log = L.build_dir("en") / "logs" / "visuals.log"
    log.write_text("\n==== 2026-12-14 00:21:43\n" + old + "\n==== 2026-12-19 17:13:07\n$ manim ...\n", encoding="utf-8")
    assert vr.fallbacks(L.build_dir("en")) == []
    log.write_text(log.read_text(encoding="utf-8") + old, encoding="utf-8")
    assert [x["id"] for x in vr.fallbacks(L.build_dir("en"))] == ["s06"]


def test_report_shows_who_wrote_it_and_what_became_text(tmp_path):
    L = _lesson(tmp_path, {"written_by": "ollama:qwen3.5-9b", "checks": {"ok": False, "errors": ["a", "b"]},
                           "segments": [seg(1, "statement", text="a"), seg(2, "plot", expr="x"), seg(3, None)]})
    (L.build_dir("en") / "logs" / "fallbacks-Lesson_en.json").write_text(
        json.dumps([{"id": "s02", "type": "plot", "why": "ValueError: bad"}]), encoding="utf-8")
    tdir = tmp_path / "topics" / "t1"
    (tdir / "topic.json").write_text(json.dumps({"languages": ["en"]}), encoding="utf-8")
    reps = vr.topic_report({}, tdir)
    assert reps[0]["written_by"] == "ollama:qwen3.5-9b" and reps[0]["text_on_screen"] == 3 and reps[0]["total"] == 3
    text = vr.render_text(reps)
    assert "checks FAILED (2)" in text and "s02: plot" in text and "FELL BACK TO TEXT" in text and "(none)" in text


# ---------------------------------------------------------------- GUI and CLI
def test_gui_offers_the_styles_and_checks_the_pick(monkeypatch):
    from gui import server
    cfg = config.load()
    assert [s["id"] for s in server.settings_state(cfg)["styles"]][0] == "3d"
    args = server.check_new_topic(cfg, {"topic": "how reverb works", "style": "manim"})
    assert args[args.index("--style") + 1] == "manim"
    with pytest.raises(ValueError, match="unknown animation style"):
        server.check_new_topic(cfg, {"topic": "x", "style": "claymation"})
    if not {s["id"]: s for s in styles.choices(cfg)}["3d"]["ready"]:
        with pytest.raises(ValueError, match="cannot render"):
            server.check_new_topic(cfg, {"topic": "x", "style": "3d"})
    page = open(server.PIPE / "gui" / "static" / "index.html", encoding="utf-8").read()
    assert 'id="style"' in page and "style: $('#style').value" in page


def test_cli_has_style_and_the_report(capsys):
    import vc
    assert vc.main(["styles"]) == 0
    out = capsys.readouterr().out
    assert "3d" in out and "(default)" in out and "manim" in out


def test_mcp_serves_the_style_card_and_tools(tmp_path):
    pytest.importorskip("mcp.server.mcpserver")
    from review import mcp_server as m
    assert "animation_style" in m.STEPS and "main beat" in m.get_step_card("animation_style")
    ready = [s for s in m.animation_styles() if s["ready"]]
    assert ready and all("prompt" in s for s in ready)
    f = config.ROOT / "topics" / "_style_check_test.json"
    f.write_text(json.dumps({"animation_style": "2d", "segments": [seg(1, "Statement", text="a"),
                                                                  seg(2, "statement", text="b")]}), encoding="utf-8")
    try:
        r = m.style_check(str(f))
    finally:
        f.unlink()
    assert r["style"] == "2d" and any("show only text" in e for e in r["errors"]) and r["type_spellings_fixed"]


def test_a_scene_shorter_than_its_narration_stops_the_build():
    from core import segclips as sc
    sc.check_length("s01", 5.2, 5.3)
    with pytest.raises(RuntimeError, match="s01"):
        sc.check_length("s01", 0.03, 5.3)
