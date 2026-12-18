"""What a running GUI job is doing now: its steps, the current task, and one progress row per model or tool.

Read from what the job already writes, nothing new to keep in step: the job log (`vc new`, `vc build`,
`vc install` print one line per step), the stage logs of the lesson being built (the lesson scene prints one
line per segment it renders), the voice files as they appear, and data/metrics.jsonl for how long a model
call or a stage took before. A bar is a real count when the tool reports one (segments rendered, voice lines,
install steps); otherwise it is an estimate from those past timings, marked as such.

The job log has no timestamps, so the GUI remembers when it first saw each line (`LineClock`); lines that were
already there when it started watching get the log file's modification time.
"""

from __future__ import annotations

import json
import re
import statistics
import time
from pathlib import Path

from . import config

STAGE_LINE = re.compile(r"^\[(?P<lesson>[a-z0-9-]+) (?P<lang>[a-z]{2})\] (?P<stage>[a-z]+): (?P<state>running|up to date|would run|FAILED.*)$")
BRAIN_ASK = re.compile(r"^\s*brain: (?P<role>[a-z_-]+) -> (?P<backend>[a-z-]+) \((?P<model>[^)]*)\), (?P<chars>\d+) chars")
BRAIN_DONE = re.compile(r"^\s*brain: (?P<role>[a-z_-]+) answered in (?P<s>\d+)s")
BRAIN_FAIL = re.compile(r"^brain: (?P<backend>[a-z-]+) failed, trying next")
WRITING = re.compile(r"^(?P<lesson>[a-z0-9-]+) (?P<lang>[a-z]{2}): writing")
REVISION = re.compile(r"^\s*(?P<lang>[a-z]{2}): (?P<n>\d+) problems, revision (?P<r>\d+)")
REVIEWER = re.compile(r"^\s*(?P<lang>[a-z]{2}): reviewer flagged")
PLANNING = re.compile(r"^planning '")
INSTALL_HEAD = re.compile(r"^== (?P<name>.+) \((?P<size>[^)]*)\)$")
SEGMENT = re.compile(r"\[lesson_scene\] segment (?P<i>\d+)/(?P<n>\d+)")

# stage -> (model row id, what the row is called)
STAGE_MODEL = {"voice": "voice", "clean": "voice", "demo": "sound", "pace": "mix", "timing": "mix", "music": "music", "sfx": "sfx",
               "visuals": "visuals", "assemble": "mix", "landscape": "visuals", "edit": "mix", "deliver": "mix",
               "qa": "check", "licence": "check", "package": "mix"}
ROWS = {"brain": "Brain (script)", "voice": "Voice", "music": "Music", "sfx": "Sound effects",
        "visuals": "Animation", "sound": "Audio demos", "mix": "Mix, edit and encode", "check": "Checks", "install": "Install"}
STAGE_LABEL = {"voice": "Voicing the narration", "clean": "Cleaning the voice", "demo": "Making the audio demos", "pace": "Tightening the pace",
               "timing": "Timing the segments", "music": "Composing the music", "sfx": "Placing sound effects",
               "visuals": "Rendering the animation", "assemble": "Mixing voice, music and effects",
               "landscape": "Making the 16:9 copy", "edit": "Writing the editor project", "deliver": "Encoding for each platform",
               "qa": "Checking the video", "licence": "Checking licences", "package": "Packaging for publishing"}
DEFAULT_S = {"brain": 60.0, "stage": 30.0}


class LineClock:
    """When each line of a job log was first seen. One per job, kept by the GUI between polls."""

    def __init__(self):
        self.times: list[float] = []

    def stamp(self, n_lines: int, mtime: float, now: float) -> list[float]:
        if len(self.times) < n_lines:
            first = not self.times
            self.times += [mtime if first else now] * (n_lines - len(self.times))
        return self.times[:n_lines]


