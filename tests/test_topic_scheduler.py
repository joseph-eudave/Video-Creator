"""Topics scheduler: the topic list, a batch of scripts as one GUI job, start times on the queue, carrying on."""
import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from core import config, jobs, topic_schedule
from gui import server


def _root(tmp_path: Path) -> Path:
    """A small project: a hand-kept list with one briefs topic, two topic folders and two backlog seeds."""
    (tmp_path / "config" / "topic-briefs").mkdir(parents=True)
    (tmp_path / "config" / "topic-briefs" / "t2.md").write_text("# Topic 2 briefs\n" + "2.1 Why decibels. " * 30,
                                                                encoding="utf-8")
    (tmp_path / "config" / "topic-catalog.json").write_text(json.dumps({"topics": [
        {"id": "sinwave-topic-2", "topic": "Loudness, decibels and hearing", "group": "Sinwave topics", "lessons": 6,
         "languages": ["en", "es"], "guide": "audio-engineering", "series": "digital",
         "briefs": "config/topic-briefs/t2.md", "instructions": "One lesson per brief."},
        {"id": "bad id!", "topic": "skipped"}]}), encoding="utf-8")
    (tmp_path / "config" / "series.json").write_text(json.dumps({"pillars": [
        {"id": "filters", "name": "Filters & EQ", "seeds": {"en": ["what is a cutoff frequency",
                                                                   "Loudness, decibels and hearing"]}}]}),
        encoding="utf-8")
    for slug, text in (("como-viaja-el-sonido", "como viaja el sonido"), ("test-room", "Room acoustics"),
                       ("bl1-x-bitcoin", "What bitcoin actually is")):
        d = tmp_path / "topics" / slug
        d.mkdir(parents=True)
        (d / "topic.json").write_text(json.dumps({"topic": text, "languages": ["es"]}), encoding="utf-8")
        (d / "plan.json").write_text(json.dumps({"lessons": [{"id": "01"}, {"id": "02"}]}), encoding="utf-8")
    return tmp_path


def test_the_list_reads_the_catalog_the_topic_folders_and_the_backlog(tmp_path):
    root = _root(tmp_path)
    cat = topic_schedule.catalog({}, root)
    by = {t["id"]: t for t in cat["topics"]}
    assert "bad id!" not in by                                               # a malformed entry is skipped
    t2 = by["sinwave-topic-2"]
    assert t2["briefs_ok"] and t2["lessons"] == 6 and not t2["blocked"] and not t2["test"]
    seeds = [t for t in cat["topics"] if t["id"].startswith("seed-")]
    assert [s["topic"] for s in seeds] == ["what is a cutoff frequency"]       # the same topic is listed once
    assert seeds[0]["series"] == "filters" and seeds[0]["languages"] == ["en"]
    folder = by["folder-como-viaja-el-sonido"]
    assert folder["group"] == "Made before on this PC" and folder["made"] == [{"slug": "como-viaja-el-sonido", "lessons": 2}]
    assert by["folder-test-room"]["test"] and by["folder-test-room"]["group"] == "Tests made before"
    assert "finance" in by["folder-bl1-x-bitcoin"]["blocked"]                 # the planner would refuse it
    assert cat["groups"][0] == "Sinwave topics"


def test_start_times():
    now = datetime(2026, 12, 22, 22, 0).timestamp()
    assert topic_schedule.start_time("", now) is None and topic_schedule.start_time("now", now) is None
    assert topic_schedule.start_time("23:30", now) == datetime(2026, 12, 22, 23, 30).timestamp()
    assert topic_schedule.start_time("07:00", now) == datetime(2026, 12, 23, 7, 0).timestamp()   # tomorrow
    assert topic_schedule.start_time("2026-12-24T09:15", now) == datetime(2026, 12, 24, 9, 15).timestamp()
    assert topic_schedule.start_time("2026-12-20T09:15", now) is None                             # past: its turn
    for bad in ("25:00", "tomorrow", "2027-02-01T09:00"):
        with pytest.raises(ValueError):
            topic_schedule.start_time(bad, now)


