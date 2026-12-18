"""Batch queue and overnight runs (M7).

    vc batch add "how a compressor works" --lessons 4      queue a topic
    vc batch add --next 3                                  queue the 3 best backlog ideas
    vc batch list | vc batch remove <n>
    vc batch run [--max-hours 8] [--stop-at 07:00]         work through the queue, one topic at a time
    vc metrics [--days 7]                                  throughput and Claude usage summary

Queue: data/queue.json. Each item is planned, written and built exactly like `vc new`; a failed build is
tried once more later in the same run (stages that already worked are cached, so only the rest redo).
Every topic, stage and model call is logged in data/metrics.jsonl. OVERNIGHT.bat runs the queue;
SCHEDULE OVERNIGHT.bat registers it as a Windows scheduled task (00:30 daily).
"""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from . import config

QUEUE = config.ROOT / "data" / "queue.json"
METRICS = config.ROOT / "data" / "metrics.jsonl"
RUN_LOCK = config.ROOT / "data" / "queue.lock"


class AlreadyRunning(RuntimeError):
    pass


_RUN = None                                                      # our FileLock while a run is going


def acquire_run_lock() -> None:
    """One `vc batch run` at a time on this PC. The OS holds the lock, so a run that crashed or was killed
    lets go of it by itself, and a process id reused by another program can't block the queue."""
    global _RUN
    from .proc import FileLock
    if _RUN and _RUN.held:
        return
    lock = FileLock(RUN_LOCK)
    if not lock.acquire():
        try:
            info = json.loads(RUN_LOCK.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            info = {}
        who = f" (pid {info['pid']}, since {info.get('since')})" if info.get("pid") else ""
        raise AlreadyRunning(f"another batch run is active{who}")
    lock.write(json.dumps({"pid": os.getpid(), "since": time.strftime("%Y-%m-%dT%H:%M:%S")}))
    _RUN = lock


def run_active() -> bool:
    """True while some `vc batch run` holds the lock (this process included)."""
    from .proc import is_locked
    if _RUN and _RUN.held:
        return True
    return RUN_LOCK.exists() and is_locked(RUN_LOCK)


def release_run_lock() -> None:
    global _RUN
    if _RUN:
        _RUN.write("")
        _RUN.release()
        _RUN = None


def reset_stale(q: list[dict], log=print) -> int:
    """Items still "running" when no run holds the lock were stopped mid-way (closed window, crash, reboot):
    put them back in the queue. Their finished stages are cached, so the retry picks up where they stopped."""
    n = 0
    for i in q:
        if i.get("status") == "running":
            i.update(status="queued", interrupted=time.strftime("%Y-%m-%dT%H:%M:%S"))
            log(f"batch: {i['topic']} was interrupted last time; queued again")
            n += 1
    return n


def load() -> list[dict]:
    return json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else []


def save(q: list[dict]) -> None:
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE.write_text(json.dumps(q, indent=1, ensure_ascii=False), encoding="utf-8")


def add(topic: str | None = None, lessons: int = 3, nxt: int = 0, note: str | None = None, log=print) -> list[dict]:
    q = load()
    queued = {i["topic"].lower() for i in q if i["status"] in ("queued", "running")}
    new = []
    if nxt:
        from brain import backlog
        for c in backlog.build(log=log):
            if len(new) >= nxt:
                break
            if c["question"].lower() in queued:
                continue
            new.append({"topic": c["question"], "series": c["pillar"], "search_question": c["question"]})
    elif topic:
        new.append({"topic": topic})
    for n in new:
        n.update(lessons=lessons, note=note, status="queued", added=time.strftime("%Y-%m-%dT%H:%M:%S"), tries=0)
        q.append(n)
        log(f"queued: {n['topic']}")
    save(q)
    return new


def run(max_hours: float = 8.0, stop_at: str | None = None, log=print) -> dict:
    """Process queued topics until the queue is empty, max_hours pass, or the clock reaches stop_at (HH:MM).
    Raises AlreadyRunning when another run holds the lock."""
    acquire_run_lock()
    try:
        q = load()
        if reset_stale(q, log):
            save(q)
        return _run(max_hours, stop_at, log)
    finally:
        release_run_lock()


def _run(max_hours: float, stop_at: str | None, log) -> dict:
    import argparse
    import vc                                                       # the same path as `vc new`
    t0 = time.time()
    deadline = t0 + max_hours * 3600
    if stop_at:
        hh, mm = map(int, stop_at.split(":"))
        now = datetime.now()
        stop = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if stop <= now:
            stop += timedelta(days=1)
        deadline = min(deadline, stop.timestamp())
    done, failed = 0, 0
    for attempt in (1, 2):                                          # second pass retries what failed
        q = load()
        todo = [i for i in q if i["status"] == "queued" or (attempt == 2 and i["status"] == "failed" and i["tries"] < 2)]
        for item in todo:
            if time.time() > deadline:
                log("batch: out of time; the rest stays queued")
                return {"done": done, "failed": failed, "stopped": "time"}
            q = load()
            cur = next(i for i in q if i["added"] == item["added"] and i["topic"] == item["topic"])
            cur.update(status="running", started=time.strftime("%Y-%m-%dT%H:%M:%S"), tries=cur.get("tries", 0) + 1)
            save(q)
            log(f"batch: {cur['topic']} (try {cur['tries']})")
            ns = argparse.Namespace(topic=cur["topic"], slug=None, lessons=cur.get("lessons", 3), note=cur.get("note"),
                                    lang=None, profile=None, target_s=None, next=False,
                                    series=cur.get("series"), search_question=cur.get("search_question"))
            t1 = time.time()
            try:
                code = vc.cmd_new(ns)
                ok = code == 0
            except Exception as e:                                  # noqa: BLE001 - one topic never stops the batch
                log(f"batch: {cur['topic']} failed: {e}")
                ok = False
            q = load()
            cur = next(i for i in q if i["added"] == item["added"] and i["topic"] == item["topic"])
            cur.update(status="done" if ok else "failed", finished=time.strftime("%Y-%m-%dT%H:%M:%S"),
                       minutes=round((time.time() - t1) / 60, 1))
            save(q)
            done += ok
            failed += not ok
    return {"done": done, "failed": failed, "stopped": "empty", "hours": round((time.time() - t0) / 3600, 2)}


def metrics(days: int = 7) -> dict:
    """Lessons per hour, minutes per lesson by stage, Claude calls and cost over the last `days`."""
    since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    rows = []
    if METRICS.exists():
        for line in METRICS.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("t", "") >= since:
                rows.append(r)
    builds = [r for r in rows if r["kind"] == "build"]
    lessons = sum(r.get("lessons", 0) * r.get("languages", 1) for r in builds if r.get("ok"))
    build_min = sum(r.get("minutes", 0) for r in builds)
    stages = defaultdict(list)
    for r in rows:
        if r["kind"] == "stage":
            stages[r["stage"]].append(r["seconds"])
    llm = [r for r in rows if r["kind"] == "llm"]
    by_role = defaultdict(lambda: {"calls": 0, "seconds": 0.0, "cost_usd": 0.0})
    for r in llm:
        b = by_role[f"{r.get('role')}/{r.get('backend')}"]
        b["calls"] += 1
        b["seconds"] += r.get("seconds") or 0
        b["cost_usd"] += r.get("cost_usd") or 0
    return {"days": days, "builds": len(builds), "videos_ok": lessons,
            "videos_per_hour": round(lessons / (build_min / 60), 2) if build_min else None,
            "build_hours": round(build_min / 60, 2),
            "stage_avg_s": {k: round(sum(v) / len(v), 1) for k, v in sorted(stages.items())},
            "llm": {k: {**v, "seconds": round(v["seconds"]), "cost_usd": round(v["cost_usd"], 3)} for k, v in by_role.items()},
            "llm_cost_usd": round(sum(r.get("cost_usd") or 0 for r in llm), 3),
            "retries": sum(1 for r in rows if r["kind"] == "retry")}
