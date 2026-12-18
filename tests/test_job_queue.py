"""The GUI job queue: order, moving and editing waiting jobs, and carrying on after the GUI was closed."""
import json
import sqlite3
import time
from pathlib import Path

import pytest

from core import jobs
from gui import server


def _store(tmp_path):
    return jobs.Store(tmp_path / "jobs" / "jobs.db")


def _add(s, tmp_path, n):
    out = []
    for i in range(n):
        out.append(s.add(f"job {i}", ["build", f"topics/t{i}"], tmp_path)["id"])
        time.sleep(0.002)
    return out


def test_waiting_jobs_run_in_queue_order_and_can_move(tmp_path):
    s = _store(tmp_path)
    a, b, c, d = _add(s, tmp_path, 4)
    assert [j["id"] for j in s.queued()] == [a, b, c, d]
    assert s.move(c, "up") and [j["id"] for j in s.queued()] == [a, c, b, d]
    assert s.move(d, "top") and [j["id"] for j in s.queued()] == [d, a, c, b]
    assert s.move(d, "bottom") and s.move(a, "down") and [j["id"] for j in s.queued()] == [c, a, b, d]
    assert s.move(c, "up") and [j["id"] for j in s.queued()][0] == c                # already first: stays
    assert s.claim_next()["id"] == c and not s.move(c, "down")                       # running: can't move
    later = s.add("new one", ["build", "topics/x"], tmp_path)["id"]
    assert [j["id"] for j in s.queued()][-1] == later                               # new jobs join the end
    with pytest.raises(ValueError):
        s.move(a, "sideways")


def test_an_old_job_table_gets_the_order_column(tmp_path):
    db = tmp_path / "jobs" / "jobs.db"
    db.parent.mkdir()
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, title TEXT, args TEXT, status TEXT, created REAL, "
                "started REAL, finished REAL, code INTEGER, pid INTEGER, log TEXT, error TEXT)")
    con.execute("INSERT INTO jobs VALUES ('old2','b','[]','queued',2,NULL,NULL,NULL,NULL,'x',NULL)")
    con.execute("INSERT INTO jobs VALUES ('old1','a','[]','queued',1,NULL,NULL,NULL,NULL,'x',NULL)")
    con.commit()
    con.close()
    s = jobs.Store(db)
    assert [j["id"] for j in s.queued()] == ["old1", "old2"]                       # by creation, as before
    assert s.move("old2", "top") and s.claim_next()["id"] == "old2"


def test_edit_only_while_waiting(tmp_path):
    s = _store(tmp_path)
    a, = _add(s, tmp_path, 1)
    assert s.edit_queued(a, "renamed", ["build", "topics/y"]) and s.get(a)["args"] == ["build", "topics/y"]
    s.claim_next()
    assert not s.edit_queued(a, "late", ["build", "topics/z"]) and s.get(a)["title"] == "renamed"


def test_closing_the_gui_mid_job_carries_on_first(tmp_path):
    s = _store(tmp_path)
    a, b = _add(s, tmp_path, 2)
    s.claim_next()                                                                  # a runs; the GUI closes
    pub = s.add("Publish", ["publish", "topics/t"], tmp_path)["id"]
    s.update(pub, status="running", pid=0)
    lost = s.recover(alive=lambda pid: False,
                     carry_on=lambda j: ("Carry on: t0", ["resume", "topics/t0"]) if j["args"][0] == "build" else None)
    assert set(lost) == {a, pub}
    q = s.queued()
    assert q[0]["args"] == ["resume", "topics/t0"] and q[1]["id"] == b              # before the jobs that waited
    assert s.get(a)["status"] == "interrupted" and q[0]["id"] in s.get(a)["error"]
    assert s.get(pub)["status"] == "interrupted" and "carries on as" not in s.get(pub)["error"]   # never re-run


def _topic(tmp_path, monkeypatch, scripts=()):
    monkeypatch.setattr(server, "ROOT", tmp_path)
    t = tmp_path / "topics" / "sound-is-a-wave"
    for lid in ("01-a", "02-b"):
        (t / "lessons" / lid).mkdir(parents=True)
    for lid in scripts:
        (t / "lessons" / lid / "script.en.json").write_text("{}")
    (t / "topic.json").write_text(json.dumps({"languages": ["en", "es"]}))
    (t / "plan.json").write_text(json.dumps({"lessons": [
        {"id": "01-a", "objective": "Old promise", "target_s": 210, "facts_to_verify": ["f = 1/T."]},
        {"id": "02-b", "objective": "Other"}]}))
    s = _store(tmp_path)
    monkeypatch.setattr(server, "store", lambda: s)
    return t, s


