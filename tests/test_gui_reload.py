"""Reload button: the GUI restarts itself with the newest code and tools, but never while a job runs."""
import threading

import pytest

from gui import server


@pytest.fixture
def clean(monkeypatch):
    monkeypatch.setattr(server, "STOP", threading.Event())
    monkeypatch.setattr(server, "RELOAD", threading.Event())
    monkeypatch.setattr(server, "BUSY", {"job": None})
    monkeypatch.setattr(server, "RUNNING", {})
    yield


class FakeSrv:
    def __init__(self):
        self.down = threading.Event()

    def shutdown(self):
        self.down.set()


def test_reload_is_refused_while_a_job_runs(clean):
    server.BUSY["job"] = "20261211-000000-abcd"
    with pytest.raises(ValueError, match="job is running"):
        server.begin_reload(FakeSrv())
    assert not server.STOP.is_set() and not server.RELOAD.is_set()


def test_reload_stops_the_worker_and_the_server(clean, monkeypatch):
    srv = FakeSrv()
    assert server.begin_reload(srv) == {"ok": True, "reloading": True}
    assert server.STOP.is_set() and server.RELOAD.is_set()
    assert srv.down.wait(5)
    claimed = []
    monkeypatch.setattr(server, "store", lambda: type("S", (), {"claim_next": lambda self: claimed.append(1)})())
    server.worker()                                                  # returns at once: picks no new job
    assert claimed == []


def test_restart_keeps_the_token_and_opens_no_new_tab(clean, monkeypatch):
    seen = {}

    class Child:
        def __init__(self, cmd, env):
            seen.update(cmd=cmd, env=env)

        def wait(self):
            return 0

    monkeypatch.setattr(server.subprocess, "Popen", Child)
    monkeypatch.setattr(server, "_INSTANCE", None)
    assert server._restart(8799) == 0
    assert seen["env"]["VC_GUI_TOKEN"] == server.TOKEN and seen["env"]["VC_GUI_OPEN"] == "0"
    assert seen["env"]["VC_GUI_PORT"] == "8799" and seen["cmd"][-1].endswith("server.py")
