"""Script review gate, one-line voice redo, project presets, publish gate and health check (GUI features)."""
import contextlib
import json
from pathlib import Path

import pytest

from core import build, config, health
from gui import server


@pytest.fixture(autouse=True)
def _owner_input_given(monkeypatch):
    """These tests are about scheduling, not the owner-input hold (tests/test_owner_input.py covers that)."""
    from publish import postiz
    monkeypatch.setattr(postiz, "held_for_owner_input", lambda *a, **k: False)


SCRIPT = {"title": "What an octave is", "segments": [
    {"id": "s01", "narration": "An octave up doubles the frequency.", "visual": {"type": "statement", "text": "Octave: twice the frequency"}},
    {"id": "s02", "narration": "Above 440 hertz is 880 hertz.", "visual": {"type": "plot", "expr": "sin(2*x)"}}]}


def make_topic(root: Path, review=True) -> Path:
    t = root / "topics" / "octave"
    (t / "lessons" / "l1").mkdir(parents=True)
    (t / "topic.json").write_text(json.dumps({"topic": "Octaves", "languages": ["en"], "script_review": review}))
    (t / "plan.json").write_text(json.dumps({"lessons": [{"id": "l1", "title": "Octave"}]}))
    (t / "lessons" / "l1" / "script.en.json").write_text(json.dumps(SCRIPT))
    return t


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "enqueue", lambda title, args: "job-" + args[0])
    monkeypatch.setattr(server, "_script_checks", lambda *a: {"ok": True, "errors": [], "warnings": []})
    return tmp_path


# ----------------------------------------------------------------------------- script review
def test_a_reviewed_topic_waits_until_this_exact_script_is_approved(tmp_path):
    t = make_topic(tmp_path)
    topic, (L,) = build.load_topic(t)
    assert not build.script_approved(topic, L, "en")
    sc = dict(SCRIPT, approved={"hash": build.script_hash(SCRIPT)})
    L.script_file("en").write_text(json.dumps(sc))
    assert build.script_approved(topic, L, "en")
    sc["segments"][0]["narration"] = "Rewritten by the brain later."           # a rewrite needs a new approval
    L.script_file("en").write_text(json.dumps(sc))
    assert not build.script_approved(topic, L, "en")
    assert build.script_approved({"script_review": False}, L, "en")            # topics without review build as before


def test_build_marks_unapproved_lessons_waiting_and_runs_nothing(tmp_path, monkeypatch):
    t = make_topic(tmp_path)
    ran = []
    monkeypatch.setattr(build, "_run_with_retries", lambda *a, **k: ran.append(a) or {})
    rep = build.build(t, dry_run=True)
    e = rep["lessons"]["l1"]["en"]
    assert set(s["status"] for s in e["stages"].values()) == {"waiting"}
    assert e["ok"] is False and e["waiting"] and rep["waiting"] == 1 and not ran


def test_saving_the_script_keeps_history_and_approval_follows_the_text(root):
    make_topic(root)
    with pytest.raises(ValueError):
        server.save_script({"slug": "octave", "lesson": "l1", "lang": "en", "lines": {"s99": "x"}})
    st = server.save_script({"slug": "octave", "lesson": "l1", "lang": "en", "approve": True,
                             "lines": {"s02": "  One octave above 440 hertz   is 880 hertz. "}})
    assert st["approved"] and st["job"] == "job-build"
    f = root / "topics" / "octave" / "lessons" / "l1" / "script.en.json"
    sc = json.loads(f.read_text(encoding="utf-8"))
    assert sc["segments"][1]["narration"] == "One octave above 440 hertz is 880 hertz."
    assert sc["segments"][1]["visual"] == {"type": "plot", "expr": "sin(2*x)"}                   # visuals untouched
    assert len(list((f.parent / "history").glob("script.en.*.json"))) == 1
    st = server.save_script({"slug": "octave", "lesson": "l1", "lang": "en", "lines": {"s01": "Changed."}})
    assert not st["approved"]                                                  # an edit after approval undoes it


