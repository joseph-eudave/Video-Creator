"""Phase 6: jobs kept on disk, cancel that stops the whole process tree, batch lock, length presets,
language chips gated on a narrator voice."""
import json
import os
import sys
import time

import pytest

from brain import writer
from core import batch, build, config, jobs, proc
from gui import server


# ----------------------------------------------------------------------------- job store
def test_jobs_survive_a_restart_and_running_ones_are_marked_interrupted(tmp_path):
    st = jobs.Store(tmp_path / "jobs.db")
    a = st.add("first", ["build", "topics/x"], tmp_path)
    b = st.add("second", ["backlog"], tmp_path)
    assert st.claim_next()["id"] == a["id"]
    st.db.close()

    st2 = jobs.Store(tmp_path / "jobs.db")                       # the GUI started again
    assert st2.recover() == [a["id"]]
    assert st2.get(a["id"])["status"] == "interrupted"
    assert st2.get(b["id"])["status"] == "queued"               # still waiting, picked up next
    assert st2.claim_next()["id"] == b["id"]
    assert st2.get(b["id"])["args"] == ["backlog"]


def test_cancel_of_a_queued_job_never_starts_it(tmp_path):
    st = jobs.Store(tmp_path / "jobs.db")
    a = st.add("x", [], tmp_path)
    assert st.set_status_if(a["id"], ("queued",), "cancelled")
    assert st.claim_next() is None
    assert not st.set_status_if(a["id"], ("queued",), "cancelled")


def test_prune_keeps_queued_jobs(tmp_path):
    st = jobs.Store(tmp_path / "jobs.db")
    q = st.add("waiting", [], tmp_path)
    for i in range(5):
        j = st.add(f"old {i}", [], tmp_path)
        st.update(j["id"], status="done")
        time.sleep(0.001)
    st.prune(keep=2)
    left = {j["id"] for j in st.recent(50)}
    assert q["id"] in left and len(left) <= 3


def test_store_refuses_unknown_fields(tmp_path):
    st = jobs.Store(tmp_path / "jobs.db")
    a = st.add("x", [], tmp_path)
    st.update(a["id"], status="done; DROP TABLE jobs")           # a value is only ever a bound parameter
    assert st.get(a["id"])["status"] == "done; DROP TABLE jobs"
    with pytest.raises(KeyError):
        st.update(a["id"], **{"status=1 --": "x"})


# ----------------------------------------------------------------------------- process tree
@pytest.mark.skipif(os.name == "nt", reason="the POSIX branch; Windows uses a job object")
def test_kill_stops_grandchildren_too(tmp_path):
    pidfile = tmp_path / "child.pid"
    code = ("import subprocess,sys,time;"
            "c=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']);"
            f"open(r'{pidfile}','w').write(str(c.pid));time.sleep(60)")
    t = proc.Tree([sys.executable, "-c", code])
    for _ in range(100):
        if pidfile.exists() and pidfile.read_text():
            break
        time.sleep(0.05)
    child = int(pidfile.read_text())
    assert proc.pid_alive(child)
    t.kill(grace=2)
    t.wait(5)
    for _ in range(50):
        if not proc.pid_alive(child):
            break
        time.sleep(0.05)
    try:                                                         # reap if it is our zombie (it isn't: grandchild)
        os.waitpid(child, os.WNOHANG)
    except ChildProcessError:
        pass
    assert not proc.pid_alive(child)


def test_pid_alive():
    assert proc.pid_alive(os.getpid())
    assert not proc.pid_alive(None)
    assert not proc.pid_alive(0)


def test_gui_runs_a_job_and_cancels_another(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "JOBS_DIR", tmp_path)
    monkeypatch.setattr(server, "_STORE", jobs.Store(tmp_path / "jobs.db"))
    monkeypatch.setattr(server, "PIPE", tmp_path)
    (tmp_path / "vc.py").write_text("import sys, time\nprint('hello', *sys.argv[1:])\n"
                                    "time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 0)\n")
    ok = server.store().get(server.enqueue("quick", ["say", "0"]))
    server._run_job(server.store().claim_next())
    ok = server.store().get(ok["id"])
    assert ok["status"] == "done" and ok["code"] == 0
    assert "hello say" in open(ok["log"], encoding="utf-8").read()

    slow = server.enqueue("slow", ["wait", "30"])
    import threading
    th = threading.Thread(target=server._run_job, args=(server.store().claim_next(),))
    th.start()
    for _ in range(100):
        if slow in server.RUNNING:
            break
        time.sleep(0.05)
    t0 = time.time()
    assert server.cancel(slow)["status"] == "cancelling"
    th.join(15)
    assert time.time() - t0 < 10
    assert server.store().get(slow)["status"] == "cancelled"
    assert server.cancel(slow)["ok"] is False