def test_a_batch_is_one_scripts_only_new_topic_job(tmp_path):
    root = _root(tmp_path)
    cfg = config.load()
    b = topic_schedule.make_batch(cfg, {"id": "sinwave-topic-2", "lessons": 4, "languages": ["en"],
                                        "instructions": "  Mexican   Spanish,\n tú. ", "start_at": ""},
                                  server.check_new_topic, root=root)
    a = b["args"]
    assert a[:2] == ["new", "Loudness, decibels and hearing"] and "--scripts-only" in a
    assert a[a.index("--lessons") + 1] == "4" and a[a.index("--lang") + 1:a.index("--lang") + 2] == ["en"]
    assert a[a.index("--note") + 1] == "Mexican Spanish, tú."                       # the owner's words, one line
    assert Path(a[a.index("--from") + 1]) == (root / "config" / "topic-briefs" / "t2.md").resolve()
    assert a[a.index("--guide") + 1] == "audio-engineering" and a[a.index("--series") + 1] == "digital"
    assert b["slug"] == "sinwave-topic-2-batch-1" and a[-2:] == ["--slug", "sinwave-topic-2-batch-1"]
    assert b["after"] is None and "4 scripts" in b["title"]
    # not sent: the topic's own instructions; briefs off: no --from
    d = topic_schedule.make_batch(cfg, {"id": "sinwave-topic-2", "languages": ["en"], "use_briefs": False},
                                  server.check_new_topic, root=root)["args"]
    assert d[d.index("--note") + 1] == "One lesson per brief." and "--from" not in d
    # the next batch takes the next folder: one exists, one is promised to a waiting job
    (root / "topics" / "sinwave-topic-2-batch-1").mkdir()
    nxt = topic_schedule.make_batch(cfg, {"id": "sinwave-topic-2", "languages": ["en"]}, server.check_new_topic,
                                    taken={"sinwave-topic-2-batch-2"}, root=root)
    assert nxt["slug"] == "sinwave-topic-2-batch-3"
    typed = topic_schedule.make_batch(cfg, {"topic": "What a phaser does", "languages": ["en"]},
                                      server.check_new_topic, root=root)
    assert typed["slug"] == "what-a-phaser-does-batch-1"


def test_a_batch_refuses_what_the_planner_would_refuse(tmp_path):
    root = _root(tmp_path)
    cfg = config.load()
    with pytest.raises(ValueError, match="finance"):
        topic_schedule.make_batch(cfg, {"id": "folder-bl1-x-bitcoin"}, server.check_new_topic, root=root)
    with pytest.raises(ValueError, match="1500"):
        topic_schedule.make_batch(cfg, {"id": "sinwave-topic-2", "instructions": "x" * 1501}, server.check_new_topic,
                                  root=root)
    with pytest.raises(ValueError, match="no topic"):
        topic_schedule.make_batch(cfg, {"id": "nope"}, server.check_new_topic, root=root)
    with pytest.raises(ValueError, match="taken"):
        topic_schedule.make_batch(cfg, {"id": "sinwave-topic-2", "slug": "como-viaja-el-sonido"},
                                  server.check_new_topic, root=root)


def test_a_job_with_a_start_time_waits_and_lets_the_next_one_run(tmp_path):
    s = jobs.Store(tmp_path / "jobs.db")
    now = time.time()
    later = s.add("batch at 23:30", ["new", "x", "--scripts-only"], tmp_path, after=now + 3600)["id"]
    time.sleep(0.002)
    other = s.add("build", ["build", "topics/y"], tmp_path)["id"]
    assert s.claim_next(now)["id"] == other                                 # the scheduled one keeps waiting
    assert s.claim_next(now) is None
    assert s.get(later)["status"] == "queued" and [j["id"] for j in s.queued()] == [later]
    assert s.claim_next(now + 3601)["id"] == later                          # its time came
    third = s.add("batch", ["new", "z"], tmp_path, after=now + 3600)["id"]
    assert s.set_after(third, None) and s.claim_next(now)["id"] == third    # "run when its turn comes"
    assert not s.set_after(third, now)                                      # started: no new start time


def test_an_old_job_table_gets_the_start_time_column(tmp_path):
    import sqlite3
    db = tmp_path / "jobs.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, title TEXT, args TEXT, status TEXT, created REAL, "
                "started REAL, finished REAL, code INTEGER, pid INTEGER, log TEXT, error TEXT, pos REAL)")
    con.execute("INSERT INTO jobs VALUES ('a','old','[]','queued',1,NULL,NULL,NULL,NULL,'l',NULL,1)")
    con.commit()
    con.close()
    s = jobs.Store(db)
    assert s.get("a")["after"] is None and s.claim_next()["id"] == "a"


def _gui(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "JOBS_DIR", tmp_path / "jobs")
    monkeypatch.setattr(server, "_STORE", jobs.Store(tmp_path / "jobs" / "jobs.db"))


def test_gui_preview_queues_nothing_and_queue_adds_one_job(monkeypatch, tmp_path):
    _gui(monkeypatch, tmp_path)
    form = {"id": "sinwave-topic-1", "languages": ["en"], "lessons": 2, "start_at": "23:59"}
    p = server.topic_batch({**form, "preview": True})
    assert p["preview"] and "--scripts-only" in p["command"] and server.store().queued() == []
    q = server.topic_batch(form)
    assert q["place"] == 1 and q["after"] and q["slug"].startswith("sinwave-topic-1-batch-")
    job = server.store().get(q["job"])
    assert job["after"] == q["after"] and job["args"][-1] == q["slug"]
    assert server.topic_batch(form)["slug"] != q["slug"]                   # the waiting job keeps its folder
    w = server.topics_catalog()["waiting"]
    assert [x["slug"] for x in w][0] == q["slug"] and w[0]["after"]
    view = server.queue_view(server.store().recent())
    assert all(r["after"] for r in view)
    assert server.job_after({"id": q["job"], "start_at": ""})["after"] is None
    assert server.store().get(q["job"])["after"] is None


