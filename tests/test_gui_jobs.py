"""Phase 6: jobs kept on disk, cancel that stops the whole process tree, batch lock, length presets,
language chips gated on a narrator voice."""
import json
import os
import sys
import time
from pathlib import Path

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

    def fake_run(*a):
        seen["q"] = batch.load()
        seen["active"] = batch.run_active()
        return {"done": 0}

    monkeypatch.setattr(batch, "_run", fake_run)
    batch.run(log=lambda *_: None)
    assert [i["status"] for i in seen["q"]] == ["queued", "queued"]
    assert seen["active"] and not batch.run_active()             # held during the run, let go after

    other = proc.FileLock(batch.RUN_LOCK)                        # another run holds the OS lock
    assert other.acquire()
    other.write(json.dumps({"pid": 4242, "since": "now"}))
    try:
        assert batch.run_active()
        with pytest.raises(batch.AlreadyRunning, match="pid 4242"):
            batch.run(log=lambda *_: None)
    finally:
        other.release()
    assert not batch.run_active()
    batch.run(log=lambda *_: None)                               # free again


def test_a_reused_process_id_does_not_block_the_queue(tmp_path, monkeypatch):
    """The old lock trusted the pid in the file; after a crash Windows may give that pid to any program."""
    monkeypatch.setattr(batch, "QUEUE", tmp_path / "queue.json")
    monkeypatch.setattr(batch, "RUN_LOCK", tmp_path / "queue.lock")
    batch.save([])
    batch.RUN_LOCK.write_text(json.dumps({"pid": os.getppid(), "since": "then"}))   # a live, unrelated process
    assert not batch.run_active()
    monkeypatch.setattr(batch, "_run", lambda *a: {"done": 0})
    assert batch.run(log=lambda *_: None) == {"done": 0}


def test_a_lock_held_by_a_process_that_died_is_free(tmp_path):
    f = tmp_path / "x.lock"
    code = ("import sys; sys.path.insert(0, sys.argv[2]); from core import proc;"
            "l = proc.FileLock(sys.argv[1]); assert l.acquire(); print('held', flush=True); sys.stdin.read()")
    import subprocess
    pipe = str(Path(proc.__file__).resolve().parents[1])
    p = subprocess.Popen([sys.executable, "-c", code, str(f), pipe], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    assert proc.is_locked(f)
    p.kill()
    p.wait(5)
    assert not proc.is_locked(f)


# ----------------------------------------------------------------------------- GUI: one at a time, safe claims
def test_a_second_gui_does_not_take_over_the_first_ones_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "JOBS_DIR", tmp_path)
    monkeypatch.setattr(server, "_STORE", jobs.Store(tmp_path / "jobs.db"))
    monkeypatch.setattr(server, "_INSTANCE", None)
    monkeypatch.setenv("VC_GUI_OPEN", "0")
    first = proc.FileLock(tmp_path / "gui.lock")                 # the GUI that is already open
    assert first.acquire()
    try:
        job = server.enqueue("build", ["build", "topics/x"])
        server.store().claim_next()
        calls = []
        monkeypatch.setattr(server, "ThreadingHTTPServer", lambda *a, **k: calls.append(a))
        server.main()                                            # returns at once
        assert calls == []
        assert server.store().get(job)["status"] == "running"   # not marked interrupted
    finally:
        first.release()
    assert server.single_instance()
    assert proc.is_locked(tmp_path / "gui.lock")
    server._INSTANCE.release()


def test_claim_never_takes_a_job_that_is_no_longer_queued(tmp_path, monkeypatch):
    st = jobs.Store(tmp_path / "jobs.db")
    a = st.add("a", ["x"], tmp_path)
    b = st.add("b", ["y"], tmp_path)
    real = st.db.execute
    state = {"done": False}

    class Spy:                                                   # someone cancels `a` between SELECT and UPDATE
        def execute(self, sql, *args):
            if sql.startswith("UPDATE jobs SET status='running'") and not state["done"]:
                state["done"] = True
                real("UPDATE jobs SET status='cancelled' WHERE id=?", (a["id"],))
            return real(sql, *args)

        def __getattr__(self, n):
            return getattr(real.__self__, n)

        def __enter__(self):
            return real.__self__.__enter__()

        def __exit__(self, *e):
            return real.__self__.__exit__(*e)

    st.db = Spy()
    got = st.claim_next()
    st.db = real.__self__
    assert got["id"] == b["id"]
    assert st.get(a["id"])["status"] == "cancelled"


def test_publish_jobs_outlive_the_gui_and_are_reported_honestly(tmp_path, monkeypatch):
    seen = {}

    class FakeTree:
        def __init__(self, cmd, survive_close=False, **kw):
            seen.setdefault("survive", []).append(survive_close)
            self.pid = 1

        def wait(self, timeout=None):
            return 0

        def kill(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(server, "JOBS_DIR", tmp_path)
    monkeypatch.setattr(server, "_STORE", jobs.Store(tmp_path / "jobs.db"))
    monkeypatch.setattr(server.proc, "Tree", FakeTree)
    for args in (["publish"], ["build", "topics/x"]):
        server.enqueue("t", args)
        server._run_job(server.store().claim_next())
    assert seen["survive"] == [True, False]

    st = jobs.Store(tmp_path / "jobs2.db")
    pub, bld = st.add("p", ["publish"], tmp_path), st.add("b", ["build"], tmp_path)
    for j in (pub, bld):
        st.claim_next()
        st.update(j["id"], pid=777)
    st.recover(alive=lambda pid: pid == 777)
    assert "carries on by itself" in st.get(pub["id"])["error"]
    assert "start it again" in st.get(bld["id"])["error"]


@pytest.mark.skipif(os.name == "nt", reason="POSIX: the child has its own session")
def test_a_survive_close_tree_can_still_be_cancelled():
    t = proc.Tree([sys.executable, "-c", "import time; time.sleep(60)"], survive_close=True)
    t.kill(grace=2)
    assert t.wait(5) is not None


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


def test_hook_preset_keeps_youtube_shorts_whose_length_follows_the_story(cfg):
    r = writer.resolve_length(cfg, "hook", ["shorts", "reels", "tiktok"])
    assert r["target"] == 30 and r["profiles"] == ["shorts"]       # Shorts take 15 s to 3 min; TikTok needs 60 s
    assert any("left out reels, tiktok" in n for n in r["notes"])


def test_hook_preset_falls_back_to_youtube_shorts(cfg):
    r = writer.resolve_length(cfg, "hook", ["reels", "tiktok"])
    assert r["target"] == 30 and r["profiles"] == ["shorts"]
    assert any("using shorts instead" in n for n in r["notes"])


def test_hook_preset_warns_when_no_platform_window_fits(cfg):
    pp = cfg["formats"]["platform_profiles"]
    cfg = {**cfg, "formats": {**cfg["formats"], "platform_profiles": {**pp, "shorts": {**pp["shorts"], "min_s": 40}}}}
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
