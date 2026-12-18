"""The GUI's progress popup: stage times, the stage console, the queue and who holds the GPU."""
import json
import os
import threading
from pathlib import Path

from core import gpulock, progress
from gui import server

ROOT = Path(__file__).resolve().parents[1]
LOG = """$ vc build topics/demo
[01-a en] voice: running
  [01-a en voice] line 1 of 3
[01-a en] demo: up to date
[01-a en] visuals: running
  [01-a en visuals] assembly: rendering 226 frames (toon)
"""


def test_stage_timeline_times_each_stage():
    times = [0.0, 10.0, 20.0, 70.0, 75.0, 80.0]
    rows = progress.stage_timeline(LOG, times, now=200.0, live=True)
    assert [(r["stage"], r["state"]) for r in rows] == [("voice", "done"), ("demo", "cached"), ("visuals", "active")]
    assert rows[0]["seconds"] == 60.0 and rows[2]["seconds"] == 125.0 and rows[2]["label"] == "Rendering the animation"
    ended = progress.stage_timeline(LOG, times, now=200.0, live=False)
    assert ended[-1]["state"] == "stopped" and ended[-1]["seconds"] == 5.0          # until the last log line


def test_stage_timeline_marks_a_failure_on_its_stage():
    text = LOG + "[01-a en] visuals: FAILED: Blender exited 3  (log: x)\n[01-a en] assemble: running\n"
    rows = progress.stage_timeline(text, [float(i) for i in range(8)], now=9.0, live=True)
    vis = next(r for r in rows if r["stage"] == "visuals")
    assert vis["state"] == "failed" and "Blender exited 3" in vis["detail"] and rows[-1]["stage"] == "assemble"


def test_queue_view_orders_running_waiting_then_finished():
    jobs = [{"id": "a", "title": "old", "status": "done", "created": 1, "finished": 5},
            {"id": "b", "title": "second", "status": "queued", "created": 30},
            {"id": "c", "title": "now", "status": "running", "created": 10, "started": 12},
            {"id": "d", "title": "first", "status": "queued", "created": 20},
            {"id": "e", "title": "broke", "status": "failed", "created": 2, "finished": 9, "error": "x" * 500}]
    q = server.queue_view(jobs)
    assert [r["id"] for r in q] == ["c", "d", "b", "e", "a"]
    assert (q[1]["place"], q[2]["place"]) == (1, 2) and len(q[3]["error"]) == 200


def test_gpu_holder_is_named(tmp_path):
    lock = tmp_path / "gpu.lock"
    assert server.gpu_state(lock) == {"held": False}
    inside, release = threading.Event(), threading.Event()

    def hold():
        with gpulock.gpu_lock(lock, log=lambda *_: None):
            inside.set()
            release.wait(10)
    t = threading.Thread(target=hold)
    t.start()
    try:
        assert inside.wait(10)
        assert gpulock.who(lock).read_text().startswith(f"pid {os.getpid()} since")
        st = server.gpu_state(lock)
        if os.name == "nt":                     # msvcrt locks are per handle; flock in one process would not block
            assert st["held"] and st["pid"] == os.getpid() and "outside the GUI" in st["who"]
            job = {"j1": {"id": "j1", "pid": os.getpid(), "title": "Rebuild demo"}}
            assert server.gpu_state(lock, job)["who"] == "GUI job: Rebuild demo"
    finally:
        release.set()
        t.join()
    assert not gpulock.who(lock).exists() and server.gpu_state(lock) == {"held": False}


def test_job_detail_reads_the_stage_console(tmp_path, monkeypatch):
    topic = tmp_path / "topics" / "demo"
    logs = topic / "lessons" / "01-a" / "build" / "en" / "logs"
    logs.mkdir(parents=True)
    (logs / "visuals.log").write_text("Blender 5.3\nFra:12 Mem:300M | Rendering 3 / 4 samples\n", encoding="utf-8")
    joblog = tmp_path / "job.log"
    joblog.write_text(LOG, encoding="utf-8")
    monkeypatch.setattr(server, "ROOT", tmp_path)
    job = {"id": "j1", "title": "Rebuild demo", "args": ["build", "topics/demo"], "status": "running",
           "started": 0, "created": 0, "log": str(joblog), "pid": None}

    class FakeStore:
        def recent(self, n):
            return [job, {"id": "j2", "title": "next", "status": "queued", "created": 5, "args": [], "log": ""}]
    monkeypatch.setattr(server, "store", lambda: FakeStore())
    monkeypatch.setattr(server, "job_progress", lambda jid: {"id": "j1", "title": job["title"], "status": "running",
                                                              "steps": [], "models": []})
    monkeypatch.setattr(progress, "_topic_dir", lambda args, text: topic)
    monkeypatch.setattr(server, "gpu_state", lambda *a, **k: {"held": False})
    d = server.job_detail("j1")
    assert d["timeline"][-1]["stage"] == "visuals" and d["stage_log"]["stage"] == "visuals"
    assert "Rendering 3 / 4 samples" in d["stage_log"]["text"] and "assembly: rendering" in d["log"]
    assert [q["status"] for q in d["queue"]] == ["running", "queued"] and d["queue"][1]["place"] == 1
    json.dumps(d)                                                      # the route sends it as JSON


def test_tail_reads_only_the_end(tmp_path):
    f = tmp_path / "big.log"
    f.write_text("".join(f"line {i}\n" for i in range(50000)), encoding="utf-8")
    assert server._tail(f, 3) == "line 49997\nline 49998\nline 49999"
    assert server._tail(tmp_path / "none.log") == ""


def test_popup_is_wired_in_the_page():
    src = (ROOT / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    assert '"/api/job_detail"' in src[src.index("def do_GET"):src.index("def do_POST")]
    page = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="progDlg"' in page and "/api/job_detail" in page and "openProgress(" in page
    assert "data-pcancel" in page and "/api/cancel" in page