def test_script_routes_refuse_paths_outside_topics(root):
    for bad in ({"slug": "..", "lesson": "l1", "lang": "en"}, {"slug": "octave", "lesson": "../x", "lang": "en"}):
        with pytest.raises(ValueError):
            server.save_script(dict(bad, lines={}))


def test_new_topic_can_ask_for_script_review():
    cfg = {"formats": {"gui_duration_presets": [], "platform_profiles": {}}}
    assert server.check_new_topic(cfg, {"topic": "Octaves", "review_script": True})[-1] == "--review-script"
    assert "--review-script" not in server.check_new_topic(cfg, {"topic": "Octaves"})
    assert "--review-script" not in server.check_new_topic(cfg, {"topic": "Octaves", "review_script": False})


def test_script_review_checkbox_is_off_by_default():
    """Approval is opt-in: the GUI's "approve each script" box starts unticked, and is what sends review_script."""
    import re
    html = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    box = re.search(r"<input[^>]*id=\"reviewScript\"[^>]*>", html)
    assert box, "the review checkbox is missing from the new-topic form"
    assert "checked" not in box.group(0)
    assert "review_script: $('#reviewScript').checked" in html


def test_topics_without_review_build_without_approval(tmp_path):
    """A topic made without the checkbox or --review-script has no script_review key and builds unapproved."""
    t = make_topic(tmp_path, review=False)
    topic = json.loads((t / "topic.json").read_text())
    del topic["script_review"]
    (t / "topic.json").write_text(json.dumps(topic))
    topic, lessons = build.load_topic(t)
    assert build.script_approved(topic, lessons[0], "en")
    assert not build.script_approved({**topic, "script_review": True}, lessons[0], "en")