# ----------------------------------------------------------------------------- batch
def test_batch_resets_items_left_running_and_refuses_a_second_run(tmp_path, monkeypatch):
    monkeypatch.setattr(batch, "QUEUE", tmp_path / "queue.json")
    monkeypatch.setattr(batch, "RUN_LOCK", tmp_path / "queue.lock")
    batch.save([{"topic": "a", "status": "running", "added": "t1", "tries": 1},
                {"topic": "b", "status": "queued", "added": "t2", "tries": 0}])
    seen = {}
    monkeypatch.setattr(batch, "_run", lambda *a: seen.setdefault("q", batch.load()) and {"done": 0})
    batch.run(log=lambda *_: None)
    assert [i["status"] for i in seen["q"]] == ["queued", "queued"]
    assert not batch.RUN_LOCK.exists()

    batch.RUN_LOCK.write_text(json.dumps({"pid": os.getppid(), "since": "now"}))   # a live process holds it
    with pytest.raises(batch.AlreadyRunning):
        batch.run(log=lambda *_: None)
    assert batch.run_active()

    batch.RUN_LOCK.write_text(json.dumps({"pid": 2 ** 22 + 12345, "since": "then"}))  # died long ago
    assert not batch.run_active()
    batch.run(log=lambda *_: None)                               # takes the stale lock over


# ----------------------------------------------------------------------------- length presets
@pytest.fixture
def cfg():
    return config.load()


def test_short_preset_keeps_the_vertical_platforms(cfg):
    r = writer.resolve_length(cfg, "short", ["shorts", "reels", "tiktok"])
    assert r["target"] == 60 and r["profiles"] == ["shorts", "reels", "tiktok"]
    assert r["orientation"] == "vertical" and not r["long_form"]


def test_micro_preset_is_not_clamped_to_90_seconds(cfg):
    r = writer.resolve_length(cfg, "micro", ["shorts", "reels", "tiktok"])
    assert r["target"] == 240 and (r["lo"], r["hi"]) == (180, 360)
    assert r["profiles"] == ["youtube_mid"] and r["orientation"] == "horizontal"
    assert any("left out" in n for n in r["notes"])


def test_long_preset_is_a_chaptered_compilation(cfg):
    r = writer.resolve_length(cfg, "long", None, lessons=3)
    assert r["long_form"] and r["target"] == 240 and r["hi"] == 360
    r6 = writer.resolve_length(cfg, "long", None, lessons=2)
    assert r6["target"] == 360                                   # capped at one chapter


def test_hook_preset_warns_when_no_platform_window_fits(cfg):
    r = writer.resolve_length(cfg, "hook", ["shorts", "reels", "tiktok"])
    assert r["target"] == 30 and r["profiles"] == ["shorts", "reels", "tiktok"]
    assert any("will warn" in n for n in r["notes"])


def test_unknown_preset(cfg):
    with pytest.raises(ValueError):
        writer.resolve_length(cfg, "nope", None)


# ----------------------------------------------------------------------------- languages
def test_only_languages_with_a_narrator_can_be_picked(cfg, monkeypatch):
    langs = {v["code"]: v["ready"] for v in build.voice_languages(cfg)}
    assert langs["en"] and langs["es"]
    assert "pt" in langs and not langs["pt"]
    with pytest.raises(ValueError, match="vc narrator --lang pt"):
        server.check_new_topic(cfg, {"topic": "how reverb works", "languages": ["en", "pt"]})
    args = server.check_new_topic(cfg, {"topic": "how reverb works", "languages": ["en", "es"], "preset": "micro"})
    assert args[args.index("--lang") + 1:args.index("--lang") + 3] == ["en", "es"]
    assert args[args.index("--preset") + 1] == "micro"
    with pytest.raises(ValueError):
        server.check_new_topic(cfg, {"topic": "x", "preset": "bogus"})
