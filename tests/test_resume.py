"""Resume a topic that stopped partway (vc resume, GUI Resume): keep the plan, every script and every up-to-date
stage, write only missing scripts, build the rest. Seen for real: the compression topic failed because two lessons
had no Spanish script, and a rebuild could only fail again."""
import argparse
import json
from pathlib import Path

import pytest

import vc
from brain import writer
from core import build
from gui import server


def put(p: Path, data) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")
    return p


@pytest.fixture
def topic(tmp_path):
    t = tmp_path / "video creator" / "topics" / "como-funciona-la-compresion-de-audio"
    put(t / "topic.json", {"topic": "como funciona la compresion de audio", "languages": ["es"]})
    put(t / "plan.json", {"lessons": [{"id": "01-basics"}, {"id": "02-attack"}, {"id": "03-release"}]})
    put(t / "lessons" / "01-basics" / "script.en.json", {"title": "x", "segments": []})       # es failed
    for lang in ("en", "es"):                                                                 # 03 finished
        put(t / "lessons" / "03-release" / f"script.{lang}.json", {"title": "x", "segments": []})
    return t                                                                                  # 02: nothing


def test_resume_state_names_exactly_the_missing_scripts(topic):
    st = writer.resume_state(topic)
    assert st == {"kept": 3, "missing": ["01-basics es", "02-attack en", "02-attack es"]}
    assert writer.resume_state(topic, lessons=["03-release"]) == {"kept": 2, "missing": []}
    assert writer.resume_state(topic, langs=["en"])["missing"] == ["02-attack en"]


def test_a_missing_script_says_how_to_carry_on():
    L = build.Lesson.__new__(build.Lesson)
    L.dir = Path("nowhere") / "lessons" / "01-basics"
    with pytest.raises(FileNotFoundError, match="vc resume"):
        L.script("es")


def run_resume(monkeypatch, topic, **kw):
    calls = {"write": [], "build": []}
    monkeypatch.setattr(writer, "write_topic", lambda cfg, tdir, lessons=None, langs=None, **k:
                        calls["write"].append((tdir, lessons, langs)) or {"lessons": []})
    monkeypatch.setattr(vc, "cmd_build", lambda a: calls["build"].append(a) or 0)
    monkeypatch.setattr(vc.config, "load", lambda: {})
    a = argparse.Namespace(topic=str(topic), lesson=None, lang=None, dry_run=False, **kw)
    return vc.cmd_resume(a), calls


def test_resume_writes_only_lessons_with_a_missing_script_then_builds_without_force(monkeypatch, topic):
    code, calls = run_resume(monkeypatch, topic)
    assert code == 0
    assert calls["write"] == [(topic.resolve(), ["01-basics", "02-attack"], None)]            # never 03, never forced
    b = calls["build"][0]
    assert b.force is False and b.stage is None and b.dry_run is False and Path(b.topic) == topic.resolve()


def test_resume_dry_run_writes_nothing(monkeypatch, topic):
    calls = {"write": [], "build": []}
    monkeypatch.setattr(writer, "write_topic", lambda *a, **k: calls["write"].append(a) or {"lessons": []})
    monkeypatch.setattr(vc, "cmd_build", lambda a: calls["build"].append(a) or 0)
    monkeypatch.setattr(vc.config, "load", lambda: {})
    vc.cmd_resume(argparse.Namespace(topic=str(topic), lesson=None, lang=None, dry_run=True))
    assert calls["write"] == [] and calls["build"][0].dry_run is True


def test_nothing_to_write_goes_straight_to_the_build(monkeypatch, topic):
    calls = {"write": [], "build": []}
    monkeypatch.setattr(writer, "write_topic", lambda *a, **k: calls["write"].append(a) or {"lessons": []})
    monkeypatch.setattr(vc, "cmd_build", lambda a: calls["build"].append(a) or 0)
    monkeypatch.setattr(vc.config, "load", lambda: {})
    assert vc.cmd_resume(argparse.Namespace(topic=str(topic), lesson=["03-release"], lang=["es"], dry_run=False)) == 0
    assert calls["write"] == [] and calls["build"][0].lesson == ["03-release"]