def stage_timeline(text: str, times: list[float], now: float, live: bool) -> list[dict]:
    """Every stage the job log announced, in order, with how long it took: [{lesson, lang, stage, label, state,
    start, seconds}]. state: active (running now), done, cached (up to date), failed, planned (--dry-run), or
    stopped (the job ended while it ran). A stage ends when the next stage line appears."""
    rows: list[dict] = []
    open_row = None
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = STAGE_LINE.match(ln.strip())
        if not m:
            continue
        t = times[i] if i < len(times) else now
        key = (m["lesson"], m["lang"], m["stage"])
        if open_row is not None:
            open_row["seconds"] = round(max(0.0, t - open_row["start"]), 1)
            if (open_row["lesson"], open_row["lang"], open_row["stage"]) == key and m["state"].startswith("FAILED"):
                open_row.update(state="failed", detail=m["state"][6:].strip(" :")[:300])
                open_row = None
                continue
            open_row["state"] = "done"
            open_row = None
        state = {"running": "active", "up to date": "cached", "would run": "planned"}.get(m["state"], "failed")
        row = {"lesson": m["lesson"], "lang": m["lang"], "stage": m["stage"],
               "label": STAGE_LABEL.get(m["stage"], m["stage"]), "state": state, "start": round(t, 1),
               "seconds": 0.0}
        if state == "failed":
            row["detail"] = m["state"][6:].strip(" :")[:300]
        rows.append(row)
        if state == "active":
            open_row = row
    if open_row is not None:
        end = now if live else (times[-1] if times else now)
        open_row["seconds"] = round(max(0.0, end - open_row["start"]), 1)
        if not live:
            open_row["state"] = "stopped"
    return rows


def history(path: Path | None = None, last: int = 12) -> dict:
    """Typical seconds from data/metrics.jsonl: model calls by (role, backend, model) and (role, backend), stages by
    name. Calls under a second are left out (tests, cached replies)."""
    path = path or config.ROOT / "data" / "metrics.jsonl"
    calls: dict[tuple, list[float]] = {}
    stages: dict[str, list[float]] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[-4000:]
    except OSError:
        lines = []
    for ln in lines:
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        s = float(d.get("seconds") or 0)
        if d.get("kind") == "llm" and s >= 1:
            for k in ((d.get("role"), d.get("backend"), d.get("model")), (d.get("role"), d.get("backend"))):
                calls.setdefault(k, []).append(s)
        elif d.get("kind") == "stage" and s >= 0.5 and d.get("ok", True):
            stages.setdefault(d.get("stage"), []).append(s)
    med = lambda v: statistics.median(v[-last:])                          # noqa: E731
    return {"calls": {k: med(v) for k, v in calls.items()}, "stages": {k: med(v) for k, v in stages.items()}}


def estimate(elapsed: float, typical: float) -> float:
    """Progress from time alone: linear to 90 % at the typical time, then creeping towards 99 %."""
    import math
    r = max(0.0, elapsed) / max(typical, 1.0)
    return 0.9 * r if r <= 1 else min(0.99, 0.9 + 0.09 * (1 - math.exp(-(r - 1))))


def _topic_dir(args: list[str], text: str) -> Path | None:
    for a in args:
        m = re.search(r"topics[\\/]+([a-z0-9-]+)", str(a))
        if m:
            return config.ROOT / "topics" / m.group(1)
    m = re.search(r"topics[\\/]+([a-z0-9-]+)[\\/]+plan\.json", text)
    if m:
        return config.ROOT / "topics" / m.group(1)
    if "--slug" in args and args.index("--slug") + 1 < len(args):
        return config.ROOT / "topics" / args[args.index("--slug") + 1]
    return None


