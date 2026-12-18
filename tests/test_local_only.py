"""`vc --local`: only models on this PC, and partial revisions from a local model don't shrink the script."""
from brain import writer
from core import config

SCRIPT = {"title": "t", "segments": [{"id": f"s{i:02d}", "narration": f"Sentence number {i} has six words."}
                                    for i in range(1, 11)]}


def test_local_only_keeps_only_local_brains_and_local_pictures(monkeypatch):
    monkeypatch.setenv("VC_LOCAL_ONLY", "1")
    cfg = config.load()
    b = cfg["brain"]
    assert b["chain"] and set(b["chain"]) <= {"lmstudio", "ollama"}
    assert all(set(r.get("chain") or b["chain"]) <= {"lmstudio", "ollama"} for r in b.get("roles", {}).values())
    assert cfg["engines"]["images"]["engine"] is None and cfg["local_only"]


def test_without_the_switch_nothing_changes(monkeypatch):
    monkeypatch.delenv("VC_LOCAL_ONLY", raising=False)
    assert "local_only" not in config.load()


def test_local_only_never_empties_the_chain():
    cfg = config.local_only({"brain": {"chain": ["claude-cli"], "roles": {"writer": {"chain": ["claude-sdk"]}}}})
    assert cfg["brain"]["chain"] == ["lmstudio", "ollama"] == cfg["brain"]["roles"]["writer"]["chain"]


def test_a_partial_revision_keeps_the_segments_it_left_out():
    part = {"title": "t", "segments": [{"id": "s03", "narration": "A better third sentence, now fixed."}]}
    out = writer.keep_unasked_cuts(SCRIPT, part, ["s03: digits in narration"])
    assert [x["id"] for x in out["segments"]] == [f"s{i:02d}" for i in range(1, 11)]
    assert out["segments"][2]["narration"].startswith("A better")


def test_a_revision_asked_to_cut_may_cut():
    part = {"title": "t", "segments": SCRIPT["segments"][:5]}
    assert writer.keep_unasked_cuts(SCRIPT, part, ["shorts: ~95s estimated, over the 90s maximum"]) == part
    assert writer.keep_unasked_cuts(SCRIPT, part, ["remove: s06 repeats s05"]) == part


def test_a_full_revision_is_taken_as_it_is():
    full = {"title": "t2", "segments": SCRIPT["segments"][:9]}
    assert writer.keep_unasked_cuts(SCRIPT, full, ["tone: hype"]) == full


def test_a_local_only_job_carries_on_local_only(tmp_path, monkeypatch):
    from gui import server
    monkeypatch.setattr(server, "ROOT", tmp_path)
    (tmp_path / "topics" / "mic").mkdir(parents=True)
    (tmp_path / "topics" / "mic" / "plan.json").write_text("{}")
    title, args = server.carry_on({"title": "x", "args": ["--local", "build", "topics/mic", "--lesson", "01-a"]})
    assert args[:3] == ["--local", "resume", "topics/mic"] and "01-a" in args


def test_the_writer_sees_the_owner_note(tmp_path, monkeypatch):
    import json
    tdir = tmp_path / "t"
    (tdir / "lessons").mkdir(parents=True)
    (tdir / "topic.json").write_text(json.dumps({"topic": "x", "creator_note": "Use Blender 3D scenes"}))
    seen = {}

    def fake_write_en(lesson, *a, **k):
        seen["lesson"] = lesson
        raise RuntimeError("stop here")
    monkeypatch.setattr(writer.prompts, "write_en", fake_write_en)
    monkeypatch.setattr(writer, "Brain", lambda cfg, role, log: type("B", (), {"ask_json": lambda *a: {}})())
    cfg = {"engines": {"visuals": {"preflight": False}}, "formats": {"platform_profiles": {}}}
    try:
        writer.write_lesson(cfg, tdir, {"id": "l1"}, ["en"], log=lambda *_: None)
    except RuntimeError:
        pass
    assert seen["lesson"]["owner_note"] == "Use Blender 3D scenes"


def test_lm_studio_models_used_for_writing_are_unloaded_before_the_build(monkeypatch):
    from brain import llm
    calls = []

    class R:
        returncode = 0
    monkeypatch.setattr(llm, "lms_exe", lambda: "C:/Users/x y/.lmstudio/bin/lms.exe")
    monkeypatch.setitem(llm.LMSTUDIO, "used", {"qwen3.5-9b"})
    out = llm.release_lmstudio(log=lambda *_: None, run=lambda cmd, **k: calls.append(cmd) or R())
    assert out == ["qwen3.5-9b"] and calls == [["C:/Users/x y/.lmstudio/bin/lms.exe", "unload", "qwen3.5-9b"]]
    assert llm.release_lmstudio(log=lambda *_: None, run=lambda *a, **k: 1 / 0) == []   # nothing used: nothing to do


def test_assembly_parts_without_ids_are_named_not_rejected():
    from engines import assembly_spec
    from visuals import beats
    seg = {"id": "s02", "narration": "The magnet sits under the coil.",
           "visual": {"type": "assembly", "parts": [{"shape": "cylinder", "name": "Magnet"}, {"shape": "ring"},
                                                     {"shape": "ring"}]}}
    assert "id" not in assembly_spec.schema()["parts"]["items"]["required"]
    notes = beats.repair([seg])
    assert [p["id"] for p in seg["visual"]["parts"]] == ["magnet", "ring", "ring3"] and len(notes) == 3


def test_a_revision_that_only_tightens_sentences_is_kept():
    tight = {"title": "t", "segments": [{**x, "narration": "Short."} for x in SCRIPT["segments"]]}
    assert writer.keep_unasked_cuts(SCRIPT, tight, ["tone: wordy"]) == tight


def test_the_planner_never_gets_more_lessons_than_asked(tmp_path, monkeypatch):
    import json
    from core import config
    cfg = config.load()
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(writer.config, "ROOT", tmp_path)

    class B:
        used = "fake"

        def __init__(self, *a):
            pass

        def ask_json(self, *a):
            return {"lessons": [{"id": f"l{i}", "title": f"L{i}"} for i in range(4)]}
    monkeypatch.setattr(writer, "Brain", B)
    monkeypatch.setattr(writer.variation, "pick", lambda cfg, path, n, **k: [{}] * n)
    import brain.research as research
    monkeypatch.setattr(research, "expand", lambda *a, **k: [])
    monkeypatch.setattr(writer, "_rules", lambda: ({}, ""))
    monkeypatch.setattr(writer.topic_guides, "load", lambda gid: "")
    tdir = writer.plan_topic(cfg, "A topic", slug="t1", lessons=1, log=lambda *_: None)
    assert len(json.loads((tdir / "plan.json").read_text(encoding="utf-8"))["lessons"]) == 1


def test_scene_beats_without_a_style_get_the_topics():
    segs = [{"id": "s01", "visual": {"type": "scene", "items": []}},
            {"id": "s02", "visual": {"type": "scene", "style": "2d", "items": []}},
            {"id": "s03", "visual": {"type": "bars"}}]
    assert writer.scene_style_default(segs, "3d") == ["s01: scene style set to the topic's 3d"]
    assert segs[0]["visual"]["style"] == "3d" and segs[1]["visual"]["style"] == "2d" and "style" not in segs[2]["visual"]
    assert writer.scene_style_default(segs, None) == [] and writer.scene_style_default(segs, "4d") == []


def test_vc_new_takes_a_scene_style():
    import vc
    src = open(vc.__file__, encoding="utf-8").read()
    assert '"--scene-style"' in src and 'scene_style=getattr(a, "scene_style", None)' in src