def test_carry_on_rules(tmp_path, monkeypatch):
    _topic(tmp_path, monkeypatch)
    assert server.carry_on({"args": ["resume", "topics/sound-is-a-wave", "--lesson", "01-a", "--lang", "en"]}) == \
        ("Carry on: sound-is-a-wave 01-a", ["resume", "topics/sound-is-a-wave", "--lesson", "01-a", "--lang", "en"])
    assert server.carry_on({"args": ["build", "topics\\sound-is-a-wave", "--stage", "visuals"]})[1] == \
        ["resume", "topics/sound-is-a-wave"]
    assert server.carry_on({"title": "New topic: x", "args": ["new", "brand new thing"]})[1] == ["new", "brand new thing"]
    assert server.carry_on({"args": ["new", "x", "--slug", "sound-is-a-wave"]})[1][0] == "resume"
    assert server.carry_on({"args": ["install", "whisper"]}) is None
    assert server.carry_on({"args": ["publish", "topics/sound-is-a-wave"]}) is None


def test_edit_a_waiting_build_and_its_brief(tmp_path, monkeypatch):
    t, s = _topic(tmp_path, monkeypatch)
    jid = s.add("Topic 1", ["resume", "topics/sound-is-a-wave", "--lesson", "01-a", "--lang", "en"], tmp_path)["id"]
    f = server.job_form(jid)
    assert f["editable"] and f["choices"]["lessons"] == ["01-a", "02-b"] and f["brief"]["facts"] == "f = 1/T."
    server.edit_job({"id": jid, "fields": {"languages": ["en", "es", "../x"]},
                     "brief": {"objective": "Air wiggles in place.", "target_s": "240",
                               "facts": "440 Hz repeats every 2.27 ms.\n\n~343 m/s at 20 C", "avoid": "", "sources": "HyperPhysics"}})
    assert s.get(jid)["args"] == ["resume", "topics/sound-is-a-wave", "--lesson", "01-a", "--lang", "en", "es"]
    L = json.loads((t / "plan.json").read_text())["lessons"][0]
    assert L["objective"] == "Air wiggles in place." and L["target_s"] == 240
    assert L["facts_to_verify"] == ["440 Hz repeats every 2.27 ms.", "~343 m/s at 20 C"] and L["avoid"] == []
    assert len(list((tmp_path / ".zwork" / "plan-kept").glob("sound-is-a-wave-*-plan.json"))) == 1


def test_a_written_lesson_keeps_its_brief_and_started_jobs_are_locked(tmp_path, monkeypatch):
    t, s = _topic(tmp_path, monkeypatch, scripts=("01-a",))
    jid = s.add("Topic 1", ["resume", "topics/sound-is-a-wave", "--lesson", "01-a"], tmp_path)["id"]
    assert server.job_form(jid)["brief"]["written"]
    with pytest.raises(ValueError, match="already written"):
        server.save_brief("sound-is-a-wave", "01-a", {"objective": "x"})
    s.claim_next()
    assert not server.job_form(jid)["editable"]
    with pytest.raises(ValueError, match="only a waiting job"):
        server.edit_job({"id": jid, "fields": {"languages": ["es"]}})


def test_edit_a_waiting_new_topic(tmp_path, monkeypatch):
    _, s = _topic(tmp_path, monkeypatch)
    monkeypatch.setattr(server, "_voice_languages", lambda cfg: [{"code": "en", "ready": True}, {"code": "es", "ready": True}])
    jid = s.add("New topic: sound", ["new", "sound", "--lessons", "3", "--lang", "en", "--slug", "my-topic"], tmp_path)["id"]
    f = server.job_form(jid)["fields"]
    assert (f["topic"], f["lessons"], f["languages"], f["slug"]) == ("sound", 3, ["en"], "my-topic")
    server.edit_job({"id": jid, "fields": {"topic": "Sound is a wave", "lessons": 5, "languages": ["en", "es"],
                                           "note": "Keep every number as written.", "preset": "micro"}})
    j = s.get(jid)
    assert j["title"] == "New topic: Sound is a wave" and j["args"][:4] == ["new", "Sound is a wave", "--lessons", "5"]
    assert "--preset" in j["args"] and j["args"][-2:] == ["--slug", "my-topic"] and "Keep every number as written." in j["args"]
    with pytest.raises(ValueError, match="no narrator voice"):
        server.edit_job({"id": jid, "fields": {"languages": ["fr"]}})


def test_routes_and_page():
    root = Path(server.__file__).resolve().parents[2]
    src = (root / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    post = src[src.index("def do_POST"):]
    assert '"/api/job_move"' in post and '"/api/job_edit"' in post and "carry_on=carry_on" in src
    page = (root / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert "data-pmove" in page and "data-pedit" in page and "/api/job_edit" in page and 'id="editBox"' in page
