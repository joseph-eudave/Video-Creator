"""Claude plan limit: the GUI queue pauses until the reset and runs the stopped job again first."""
import datetime as dt
import json
import time

from brain import llm
from core import jobs, quota
from gui import server

OVERNIGHT = ("02-frequency-and-period: FAILED every backend failed:\n"
             "  claude-cli: claude exited 1: You've hit your 5-hour limit · resets 2:50am (America/Mexico_City)\n"
             "  ollama: ollama unreachable at http://localhost:11434\n")


def test_the_overnight_message_counts_as_the_limit():
    assert quota.hit(OVERNIGHT)
    assert llm.QUOTA_RE.search("You've hit your 5-hour limit · resets 2:50am (America/Mexico_City)")
    assert not quota.hit("voice: FAILED (plan) no en script yet")


def test_resume_time_is_the_next_reset_plus_a_margin():
    now = dt.datetime(2026, 12, 14, 1, 9).timestamp()                 # 01:09 local, reset 02:50
    at = quota.resume_at("resets 2:50am", now)
    assert dt.datetime.fromtimestamp(at) == dt.datetime(2026, 12, 14, 2, 53)
    just = dt.datetime(2026, 12, 14, 3, 0).timestamp()                # just reset: start in a few minutes
    assert quota.resume_at("resets 2:50am", just) == just + quota.MARGIN_S
    late = dt.datetime(2026, 12, 14, 23, 0).timestamp()               # next 2:50 is tomorrow: 3h53 away
    assert dt.datetime.fromtimestamp(quota.resume_at("resets 2:50am", late)) == dt.datetime(2026, 12, 15, 2, 53)
    assert quota.resume_at("resets 2:50pm", now) - now <= quota.MAX_WAIT_S        # capped at 6 hours
    assert quota.resume_at("limit reached", now) == now + quota.DEFAULT_WAIT_S    # no time named: 30 minutes


def test_a_named_time_zone_is_used_when_known():
    now = time.time()
    at = quota.resume_at(OVERNIGHT, now)
    assert now < at <= now + 24 * 3600 + quota.MARGIN_S


def _setup(tmp_path, monkeypatch, log_text, args=None):
    s = jobs.Store(tmp_path / "jobs" / "jobs.db")
    monkeypatch.setattr(server, "store", lambda: s)
    monkeypatch.setattr(server, "JOBS_DIR", tmp_path / "jobs")
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setitem(server.PAUSE, "until", 0.0)
    (tmp_path / "topics" / "t").mkdir(parents=True)
    (tmp_path / "topics" / "t" / "plan.json").write_text(json.dumps({"lessons": []}))
    job = s.add("Topic 1: Frequency", args or ["resume", "topics/t", "--lesson", "02-f", "--lang", "en"], tmp_path / "jobs")
    later = s.add("Topic 1: Wavelength", ["resume", "topics/t", "--lesson", "03-w", "--lang", "en"], tmp_path / "jobs")
    (tmp_path / "jobs").mkdir(exist_ok=True)
    open(job["log"], "w", encoding="utf-8").write(log_text)
    s.update(job["id"], status="failed")
    return s, job, later


def test_a_job_stopped_by_the_limit_runs_again_first_and_the_queue_pauses(tmp_path, monkeypatch):
    s, job, later = _setup(tmp_path, monkeypatch, OVERNIGHT)
    now = time.time()
    new = server.after_quota(job, now)
    assert new and new["args"] == ["resume", "topics/t", "--lesson", "02-f", "--lang", "en"]
    assert new["title"].endswith("(after the Claude limit)")
    assert [j["id"] for j in s.queued()][:2] == [new["id"], later["id"]]          # first, before the later lessons
    assert "Claude plan limit" in s.get(job["id"])["error"]
    assert server.PAUSE["until"] > now
    detail = server.job_detail()
    assert detail["paused"] and "Claude plan limit" in detail["paused"]["why"]
    server.resume_queue()
    assert server.PAUSE["until"] == 0.0


def test_other_failures_do_not_pause(tmp_path, monkeypatch):
    s, job, _ = _setup(tmp_path, monkeypatch, "visuals: FAILED: manim exited 1\n")
    assert server.after_quota(job) is None and server.PAUSE["until"] == 0.0
    s.update(job["id"], status="done")
    open(job["log"], "w").write(OVERNIGHT)
    assert server.after_quota(job) is None                                      # only failed jobs


def test_page_and_route_are_wired():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    html = (root / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    src = (root / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    assert "/api/queue_resume" in html and '"/api/queue_resume"' in src and "after_quota(job)" in src