# ----------------------------------------------------------------------------- redo one voice line
def test_retake_voices_only_the_chosen_line_and_keeps_the_old_take(tmp_path, monkeypatch):
    t = make_topic(tmp_path, review=False)
    vd = t / "lessons" / "l1" / "voice" / "en"
    vd.mkdir(parents=True)
    for s in ("s01", "s02"):
        (vd / f"{s}.wav").write_bytes(b"old-" + s.encode())
    monkeypatch.setattr(build, "gpu_lock", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(build, "_voice_engine", lambda ctx, name=None: ("drama3", {"seed": 123}))
    seen = {}

    def fake_take(self, ctx, L, lang, log, seed, engine=None):
        seen["seed"], seen["missing"] = seed, sorted(p.stem for p in [vd / "s01.wav", vd / "s02.wav"] if not p.exists())
        (vd / "s02.wav").write_bytes(b"new")
        return {}
    monkeypatch.setattr(type(build.STAGE_OBJS["voice"]), "_take", fake_take)
    out = build.retake_lines(t, "l1", "en", ["s02"], log=lambda *_: None)
    assert seen["missing"] == ["s02"] and seen["seed"] != 123
    assert (vd / "s02.wav").read_bytes() == b"new" and (vd / "s01.wav").read_bytes() == b"old-s01"
    assert [Path(p).read_bytes() for p in out["kept"]] == [b"old-s02"]


def test_a_failed_retake_puts_the_old_take_back(tmp_path, monkeypatch):
    t = make_topic(tmp_path, review=False)
    vd = t / "lessons" / "l1" / "voice" / "en"
    vd.mkdir(parents=True)
    (vd / "s01.wav").write_bytes(b"old")
    monkeypatch.setattr(build, "gpu_lock", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(build, "_voice_engine", lambda ctx, name=None: ("drama3", {}))

    def boom(*a, **k):
        raise RuntimeError("GPU out of memory")
    monkeypatch.setattr(type(build.STAGE_OBJS["voice"]), "_take", boom)
    with pytest.raises(RuntimeError):
        build.retake_lines(t, "l1", "en", ["s01"], log=lambda *_: None)
    assert (vd / "s01.wav").read_bytes() == b"old"
    with pytest.raises(ValueError):
        build.retake_lines(t, "l1", "en", ["s77"], log=lambda *_: None)


def test_gui_retake_queues_a_vc_retake_job(root):
    assert server.retake({"slug": "octave", "lesson": "l1", "lang": "en", "lines": ["s02", "x;rm"]})["job"] == "job-retake"
    with pytest.raises(ValueError):
        server.retake({"slug": "octave", "lesson": "l1", "lang": "en", "lines": []})


# ----------------------------------------------------------------------------- presets
def test_shared_presets_point_at_real_profiles_languages_and_lengths():
    cfg = config.load()
    f = cfg["formats"]
    lengths = {p["id"] for p in f["gui_duration_presets"]}
    for p in f["project_presets"]:
        assert set(p["profiles"]) <= set(f["platform_profiles"]), p
        assert set(p["languages"]) <= set(cfg["languages"]) and p["length"] in lengths, p


def test_own_presets_go_to_the_local_file(root, monkeypatch):
    (root / "config").mkdir()
    base = {"languages": ["en", "es"], "formats": {"platform_profiles": {"shorts": {}, "tiktok": {}},
            "gui_duration_presets": [{"id": "short"}], "project_presets": [{"id": "a", "label": "A"}]}}
    (root / "config" / "pipeline.json").write_text(json.dumps(base))
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(server, "_voice_languages", lambda cfg: [{"code": "en", "ready": True}, {"code": "es", "ready": True}])
    r = server.save_preset({"label": "Night TikTok", "profiles": ["tiktok", "nope"], "languages": ["es", "fr"], "length": "x"})
    mine = [p for p in r["presets"] if p["mine"]]
    assert mine == [{"id": "my-night-tiktok", "label": "Night TikTok", "profiles": ["tiktok"], "languages": ["es"],
                     "length": "short", "mine": True}]
    assert json.loads((root / "config" / "pipeline.json").read_text()) == base         # shared file untouched
    with pytest.raises(ValueError):
        server.save_preset({"label": "empty", "profiles": [], "languages": ["en"]})
    r = server.save_preset({"delete": "my-night-tiktok"})
    assert not [p for p in r["presets"] if p["mine"]]


# ----------------------------------------------------------------------------- publish gate
def test_only_approved_final_cuts_reach_postiz(tmp_path, monkeypatch):
    from publish import postiz
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    pub = tmp_path / "topics" / "t" / "out" / "publish"
    pkgs = {"waiting": {"status": "awaiting spot-check"}, "fix": {"status": "needs fix"},
            "ok": {"status": "approved", "reviewed_at": "2026-12-11T10:00:00"},
            "rebuilt": {"status": "scheduled", "reviewed_at": "2026-12-11T10:00:00",
                        "rebuilt_after_scheduling": "2026-12-11T12:00:00", "postiz": {}}}
    for name, p in pkgs.items():
        (pub / f"{name}-en").mkdir(parents=True)
        (pub / f"{name}-en" / "package.json").write_text(json.dumps(dict(p, language="en", title=name)))
    cfg = {"publishing": {"postiz": {"accounts": {"tiktok": {"en": "int-1"}}}}}
    assert [Path(i["package"]).parent.name for i in postiz.plan(cfg)] == ["ok-en"]


# ----------------------------------------------------------------------------- health
def test_health_blocks_only_on_needed_pieces(monkeypatch):
    row = health._row
    monkeypatch.setattr(health.config, "refresh_windows_path", lambda: None)
    monkeypatch.setattr(health, "check_ffmpeg", lambda cfg: [row("ffmpeg", "ffmpeg", True)])
    monkeypatch.setattr(health, "check_gpu", lambda: row("gpu", "GPU", False, "no driver"))
    monkeypatch.setattr(health, "check_drama3", lambda cfg: row("drama3", "Drama 3", True))
    monkeypatch.setattr(health, "check_voices", lambda cfg: row("voices", "Voices", True))
    monkeypatch.setattr(health, "check_manim", lambda: [row("manim", "Manim", True)])
    monkeypatch.setattr(health, "check_brain", lambda cfg: [row("lmstudio", "LM Studio", None, needed=False)])
    monkeypatch.setattr(health, "check_acestep", lambda cfg: row("acestep", "ACE", None, needed=False))
    monkeypatch.setattr(health, "check_comfyui", lambda cfg: 1 / 0)                     # a broken check never hides the rest
    monkeypatch.setattr(health, "check_whisper", lambda: row("whisper", "Whisper", None, needed=False))
    monkeypatch.setattr(health, "check_disk", lambda: row("disk", "Disk", True))
    r = health.run({})
    assert not r["ok"] and set(r["blocking"]) == {"GPU", "<lambda>"}
    assert len(r["checks"]) == 10


def test_brain_row_blocks_when_no_model_answers(monkeypatch):
    from brain import llm
    monkeypatch.setattr(health, "claude_signed_in", lambda: False)
    monkeypatch.setattr(llm, "lmstudio_models", lambda timeout=5: (_ for _ in ()).throw(llm.LLMError("down")))
    monkeypatch.setattr(health, "_http_ok", lambda url, timeout=2.0: (False, "refused"))
    rows = health.check_brain({"brain": {"chain": ["claude-cli", "lmstudio"]}})
    assert rows[0]["id"] == "brain" and rows[0]["ok"] is False and rows[0]["needed"]
    monkeypatch.setattr(health, "claude_signed_in", lambda: True)
    assert all(r["id"] != "brain" for r in health.check_brain({"brain": {}}))


def test_health_uses_and_names_the_saved_lm_studio_address(monkeypatch):
    """Health checks the address saved in Settings (what builds use), and says which one, '/v1' or not."""
    from brain import llm
    asked = []
    monkeypatch.delenv("LMSTUDIO_HOST", raising=False)
    monkeypatch.setattr(health, "claude_signed_in", lambda: False)
    monkeypatch.setattr(health, "_http_ok", lambda url, timeout=2.0: (False, "refused"))
    monkeypatch.setattr(llm, "lmstudio_models",
                        lambda timeout=5: asked.append(llm.lmstudio_host()) or (_ for _ in ()).throw(llm.LLMError("down")))
    rows = health.check_brain({"brain": {"lmstudio_host": "http://127.0.0.1:1235/v1"}})
    assert asked == ["http://127.0.0.1:1235"] and "http://127.0.0.1:1235" in rows[0]["detail"]
    monkeypatch.setattr(llm, "lmstudio_models", lambda timeout=5: ["qwen3-8b"])
    rows = health.check_brain({"brain": {"lmstudio_host": "http://127.0.0.1:1235"}})
    assert all(r["id"] != "brain" for r in rows) and next(r for r in rows if r["id"] == "lmstudio")["ok"]
    llm.LMSTUDIO["host"] = None


def test_claude_sign_in_reads_only_the_logged_in_flag(monkeypatch):
    class R:
        stdout = '{"loggedIn": false, "authMethod": "none"}'
    monkeypatch.setattr(health.shutil, "which", lambda n: "claude.exe")
    monkeypatch.setattr(health.subprocess, "run", lambda *a, **k: R())
    assert health.claude_signed_in() is False
    monkeypatch.setattr(health.shutil, "which", lambda n: None)
    assert health.claude_signed_in() is None


def test_a_cut_down_ffmpeg_is_reported(monkeypatch):
    monkeypatch.setattr(health.config, "ffmpeg", lambda cfg: "C:/TouchDesigner/ffmpeg.exe")
    monkeypatch.setattr(health.config, "_full_ffmpeg", lambda p: False)
    (r,) = health.check_ffmpeg({})
    assert r["ok"] is False and "Gyan" in r["fix"]