def test_editing_a_waiting_batch_keeps_it_scripts_only(monkeypatch, tmp_path):
    _gui(monkeypatch, tmp_path)
    q = server.topic_batch({"id": "sinwave-topic-1", "languages": ["en"], "lessons": 2})
    form = server.job_form(q["job"])
    assert form["editable"] and form["fields"]["scripts_only"]
    server.edit_job({"id": q["job"], "fields": {"lessons": 3, "note": "Shorter, please."}})
    args = server.store().get(q["job"])["args"]
    assert "--scripts-only" in args and args[args.index("--lessons") + 1] == "3" and q["slug"] in args
    assert server.store().get(q["job"])["title"].startswith("Scripts: ")


def test_a_cut_off_batch_carries_on_writing_never_building(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "ROOT", tmp_path)
    (tmp_path / "topics" / "t-batch-1").mkdir(parents=True)
    (tmp_path / "topics" / "t-batch-1" / "plan.json").write_text("{}", encoding="utf-8")
    batch = {"title": "Scripts: t", "args": ["new", "t", "--lessons", "2", "--lang", "en", "es", "--scripts-only",
                                             "--slug", "t-batch-1"]}
    assert server.carry_on(batch) == ("Carry on writing: t-batch-1", ["write", "topics/t-batch-1", "--lang", "en", "es"])
    write = {"title": "w", "args": ["write", "topics/t-batch-1", "--lesson", "02"]}
    assert server.carry_on(write)[1] == ["write", "topics/t-batch-1", "--lesson", "02"]
    full = {"title": "New topic: t", "args": ["new", "t", "--slug", "t-batch-1"]}
    assert server.carry_on(full)[1][0] == "resume"                              # a full new topic still builds
    loc = server.carry_on({**batch, "args": ["--local", *batch["args"]]})
    assert loc[1][:2] == ["--local", "write"]
    # before the plan exists, the batch runs again as it was (still scripts only)
    (tmp_path / "topics" / "t-batch-1" / "plan.json").unlink()
    assert "--scripts-only" in server.carry_on(batch)[1]


def test_vc_new_scripts_only_stops_before_the_build(monkeypatch, tmp_path, capsys):
    import vc
    from brain import llm, writer
    cfg = config.load()
    monkeypatch.setattr(config, "load", lambda *a, **k: cfg)
    monkeypatch.setattr(config, "ROOT", tmp_path)
    planned = []

    def plan_topic(cfg, text, slug=None, **k):
        d = tmp_path / "topics" / slug
        d.mkdir(parents=True)
        (d / "plan.json").write_text("{}", encoding="utf-8")
        planned.append((text, slug, k.get("note"), k.get("languages")))
        return d
    monkeypatch.setattr(writer, "plan_topic", plan_topic)
    monkeypatch.setattr(writer, "write_topic", lambda cfg, tdir, **k: {"lessons": [
        {"lesson": "01", "languages": {"en": {"ok": True}}}, {"lesson": "02", "error": "reviewer timed out"}]})
    monkeypatch.setattr(llm, "release_lmstudio", lambda: None)
    monkeypatch.setattr(vc, "cmd_build", lambda a: pytest.fail("a scripts-only batch must not build"))
    code = vc.main(["new", "what a phaser does", "--slug", "phaser-batch-1", "--lessons", "2", "--note", "short",
                    "--lang", "en", "--scripts-only"])
    out = capsys.readouterr().out
    assert code == 1 and "1 of 2 lesson(s) written" in out and "FAIL 02" in out
    assert planned == [("what a phaser does", "phaser-batch-1", "short", ["en"])]


def test_the_step_card_and_guide_are_served(tmp_path):
    root = Path(__file__).resolve().parents[1]
    for f in ("TOPIC_SCHEDULER_STEP_CARD.md", "TOPIC_SCHEDULER_GUIDE.md"):
        assert (root / "pipeline" / "core" / f).is_file()
    src = (root / "pipeline" / "review" / "mcp_server.py").read_text(encoding="utf-8")
    assert '"topic_scheduler"' in src and "def topic_batch(" in src and "def topic_list(" in src
    cat = json.loads((root / "config" / "topic-catalog.json").read_text(encoding="utf-8"))
    ids = {t["id"] for t in cat["topics"]}
    assert {"sinwave-topic-1", "sinwave-topic-2"} <= ids
    for t in cat["topics"]:
        if t.get("briefs"):
            assert (root / t["briefs"]).is_file()