def _opt(args: list[str], flag: str) -> list[str]:
    if flag not in args:
        return []
    out = []
    for a in args[args.index(flag) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


def _mmss(s: float) -> str:
    s = int(max(0, s))
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def summarize(job: dict, text: str, times: list[float], now: float, hist: dict, probe=None) -> dict:
    """The progress view of one job. job: the Store row (title, args, status, started). text: its log.
    times: when each log line appeared (LineClock). hist: history(). probe(kind, **where) -> optional real counts
    (see `probe` below); None in tests."""
    args = [str(a) for a in job.get("args") or []]
    kind = args[0] if args else ""
    lines = text.splitlines()
    t_of = lambda i: times[i] if i < len(times) else now                 # noqa: E731
    started = float(job.get("started") or (times[0] if times else now))
    out = {"id": job.get("id"), "title": job.get("title"), "status": job.get("status"), "kind": kind,
           "elapsed_s": round(now - started, 1), "current": "", "steps": [], "models": [], "overall": None}
    models: dict[str, dict] = {}

    def row(rid, engine="", state="idle", progress=None, detail="", estimated=False):
        r = models.setdefault(rid, {"id": rid, "label": ROWS.get(rid, rid), "engine": engine, "state": "idle",
                                    "progress": None, "detail": "", "estimated": False})
        if engine:
            r["engine"] = engine
        r.update(state=state, progress=progress, detail=detail, estimated=estimated)
        return r

    # ------------------------------------------------------------------ install jobs
    if kind == "install":
        from . import installers
        ids = [a for a in args[1:] if not a.startswith("--")]
        heads = [i for i, ln in enumerate(lines) if INSTALL_HEAD.match(ln)]
        for n, iid in enumerate(ids):
            inst = installers.INSTALLERS.get(iid, {"name": iid, "steps": []})
            total = max(1, len(inst["steps"]))
            if n >= len(heads):
                out["steps"].append({"id": iid, "label": iid, "state": "pending"})
                row(f"install:{iid}", inst["name"], "idle", 0.0, "waiting")
                continue
            end = heads[n + 1] if n + 1 < len(heads) else len(lines)
            block = lines[heads[n]:end]
            ran = sum(1 for ln in block if ln.startswith("$ "))
            failed = any("failed (exit" in ln or "could not start" in ln for ln in block)
            finished = n + 1 < len(heads) or any(ln.startswith("installed:") for ln in lines)
            state = "failed" if failed else "done" if finished else "active"
            out["steps"].append({"id": iid, "label": iid, "state": state})
            prog = 1.0 if state == "done" else (ran - 1 + 0.5) / total if ran else 0.0
            row(f"install:{iid}", inst["name"], state, round(min(prog, 1.0), 3),
                f"step {max(ran, 1)} of {total}" if state == "active" else state)
            if state == "active":
                out["current"] = f"Installing {inst['name']} (step {max(ran, 1)} of {total})"
        for r in models.values():
            r["label"] = "Install"
        done = sum(1 for s in out["steps"] if s["state"] == "done")
        act = [r["progress"] or 0 for r in models.values() if r["state"] == "active"]
        out["overall"] = round((done + sum(act)) / max(1, len(ids)), 3)
        out["models"] = list(models.values())
        return out

    # ------------------------------------------------------------------ brain (vc new, vc write, chat...)
    langs = _opt(args, "--lang") or []
    steps: list[dict] = []
    if kind in ("new", "plan"):
        steps.append({"id": "plan", "label": "Plan", "state": "pending"})
    if kind in ("new", "write"):
        for lg in langs or ["en"]:
            steps.append({"id": f"write:{lg}", "label": f"Script {lg.upper()}", "state": "pending"})
    from .build import STAGES
    only = _opt(args, "--stage")
    if kind in ("new", "build", "retake"):
        steps += [{"id": s, "label": s, "state": "pending"} for s in STAGES if not only or s in only]
    by_id = {s["id"]: s for s in steps}

    ask = None                                   # the model call still waiting for its answer: (line index, match)
    calls = 0
    writing_lang, revision, current_lesson = None, None, None
    stage_now = None                             # (line index, lesson, lang, stage)
    last_stage = None                            # the newest stage line of any kind: (lesson, lang, stage, state)
    seen_stage = False
    for i, ln in enumerate(lines):
        if PLANNING.match(ln) and "plan" in by_id:
            by_id["plan"]["state"] = "active"
        m = WRITING.match(ln)
        if m:
            if "plan" in by_id:
                by_id["plan"]["state"] = "done"
            for s in steps:
                if s["id"].startswith("write:") and s["state"] == "active":
                    s["state"] = "done"
            writing_lang, revision, current_lesson = m["lang"], None, m["lesson"]
            st = by_id.get(f"write:{m['lang']}")
            if st:
                st["state"] = "active"
            continue
        m = REVISION.match(ln)
        if m:
            revision = ("revision", int(m["r"]), int(m["n"]))
            continue
        if REVIEWER.match(ln):
            revision = ("review",)
            continue
        m = BRAIN_ASK.match(ln)
        if m:
            ask = (i, m)
            continue
        if BRAIN_DONE.match(ln):
            ask, calls = None, calls + 1
            continue
        if BRAIN_FAIL.match(ln):
            ask = None
            continue
        m = STAGE_LINE.match(ln)
        if m:
            if not seen_stage:
                for s in steps:
                    if s["state"] in ("active", "pending") and (s["id"] == "plan" or s["id"].startswith("write:")):
                        s["state"] = "done"
                seen_stage = True
            st = by_id.get(m["stage"])
            for s in steps:                                 # build runs stage by stage: earlier stages are finished
                if s is st:
                    break
                if s["id"] in STAGES and s["state"] == "active":
                    s["state"] = "done"
            if st:
                if m["state"].startswith("FAILED"):
                    st["state"] = "failed"
                elif m["state"] == "running":
                    st["state"] = "active" if st["state"] != "failed" else "failed"
                    stage_now = (i, m["lesson"], m["lang"], m["stage"])
                elif st["state"] == "pending":
                    st["state"] = "done"                    # up to date: cached
            current_lesson = m["lesson"]
            last_stage = (m["lesson"], m["lang"], m["stage"], m["state"])
    final = job.get("status") not in ("running", "cancelling", "queued")
    if final:
        for s in steps:
            if s["state"] == "active":
                s["state"] = "done" if job.get("status") == "done" else "failed"
            elif s["state"] == "pending" and job.get("status") == "done" and any(x["state"] == "done" for x in steps):
                s["state"] = "skipped"

    # brain row
    brain_seen = calls or ask
    if ask is not None and not final:
        i, m = ask
        el = now - t_of(i)
        typ = (hist["calls"].get((m["role"], m["backend"], m["model"])) or hist["calls"].get((m["role"], m["backend"]))
               or DEFAULT_S["brain"])
        what = {"planner": "planning the lessons", "writer": "writing the script", "reviewer": "fact-checking"}.get(
            m["role"], m["role"])
        rev = (f" · revision {revision[1]} of 3 ({revision[2]} problems)" if revision and revision[0] == "revision"
               else " · fixing what the reviewer flagged" if revision and revision[0] == "review" else "")
        row("brain", f"{m['backend']} · {m['model']}", "active", round(estimate(el, typ), 3),
            f"{what}{rev} · {_mmss(el)} (usually ~{_mmss(typ)})", estimated=True)
        lang_txt = {"en": "English", "es": "Spanish"}.get(writing_lang or "", writing_lang or "")
        out["current"] = (f"{what.capitalize()}" + (f" ({lang_txt})" if m["role"] != "planner" and lang_txt else "")
                          + rev)
    elif brain_seen:
        row("brain", "", "done", 1.0, f"{calls} call{'s' if calls != 1 else ''} answered")

    # stage rows
    if stage_now is not None and last_stage and last_stage[2] != stage_now[3]:
        stage_now = None                          # that stage finished; a later one was only checked
    if stage_now is not None and not final:
        i, lesson, lang, stage = stage_now
        el = now - t_of(i)
        typ = hist["stages"].get(stage) or DEFAULT_S["stage"]
        rid = STAGE_MODEL.get(stage, "mix")
        real = probe("stage", lesson=lesson, lang=lang, stage=stage, since=t_of(i)) if probe else None
        engine = (real or {}).get("engine", "")
        if real and real.get("total"):
            done_n, total = real["done"], real["total"]
            row(rid, engine, "active", round(min(1.0, done_n / total), 3),
                f"{real.get('unit', 'item')} {min(done_n + 1, total)} of {total} · {_mmss(el)}")
        else:
            row(rid, engine, "active", round(estimate(el, typ), 3), f"{_mmss(el)} (usually ~{_mmss(typ)})", estimated=True)
        out["current"] = f"{STAGE_LABEL.get(stage, stage)} · {lesson} {lang.upper()}"
    for s in steps:                                          # finished stages fill their rows
        if s["id"] in STAGE_MODEL and s["state"] in ("done", "failed"):
            rid = STAGE_MODEL[s["id"]]
            if models.get(rid, {}).get("state") != "active":
                row(rid, models.get(rid, {}).get("engine", ""), s["state"], 1.0 if s["state"] == "done" else None, s["state"])
    if probe:
        for rid, eng in (probe("engines") or {}).items():
            r = models.get(rid)
            if r is not None and not r["engine"]:
                r["engine"] = eng
            elif r is None and rid in ("voice", "music", "visuals") and kind in ("new", "build"):
                row(rid, eng, "idle", 0.0, "waiting")

    if final:
        out["current"] = {"done": "Finished", "failed": "Stopped with an error", "cancelled": "Cancelled"}.get(
            job.get("status"), job.get("status") or "")
    elif not out["current"] and last_stage and last_stage[3] != "running":
        out["current"] = f"Checking what changed · {last_stage[2]} is up to date · {last_stage[0]} {last_stage[1].upper()}"
    elif not out["current"]:
        tail = [ln.strip() for ln in lines if ln.strip()]
        out["current"] = tail[-1][:140] if tail else "Starting"
    if steps:
        done = sum(1 for s in steps if s["state"] in ("done", "skipped"))
        act = 0.0
        for s in steps:
            if s["state"] == "active":
                rid = "brain" if s["id"] == "plan" or s["id"].startswith("write:") else STAGE_MODEL.get(s["id"])
                act += (models.get(rid) or {}).get("progress") or 0.0
        out["overall"] = round(min(1.0, (done + act) / len(steps)), 3)
    out["steps"] = steps
    order = list(ROWS)
    out["models"] = sorted(models.values(), key=lambda r: order.index(r["id"]) if r["id"] in order else 99)
    return out


def probe(kind: str, topic: Path | None = None, **w):
    """Real counts from the lesson being built, and the engine names from the config."""
    cfg = config.load()
    if kind == "engines":
        b = cfg.get("brain", {})
        eng = cfg.get("engines", {})
        return {"voice": {"drama3": "Drama 3"}.get(eng.get("voice", {}).get("default"), eng.get("voice", {}).get("default", "")),
                "music": {"ace-step-1.5": "ACE-Step 1.5"}.get(eng.get("music", {}).get("default"), eng.get("music", {}).get("default", "")),
                "visuals": "Manim " + str(eng.get("visuals", {}).get("manim", {}).get("version", "")),
                "mix": "ffmpeg", "check": "faster-whisper + QA", "sfx": "library, then generated",
                "brain": (b.get("chain") or [""])[0]}
    if kind != "stage" or topic is None:
        return None
    lesson, lang, stage, since = w["lesson"], w["lang"], w["stage"], float(w.get("since", 0))
    ldir = topic / "lessons" / lesson
    try:
        segs = json.loads((ldir / f"script.{lang}.json").read_text(encoding="utf-8-sig")).get("segments", [])
    except (OSError, ValueError):
        segs = []
    if stage == "visuals":
        log = ldir / "build" / lang / "logs" / "visuals.log"
        try:
            hits = SEGMENT.findall(log.read_text(encoding="utf-8", errors="replace")[-20000:])
        except OSError:
            hits = []
        if hits:
            i, n = map(int, hits[-1])
            return {"done": i - 1, "total": n, "unit": "segment"}
        return {"done": 0, "total": len(segs), "unit": "segment"} if segs and log.exists() and log.stat().st_mtime >= since - 1 else None
    if stage == "voice" and segs:
        vd = ldir / "voice" / lang
        made = [p for p in vd.glob("s*.wav") if ".prev-" not in p.name and p.stat().st_mtime >= since - 1] if vd.exists() else []
        return {"done": len(made), "total": len(segs), "unit": "line"} if made else None
    return None
