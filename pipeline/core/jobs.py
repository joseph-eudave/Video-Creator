"""Persistent job store for the GUI: one SQLite file, standard library only.

Before this, GUI jobs lived in a Python dict: closing the window lost the list, and a job that was
running when the GUI died stayed "running" forever. Now every job is a row in .zwork/jobs/jobs.db.
At start-up `recover()` marks jobs that were running as "interrupted" (their child processes died with
the GUI's job object), puts a job that carries on from there at the front of the queue when the GUI says how
(`vc resume`: finished stages are kept by the build cache), and leaves queued jobs queued.

Order: the worker takes the queued job with the lowest `pos` (its creation time unless moved), so waiting
jobs can be moved up and down (`move`) and edited (`edit_queued`) until they start.
Start time: a job may carry `after` (epoch seconds, the topics scheduler's "start at"); the worker skips it until
then and takes the next job in line, so a scheduled batch never holds up the jobs behind it.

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

FIELDS = ("id", "title", "args", "status", "created", "started", "finished", "code", "pid", "log", "error", "pos",
          "after")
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
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(jobs)")}
            if "pos" not in cols:                        # a job table made before queue order existed
                self.db.execute("ALTER TABLE jobs ADD COLUMN pos REAL")
            if "after" not in cols:                      # ... or before a job could wait for a start time
                self.db.execute("ALTER TABLE jobs ADD COLUMN after REAL")

    @staticmethod
    def _row(r: sqlite3.Row | None) -> dict | None:
        if r is None:
            return None
        d = dict(r)
        d["args"] = json.loads(d["args"] or "[]")
        return d

    def add(self, title: str, args: list[str], log_dir: Path, after: float | None = None) -> dict:
        """A waiting job at the end of the queue. after: don't start it before this time (epoch seconds)."""
        jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        now = time.time()
        job = {"id": jid, "title": title, "args": json.dumps(args), "status": "queued", "created": now,
               "log": str(Path(log_dir) / f"{jid}.log"), "pos": now, "after": after}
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

    def claim_next(self, now: float | None = None) -> dict | None:
        """The first queued job whose start time has come, marked running. The update only takes a job that is
        still queued, so a job cancelled in between, or claimed by another process using the same file, is
        never run twice."""
        while True:
            t = time.time() if now is None else now
            with self.lock, self.db:
                r = self.db.execute("SELECT id FROM jobs WHERE status='queued' AND (after IS NULL OR after<=?) "
                                    "ORDER BY COALESCE(pos, created), created LIMIT 1", (t,)).fetchone()
                if not r:
                    return None
                cur = self.db.execute("UPDATE jobs SET status='running', started=? WHERE id=? AND status='queued'",
                                      (time.time(), r["id"]))
                if cur.rowcount != 1:
                    continue                                     # someone else changed it first: take the next
            return self.get(r["id"])

    def queued(self) -> list[dict]:
        """The waiting jobs in the order they will run."""
        with self.lock:
            rows = self.db.execute("SELECT * FROM jobs WHERE status='queued' "
                                   "ORDER BY COALESCE(pos, created), created").fetchall()
        return [self._row(r) for r in rows]

    def move(self, jid: str, where: str) -> bool:
        """Move a waiting job: up, down, top or bottom of the queue. False if it is not waiting (any more)."""
        with self.lock, self.db:
            rows = [dict(r) for r in self.db.execute("SELECT id, COALESCE(pos, created) AS p FROM jobs WHERE "
                                                     "status='queued' ORDER BY p, created")]
            ids = [r["id"] for r in rows]
            if jid not in ids:
                return False
            i = ids.index(jid)
            j = {"up": i - 1, "down": i + 1, "top": 0, "bottom": len(ids) - 1}.get(where)
            if j is None:
                raise ValueError("move: up, down, top or bottom")
            j = max(0, min(len(ids) - 1, j))
            ids.insert(j, ids.pop(i))
            base = rows[0]["p"] if rows else time.time()
            for n, x in enumerate(ids):                     # renumber: the order is exactly the list
                self.db.execute("UPDATE jobs SET pos=? WHERE id=? AND status='queued'", (base + n * 0.001, x))
            return True

    def edit_queued(self, jid: str, title: str, args: list[str]) -> bool:
        """New title and command for a job that has not started. False if it started (or ended) meanwhile."""
        with self.lock, self.db:
            cur = self.db.execute("UPDATE jobs SET title=?, args=? WHERE id=? AND status='queued'",
                                  (title, json.dumps(args), jid))
            return cur.rowcount == 1

    def set_after(self, jid: str, after: float | None) -> bool:
        """New start time for a waiting job (None: as soon as its turn comes). False if it started meanwhile."""
        with self.lock, self.db:
            cur = self.db.execute("UPDATE jobs SET after=? WHERE id=? AND status='queued'", (after, jid))
            return cur.rowcount == 1

    def add_first(self, title: str, args: list[str], log_dir: Path) -> dict:
        """A job that runs before every waiting one (a build carrying on after the GUI was closed)."""
        job = self.add(title, args, log_dir)
        with self.lock, self.db:
            r = self.db.execute("SELECT MIN(COALESCE(pos, created)) AS p FROM jobs WHERE status='queued' AND id<>?",
                                (job["id"],)).fetchone()
            if r and r["p"] is not None:
                self.db.execute("UPDATE jobs SET pos=? WHERE id=?", (r["p"] - 1, job["id"]))
        return self.get(job["id"])

    def recover(self, alive=None, carry_on=None) -> list[str]:
        """After a restart: jobs still marked running belonged to the old GUI. Returns their ids.

        Call it only while holding the GUI's single-instance lock, or it would mark the jobs of a GUI that
        is still running. Jobs started with survive_close (publishing) may still be going; `alive(pid)`
        tells which, and those get a message that says so instead of "start it again".
        carry_on(job) -> (title, args) or None: the job that picks up where an interrupted one stopped; it is
        queued first, and the interrupted job says which job carries on."""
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
        for r in reversed(rows):                             # the first one interrupted ends up first in line
            job = self.get(r["id"])
            nxt = carry_on(job) if carry_on and job and (job["args"] or [""])[0] not in SURVIVE_CLOSE else None
            if nxt:
                new = self.add_first(nxt[0], nxt[1], Path(job["log"]).parent)
                self.update(r["id"], error=f"the GUI stopped while this job was running; it carries on as job "
                                           f"{new['id']} (first in the queue; finished steps are kept)")
        return [r["id"] for r in rows]

    def prune(self, keep: int = 500) -> int:
        """Forget all but the newest `keep` finished jobs (their log files stay)."""
        with self.lock, self.db:
            cur = self.db.execute(f"DELETE FROM jobs WHERE status IN ({','.join('?' * len(FINAL))}) AND id NOT IN "
                                  "(SELECT id FROM jobs ORDER BY created DESC LIMIT ?)", (*FINAL, keep))
            return cur.rowcount
