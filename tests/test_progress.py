"""The GUI's "Now running" panel: current task, steps and one progress bar per model, read from the job log."""
import json

from core import progress

HIST = {"calls": {("writer", "lmstudio", "qwen3.5-9b"): 40.0, ("writer", "lmstudio"): 40.0},
        "stages": {"music": 100.0, "visuals": 200.0}}


def run(args, text, status="running", now_after_last=10.0, probe=None):
    lines = text.strip("\n").splitlines()
    times = [1000.0 + i for i in range(len(lines))]
    job = {"id": "j", "title": "t", "args": args, "status": status, "started": 1000.0}
    return progress.summarize(job, "\n".join(lines), times, times[-1] + now_after_last, HIST, probe=probe)


NEW_LOG = """
$ vc new what is sound --lessons 1 --lang en es
planning 'what is sound' (1-1 lessons, ~60s each)
  brain: planner -> lmstudio (qwen3.5-9b), 7000 chars
  brain: planner answered in 30s
1 lessons -> D:\\projects\\Video-Creator\\topics\\what-is-sound\\plan.json (by lmstudio)
01-sound en: writing (~150 words)
  brain: writer -> lmstudio (qwen3.5-9b), 9000 chars
  brain: writer answered in 41s
  en: 3 problems, revision 1
  brain: writer -> lmstudio (qwen3.5-9b), 9500 chars
"""


def test_brain_call_in_progress_names_the_task_model_and_estimate():
    r = run(["new", "what is sound", "--lessons", "1", "--lang", "en", "es"], NEW_LOG, now_after_last=20)
    assert r["current"] == "Writing the script (English) · revision 1 of 3 (3 problems)"
    steps = {s["id"]: s["state"] for s in r["steps"]}
    assert steps["plan"] == "done" and steps["write:en"] == "active" and steps["write:es"] == "pending"
    assert steps["voice"] == "pending"
    brain = next(m for m in r["models"] if m["id"] == "brain")
    assert brain["engine"] == "lmstudio · qwen3.5-9b" and brain["estimated"]
    assert brain["progress"] == 0.45                          # 20 s of a typical 40 s: half of 90 %
    assert "usually ~40s" in brain["detail"]
    assert 0 < r["overall"] < 0.2


def test_estimate_never_reaches_full_while_running():
    assert progress.estimate(0, 60) == 0
    assert progress.estimate(60, 60) == 0.9
    assert 0.9 < progress.estimate(600, 60) <= 0.99


BUILD_LOG = """
$ vc build topics/what-is-sound --lesson 01-sound --lang en
[01-sound en] voice: up to date
[01-sound en] demo: up to date
[01-sound en] pace: up to date
[01-sound en] timing: up to date
[01-sound en] music: running
[01-sound en] sfx: running
[01-sound en] visuals: running
"""


def test_build_stage_uses_a_real_count_when_the_renderer_reports_one():
    calls = []

    def probe(kind, **w):
        calls.append((kind, w.get("stage")))
        if kind == "engines":
            return {"visuals": "Manim 0.22.1", "voice": "Drama 3", "music": "ACE-Step 1.5"}
        return {"done": 3, "total": 12, "unit": "segment"} if w["stage"] == "visuals" else None

    r = run(["build", "topics/what-is-sound", "--lesson", "01-sound", "--lang", "en"], BUILD_LOG, probe=probe)
    assert r["current"] == "Rendering the animation · 01-sound EN"
    steps = {s["id"]: s["state"] for s in r["steps"]}
    assert steps["voice"] == "done" and steps["music"] == "done" and steps["sfx"] == "done"
    assert steps["visuals"] == "active" and steps["assemble"] == "pending"
    rows = {m["id"]: m for m in r["models"]}
    assert rows["visuals"]["progress"] == 0.25 and not rows["visuals"]["estimated"]
    assert rows["visuals"]["detail"].startswith("segment 4 of 12")
    assert rows["visuals"]["engine"] == "Manim 0.22.1"
    assert rows["music"]["state"] == "done" and rows["music"]["progress"] == 1.0
    assert "brain" not in rows                               # a build alone never calls the brain


def test_stage_without_a_count_is_estimated_from_past_runs():
    r = run(["build", "topics/x", "--lang", "en"], "[01-a en] music: running", now_after_last=50)
    music = next(m for m in r["models"] if m["id"] == "music")
    assert music["estimated"] and music["progress"] == 0.45  # 50 s of a typical 100 s