def test_a_lesson_that_still_fails_to_write_makes_resume_fail(monkeypatch, topic):
    monkeypatch.setattr(writer, "write_topic", lambda *a, **k: {"lessons": [{"lesson": "02-attack", "error": "LM Studio timed out"}]})
    monkeypatch.setattr(vc, "cmd_build", lambda a: 0)
    monkeypatch.setattr(vc.config, "load", lambda: {})
    assert vc.cmd_resume(argparse.Namespace(topic=str(topic), lesson=None, lang=None, dry_run=False)) == 1


def test_no_plan_means_nothing_to_resume(tmp_path):
    assert vc.cmd_resume(argparse.Namespace(topic=str(tmp_path), lesson=None, lang=None, dry_run=False)) == 1


# ----------------------------------------------------------------------------- GUI
@pytest.fixture
def gui(topic, monkeypatch):
    root = topic.parents[1]
    monkeypatch.setattr(server, "ROOT", root)
    jobs = []
    monkeypatch.setattr(server, "store", lambda: type("S", (), {"recent": lambda self, n=20: jobs})())
    return jobs


def job(status, *args, i=1):
    return {"id": i, "status": status, "args": list(args), "title": "t"}


def test_failed_topic_jobs_offer_resume_and_others_do_not(gui):
    slug = "como-funciona-la-compresion-de-audio"
    yes = [job("failed", "new", "como funciona la compresion de audio", "--lessons", "3", "--lang", "es"),
           job("cancelled", "build", f"topics/{slug}", "--lesson", "02-attack"),
           job("failed", "build", f"topics\\{slug}"), job("failed", "write", f"topics/{slug}"),
           job("failed", "new", "Anything else", "--slug", slug), job("failed", "resume", f"topics/{slug}")]
    for j in yes:
        assert server.resume_topic(j) == slug, j
    no = [job("done", "build", f"topics/{slug}"), job("running", "build", f"topics/{slug}"),
          job("failed", "publish", "--dry-run"), job("failed", "new", "--lessons", "2", "--from", "https://x.org/a"),
          job("failed", "new", "a topic never planned"), job("failed", "build", "topics/../../etc"), job("failed")]
    for j in no:
        assert server.resume_topic(j) is None, j
    assert [j["resume"] for j in server.jobs_view(yes[:1] + no[:1])] == [True, False]


def test_resume_by_job_or_by_video(gui):
    slug = "como-funciona-la-compresion-de-audio"
    gui.append(job("failed", "new", "como funciona la compresion de audio", i=7))
    gui.append(job("done", "build", f"topics/{slug}", i=8))
    assert server.resume_args({"id": 7}) == ["resume", f"topics/{slug}"]
    with pytest.raises(ValueError):
        server.resume_args({"id": 8})
    with pytest.raises(ValueError):
        server.resume_args({"id": 99})
    assert server.resume_args({"slug": slug, "lesson": "02-attack", "lang": "es"}) == \
        ["resume", f"topics/{slug}", "--lesson", "02-attack", "--lang", "es"]
    for bad in ({"slug": "../x", "lesson": "a", "lang": "es"}, {"slug": slug, "lesson": "a/b", "lang": "es"},
                {"slug": "missing", "lesson": "01", "lang": "es"}):
        with pytest.raises(ValueError):
            server.resume_args(bad)


def test_resume_route_and_buttons():
    src = Path(server.__file__).read_text(encoding="utf-8")
    post = src[src.index("    def do_POST(self):"):src.index("_INSTANCE")]
    assert 'if u.path == "/api/resume":' in post and "resume_args(b)" in post
    page = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    assert "data-resume=" in page and "api('/api/resume', {slug, lesson, lang})" in page
    assert "Resume from failed step" in page


def test_redirected_output_takes_any_character(monkeypatch):
    import io
    import sys
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    vc.utf8_out()
    print("QA note: 2 Hz → 0.5 s")
    out.flush()
    assert "→".encode() in out.buffer.getvalue()
