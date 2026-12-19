"""The animation style picked in the GUI reaches every step: the queued job, an edit of that job, the plan (even
when the planner model writes its own visuals), the writer and the build's style check.

Owner report 2026-12-18: a job made with 3D picked seemed to run as Manim. Traced: the queue's Edit form rebuilt a
waiting New topic job without --style, so an edited job fell back to the config default. Fixed in job_form."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from brain import writer  # noqa: E402
from core import config, jobs  # noqa: E402
from gui import server  # noqa: E402
from visuals import styles, visual_report  # noqa: E402

CFG = config.load()


def _gui(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "_voice_languages", lambda cfg: [{"code": "en", "ready": True}, {"code": "es", "ready": True}])
    monkeypatch.setattr(styles, "choices", lambda cfg: [{"id": i, "ready": True} for i in ("3d", "2d", "manim")])
    s = jobs.Store(tmp_path / "jobs" / "jobs.db")
    monkeypatch.setattr(server, "store", lambda: s)
    return s


def test_gui_pick_goes_on_the_job_and_survives_an_edit(tmp_path, monkeypatch):
    s = _gui(tmp_path, monkeypatch)
    for pick in ("3d", "2d"):                                   # 3d is also the default: check a non-default too
        args = server.check_new_topic(CFG, {"topic": "filter resonance", "lessons": 1, "languages": ["es"], "style": pick})
        assert args[args.index("--style") + 1] == pick
        jid = s.add("New topic: filter resonance", args, tmp_path)["id"]
        time.sleep(0.002)
        assert server.job_form(jid)["fields"]["style"] == pick
        server.edit_job({"id": jid, "fields": {"languages": ["en", "es"], "lessons": 2}})   # an edit that leaves style alone
        new = s.get(jid)["args"]
        assert new[new.index("--style") + 1] == pick and new[new.index("--lang") + 1:new.index("--lang") + 3] == ["en", "es"]


def test_plan_keeps_the_pick_whatever_the_planner_model_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)

    class FakeBrain:                                            # a local model that adds its own "manim" visuals
        used = "lmstudio"

        def __init__(self, *a, **k):
            pass

        def ask_json(self, *a, **k):
            return {"lessons": [{"id": "what-resonance-is", "title": "What resonance is", "objective": "o",
                                 "visuals": {"engine": "manim", "style": "manim"}, "visual_beats": ["a"]}]}
    monkeypatch.setattr(writer, "Brain", FakeBrain)
    monkeypatch.setattr("brain.research.expand", lambda q, lang: [])
    monkeypatch.setattr(writer, "_rules", lambda: ({}, ""))
    tdir = writer.plan_topic(CFG, "filter resonance", lessons=1, style="3d", log=lambda m: None)
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8"))
    lesson = json.loads((tdir / "plan.json").read_text(encoding="utf-8"))["lessons"][0]
    assert topic["animation_style"] == "3d" and lesson["visuals"]["style"] == "3d"
    # the build's check reads the same choice: from the script, else the lesson, else the topic
    assert visual_report.style_of(CFG, {}, lesson, topic)["id"] == "3d"
    assert visual_report.style_of(CFG, {"animation_style": "3d"}, {"visuals": {}}, {})["id"] == "3d"


def test_writer_uses_the_lessons_style(tmp_path, monkeypatch):
    """write_lesson resolves the style from the lesson plan, then the topic (never a built-in Manim default)."""
    seen = {}
    real = writer.styles.resolve
    monkeypatch.setattr(writer.styles, "resolve", lambda cfg, sid: seen.setdefault("sid", sid) and real(cfg, sid))

    class Stop(Exception):
        pass

    class FakeBrain:
        used = "x"

        def __init__(self, *a, **k):
            pass

        def ask_json(self, *a, **k):
            raise Stop
    monkeypatch.setattr(writer, "Brain", FakeBrain)
    t = tmp_path / "t"
    t.mkdir()
    (t / "topic.json").write_text(json.dumps({"topic": "x", "animation_style": "2d"}), encoding="utf-8")
    lesson = {"id": "01-x", "visuals": {"style": "3d"}}
    try:
        writer.write_lesson(CFG, t, lesson, ["en"], log=lambda m: None)
    except Stop:
        pass
    assert seen["sid"] == "3d"