def test_failed_stage_and_finished_job():
    r = run(["build", "topics/x", "--lang", "en"],
            "[01-a en] voice: running\n[01-a en] voice: FAILED: drama3 exited 1  (log: x)", status="failed")
    assert r["current"] == "Stopped with an error"
    assert {s["id"]: s["state"] for s in r["steps"]}["voice"] == "failed"
    assert next(m for m in r["models"] if m["id"] == "voice")["state"] == "failed"


def test_cached_build_says_it_is_checking():
    r = run(["build", "topics/x", "--lang", "en"], "[01-a en] voice: running\n[01-a en] demo: up to date")
    assert r["current"].startswith("Checking what changed · demo is up to date")
    assert not any(m["state"] == "active" for m in r["models"])


def test_install_job_counts_its_steps():
    log = """
== faster-whisper (MIT) and its speech model (~0.5-3 GB by model size)
$ uv pip install faster-whisper
"""
    r = run(["install", "whisper", "ffmpeg"], log)
    assert r["current"] == "Installing faster-whisper (MIT) and its speech model (step 1 of 2)"
    rows = {m["id"]: m for m in r["models"]}
    assert rows["install:whisper"]["progress"] == 0.25 and rows["install:whisper"]["state"] == "active"
    assert rows["install:ffmpeg"]["state"] == "idle"
    assert r["overall"] == 0.125


def test_line_clock_keeps_first_seen_times():
    c = progress.LineClock()
    assert c.stamp(2, mtime=50.0, now=100.0) == [50.0, 50.0]     # already there: the file's time
    assert c.stamp(3, mtime=50.0, now=120.0) == [50.0, 50.0, 120.0]
    assert c.stamp(3, mtime=50.0, now=200.0) == [50.0, 50.0, 120.0]


def test_history_takes_medians_and_skips_test_calls(tmp_path):
    f = tmp_path / "metrics.jsonl"
    rows = [{"kind": "llm", "role": "writer", "backend": "lmstudio", "model": "q", "seconds": s} for s in (30, 50, 0.0)]
    rows += [{"kind": "stage", "stage": "music", "seconds": 90, "ok": True},
             {"kind": "stage", "stage": "music", "seconds": 5, "ok": False}]
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    h = progress.history(f)
    assert h["calls"][("writer", "lmstudio", "q")] == 40 and h["stages"]["music"] == 90


def test_probe_counts_rendered_segments_and_voice_lines(tmp_path):
    ldir = tmp_path / "lessons" / "01-a"
    (ldir / "build" / "en" / "logs").mkdir(parents=True)
    (ldir / "script.en.json").write_text(json.dumps({"segments": [{"id": f"s0{i}"} for i in range(1, 5)]}), encoding="utf-8")
    (ldir / "build" / "en" / "logs" / "visuals.log").write_text(
        "[lesson_scene] segment 1/4 s01\n...\n[lesson_scene] segment 3/4 s03\n", encoding="utf-8")
    assert progress.probe("stage", topic=tmp_path, lesson="01-a", lang="en", stage="visuals", since=0) == \
        {"done": 2, "total": 4, "unit": "segment"}
    vd = ldir / "voice" / "en"
    vd.mkdir(parents=True)
    for n in ("s01.wav", "s02.wav", "s01.prev-1.wav"):
        (vd / n).write_bytes(b"")
    assert progress.probe("stage", topic=tmp_path, lesson="01-a", lang="en", stage="voice", since=0) == \
        {"done": 2, "total": 4, "unit": "line"}


def test_gui_progress_route_shows_the_running_job(tmp_path, monkeypatch):
    from core import jobs
    from gui import server
    st = jobs.Store(tmp_path / "jobs.db")
    monkeypatch.setattr(server, "store", lambda: st)
    assert server.job_progress() == {"idle": True, "queued": 0}
    j = st.add("Build", ["build", "topics/x", "--lang", "en"], tmp_path)
    st.update(j["id"], status="running", started=1.0)
    (tmp_path / f"{j['id']}.log").write_text("[01-a en] music: running\n", encoding="utf-8")
    monkeypatch.setattr(progress, "probe", lambda kind, **w: None)
    r = server.job_progress()
    assert r["current"] == "Composing the music · 01-a EN" and r["queued"] == 0
    assert next(m for m in r["models"] if m["id"] == "music")["state"] == "active"
