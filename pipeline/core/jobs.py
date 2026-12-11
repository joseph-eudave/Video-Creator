"""Persistent job store for the GUI: one SQLite file, standard library only.

Before this, GUI jobs lived in a Python dict: closing the window lost the list, and a job that was
running when the GUI died stayed "running" forever. Now every job is a row in .zwork/jobs/jobs.db.
At start-up `recover()` marks jobs that were running as "interrupted" (their child processes died with
the GUI's job object) and leaves queued jobs queued, so the worker picks them up again.

Why not Huey or Celery: they need a separate consumer process, cannot cancel a task that is already
running, and add an install on both PCs; the GUI runs one job at a time, which a table does well.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path

FIELDS = ("id", "title", "args", "status", "created", "started", "finished", "code", "pid", "log", "error")
ACTIVE = ("running", "cancelling")
FINAL = ("done", "failed", "cancelled", "interrupted")
SURVIVE_CLOSE = ("publish",)        # vc commands that keep running if the GUI closes (half a schedule is worse)


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(str(self.path), check_same_thread=False, timeout=10)
        self.db.row_factory = sqlite3.Row
        with self.lock, self.db:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, title TEXT, args TEXT, status TEXT, created REAL, started REAL,
                finished REAL, code INTEGER, pid INTEGER, log TEXT, error TEXT)""")
            self.db.execute("CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status, created)")

    @staticmethod
    def _row(r: sqlite3.Row | None) -> dict | None:
        if r is None:
            return None
        d = dict(r)
        d["args"] = json.loads(d["args"] or "[]")
        return d

    def add(self, title: str, args: list[str], log_dir: Path) -> dict:
        jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        job = {"id": jid, "title": title, "args": json.dumps(args), "status": "queued", "created": time.time(),
               "log": str(Path(log_dir) / f"{jid}.log")}
        with self.lock, self.db:
            self.db.execute(f"INSERT INTO jobs ({','.join(job)}) VALUES ({','.join('?' * len(job))})", list(job.values()))
        return self.get(jid)

    def get(self, jid: str) -> dict | None:
        with self.lock:
            return self._row(self.db.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone())

    def recent(self, limit: int = 20) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT * FROM jobs ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
        return [self._row(r) for r in rows]

    def update(self, jid: str, **fields) -> None:
        bad = set(fields) - set(FIELDS)
        if bad:
            raise KeyError(f"unknown job fields: {sorted(bad)}")
        if "args" in fields:
            fields["args"] = json.dumps(fields["args"])
        with self.lock, self.db:
            self.db.execute(f"UPDATE jobs SET {', '.join(f'{k}=?' for k in fields)} WHERE id=?", [*fields.values(), jid])

    def set_status_if(self, jid: str, expect: tuple[str, ...], status: str) -> bool:
        """Change the status only if it is one of `expect`; returns whether it changed (no race with the worker)."""
        with self.lock, self.db:
            cur = self.db.execute(f"UPDATE jobs SET status=? WHERE id=? AND status IN ({','.join('?' * len(expect))})",
                                  [status, jid, *expect])
            return cur.rowcount == 1

    def claim_next(self) -> dict | None:
        """The oldest queued job, marked running. The update only takes a job that is still queued, so a
        job cancelled in between, or claimed by another process using the same file, is never run twice."""
        while True:
            with self.lock, self.db:
                r = self.db.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
                if not r:
                    return None
                cur = self.db.execute("UPDATE jobs SET status='running', started=? WHERE id=? AND status='queued'",
                                      (time.time(), r["id"]))
                if cur.rowcount != 1:
                    continue                                     # someone else changed it first: take the next
            return self.get(r["id"])

    def recover(self, alive=None) -> list[str]:
        """After a restart: jobs still marked running belonged to the old GUI. Returns their ids.

        Call it only while holding the GUI's single-instance lock, or it would mark the jobs of a GUI that
        is still running. Jobs started with survive_close (publishing) may still be going; `alive(pid)`
        tells which, and those get a message that says so instead of "start it again"."""
        now = time.time()
        with self.lock, self.db:
            rows = list(self.db.execute(
                f"SELECT id, args, pid FROM jobs WHERE status IN ({','.join('?' * len(ACTIVE))})", ACTIVE))
            for r in rows:
                try:
                    detached = (json.loads(r["args"] or "[]") or [""])[0] in SURVIVE_CLOSE
                except ValueError:
                    detached = False
                if detached and alive and alive(r["pid"]):
                    why = ("the GUI closed while this was running; it carries on by itself. Read its log, and "
                           "wait for it to finish before starting it again")
                elif detached:
                    why = ("the GUI closed while this was running; it may have finished by itself. Read its "
                           "log before starting it again")
                else:
                    why = "the GUI stopped while this job was running; start it again"
                self.db.execute("UPDATE jobs SET status='interrupted', finished=?, error=? WHERE id=?",
                                (now, why, r["id"]))
        return [r["id"] for r in rows]

    def prune(self, keep: int = 500) -> int:
        """Forget all but the newest `keep` finished jobs (their log files stay)."""
        with self.lock, self.db:
            cur = self.db.execute(f"DELETE FROM jobs WHERE status IN ({','.join('?' * len(FINAL))}) AND id NOT IN "
                                  "(SELECT id FROM jobs ORDER BY created DESC LIMIT ?)", (*FINAL, keep))
            return cur.rowcount
