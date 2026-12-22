#!/usr/bin/env python3
"""Local GUI for the video pipeline (M6 v1). Standard library only.

    python pipeline/gui/server.py            -> http://127.0.0.1:8765

Panels: new topic (topic, lessons, length preset, platforms, languages, your note), job queue with
live log, topics -> lessons -> video previews and stage status, spot-check queue (approve / needs fix /
reject), chat with the brain (Claude CLI, local fallback), main settings.
Binds to 127.0.0.1 only. The GUI runs pipeline commands (vc.py), never arbitrary shell commands.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent
ROOT = PIPE.parent
sys.path.insert(0, str(PIPE))

from core import config, jobs, proc  # noqa: E402

JOBS_DIR = Path(os.environ.get("VC_GUI_JOBS") or ROOT / ".zwork" / "jobs")   # VC_GUI_JOBS: a test GUI
_STORE: "jobs.Store | None" = None
RUNNING: dict[str, "proc.Tree"] = {}               # job id -> its process tree, while it runs
WAKE = threading.Event()
CLAIM = threading.Lock()                           # held while the worker picks a job, so a reload can't race it
STOP = threading.Event()                           # set by a reload: the worker picks no new job
BUSY = {"job": None}                               # the job the worker is running, if any
PAUSE = {"until": 0.0, "why": ""}                  # the queue waits (Claude plan limit) until this time


def store() -> "jobs.Store":
    global _STORE
    if _STORE is None:
        _STORE = jobs.Store(JOBS_DIR / "jobs.db")
    return _STORE


# ----------------------------------------------------------------------------- jobs (one at a time, kept on disk)
def enqueue(title: str, args: list[str], after: float | None = None) -> str:
    """Add a job at the end of the queue; after: not before this time (topics scheduler "start at")."""
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    jid = store().add(title, args, JOBS_DIR, after=after)["id"]
    WAKE.set()
    return jid


def worker():
    """One job at a time, from the job table. An error in one job is logged on that job; the worker keeps going."""
    while True:
        wait = PAUSE["until"] - time.time()
        if wait > 0:                                  # Claude limit: start nothing until it resets
            WAKE.wait(min(wait, 30))
            WAKE.clear()
            if STOP.is_set():
                return
            continue
        with CLAIM:
            if STOP.is_set():
                return
            job = store().claim_next()
            BUSY["job"] = job and job["id"]
        if not job:
            WAKE.wait(2)
            WAKE.clear()
            continue
        try:
            _run_job(job)
            after_quota(job)
        except Exception as e:                                           # noqa: BLE001 - keep the queue alive
            store().update(job["id"], status="failed", error=str(e)[:500], finished=time.time())
            try:
                with open(job["log"], "a", encoding="utf-8") as fh:
                    fh.write(f"\nGUI worker error: {e}\n")
            except OSError:
                pass
        finally:
            BUSY["job"] = None


def after_quota(job: dict, now: float | None = None) -> dict | None:
    """A job that failed because the Claude plan limit was reached is not lost and doesn't fail the jobs after
    it: it is queued again first (as a carry-on, so finished steps are kept) and the queue pauses until the
    reset time the Claude CLI printed. Returns the new job, or None."""
    from core import quota
    j = store().get(job["id"])
    if not j or j["status"] != "failed":
        return None
    try:
        text = "\n".join(Path(j["log"]).read_text(encoding="utf-8", errors="replace").splitlines()[-400:])
    except OSError:
        return None
    if not quota.hit(text):
        return None
    now = time.time() if now is None else now
    until = quota.resume_at(text, now)
    title, args = carry_on(j) or (j["title"], j["args"])
    new = store().add_first(f"{title} (after the Claude limit)", args, JOBS_DIR)
    at = time.strftime("%H:%M", time.localtime(until))
    store().update(j["id"], error=f"stopped by the Claude plan limit; the queue waits until {at} and then runs it "
                                  f"again as job {new['id']} (finished steps are kept)")
    PAUSE.update(until=until, why=f"Claude plan limit reached; the queue starts again at {at}")
    return new


def resume_queue() -> dict:
    """The owner's "start now" on a paused queue (the limit reset early, or another brain is set up)."""
    PAUSE.update(until=0.0, why="")
    WAKE.set()
    return {"ok": True}


def _run_job(job: dict) -> None:
    with open(job["log"], "w", encoding="utf-8") as fh:
        cmd = [sys.executable, "-u", str(PIPE / "vc.py"), *job["args"]]
        fh.write("$ vc " + " ".join(job["args"]) + "\n")
        fh.flush()
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        tree = proc.Tree(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=env,
                         survive_close=bool(job["args"]) and job["args"][0] in jobs.SURVIVE_CLOSE)
        RUNNING[job["id"]] = tree
        try:
            store().update(job["id"], pid=tree.pid)
            if (store().get(job["id"]) or {}).get("status") == "cancelling":   # cancelled while starting
                tree.kill()
            code = tree.wait()
        finally:
            RUNNING.pop(job["id"], None)
            tree.close()
    cancelled = (store().get(job["id"]) or {}).get("status") == "cancelling"
    store().update(job["id"], code=code, finished=time.time(),
                   status="cancelled" if cancelled else ("done" if code == 0 else "failed"))


def cancel(jid: str) -> dict:
    """Queued: never starts. Running: the whole process tree is stopped (Manim, ffmpeg, voice engines too)."""
    st = store()
    if st.set_status_if(jid, ("queued",), "cancelled"):
        st.update(jid, finished=time.time())
        return {"ok": True, "status": "cancelled"}
    if st.set_status_if(jid, ("running",), "cancelling"):
        tree = RUNNING.get(jid)
        if tree:
            tree.kill()
        return {"ok": True, "status": "cancelling"}
    job = st.get(jid)
    return {"ok": False, "status": job and job["status"], "error": "no such job" if not job else "job already finished"}


# ----------------------------------------------------------------------------- state
def _read(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return default


def topics_state() -> list[dict]:
    from core import outbox
    out = []
    ocfg = config.load()
    for tdir in sorted((ROOT / "topics").glob("*/topic.json")):
        tdir = tdir.parent
        topic = _read(tdir / "topic.json", {})
        plan = _read(tdir / "plan.json", {"lessons": []})
        report = _read(tdir / "out" / "report.json", {})
        lessons = []
        for l in plan.get("lessons", []):
            langs = {}
            for lang in topic.get("languages", ["en"]):
                rep = report.get("lessons", {}).get(l["id"], {}).get(lang, {})
                pkg = _read(tdir / "out" / "publish" / f"{l['id']}-{lang}" / "package.json")
                video = tdir / "out" / f"{l['id']}-{lang}.mp4"
                script = _read(tdir / "lessons" / l["id"] / f"script.{lang}.json", {})
                langs[lang] = {
                    "video": f"/files/topics/{tdir.name}/out/{video.name}" if video.exists() else None,
                    "mtime": int(video.stat().st_mtime) if video.exists() else 0,
                    "ok": rep.get("ok"), "warnings": rep.get("warnings", []),
                    "stages": live_stages(tdir, l["id"], lang, {k: v.get("status") for k, v in rep.get("stages", {}).items()}),
                    "errors": [v.get("error", "")[:300] for v in rep.get("stages", {}).values() if v.get("status") == "failed"],
                    "package": pkg, "checks": script.get("checks"), "waiting": rep.get("waiting"),
                    "script_approved": bool(script.get("approved")),
                    "title": (script.get("packaging") or {}).get("title") or script.get("title"),
                    "narration": [s.get("narration") for s in script.get("segments", [])],
                    "hidden": f"{l['id']}|{lang}" in topic.get("hidden_videos", []),
                    "shorts": shorts_made(tdir / "out" / "shorts" / l["id"] / lang),
                    "ready": _rel(outbox.ready_file(ocfg, tdir, l["id"], lang)),
                    "ready_note": outbox.ready_note(ocfg, tdir, l["id"], lang),
                }
            from core import owner_input
            lessons.append({"id": l["id"], "title": l.get("title"), "objective": l.get("objective"),
                            "variation": l.get("variation"), "langs": langs,
                            "owner": {**owner_input.status(tdir / "lessons" / l["id"]),
                                      "entries": owner_input.entries(tdir / "lessons" / l["id"])[-5:]}})
        spot = (tdir / "out" / "publish" / "SPOT-CHECK.md")
        out.append({"slug": tdir.name, "topic": topic.get("topic", tdir.name), "languages": topic.get("languages"),
                    "script_review": bool(topic.get("script_review")),
                    "profiles": topic.get("profiles"), "note": topic.get("creator_note"), "lessons": lessons,
                    "report": {"ok": report.get("ok"), "finished": report.get("finished"), "minutes": report.get("minutes")},
                    "spotcheck": spot.read_text(encoding="utf-8") if spot.exists() else None,
                    "long": long_videos(tdir, topic.get("languages", ["en"])),
                    "output": outbox.topic_folder(ocfg, tdir).is_dir()})
    return out


def _rel(p: Path | None) -> str | None:
    """A path for the GUI: relative to the project when it is inside it."""
    if p is None:
        return None
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def live_stages(tdir: Path, lesson: str, lang: str, report_stages: dict) -> dict:
    """Stage status while a build runs (vc build in the GUI or from a .bat): a stage's stamp means done, a log
    written after its stamp and touched in the last 15 min means running now. The finished report wins when
    it is newer than everything else."""
    from core.build import STAGES
    b = tdir / "lessons" / lesson / "build" / lang
    rep_t = (tdir / "out" / "report.json").stat().st_mtime if (tdir / "out" / "report.json").exists() else 0
    out, now = {}, time.time()
    for st in STAGES:
        stamp, logf = b / ".stamps" / f"{st}.json", b / "logs" / f"{st}.log"
        s_t = stamp.stat().st_mtime if stamp.exists() else 0
        l_t = logf.stat().st_mtime if logf.exists() else 0
        if report_stages.get(st) and rep_t >= max(s_t, l_t):
            out[st] = report_stages[st]
        elif l_t > s_t and now - l_t < 900:
            out[st] = "running"
        elif l_t > s_t:
            out[st] = "failed"
        elif s_t:
            out[st] = "done"
    return out


ART = {"render": "render.mp4", "master": "master.mp4", "music": "music.wav",
       "stem_voice": "stems/voice.wav", "stem_demos": "stems/demos.wav", "stem_sfx": "stems/sfx.wav",
       "stem_music": "stems/music.wav", "filmcraft": "edit/filmcraft.mp4"}


def lesson_detail(slug: str, lesson: str, lang: str) -> dict:
    """Everything a lesson x language has produced so far, for the GUI's detail view."""
    slug, lesson, lang = _ids(slug, lesson, lang)
    tdir = ROOT / "topics" / slug
    ldir = tdir / "lessons" / lesson
    b = ldir / "build" / lang
    if not ldir.is_dir() or ".." in (slug + lesson + lang):
        raise ValueError("no such lesson")
    url = lambda p: f"/files/{p.relative_to(ROOT).as_posix()}?v={int(p.stat().st_mtime)}"   # noqa: E731
    script = _read(ldir / f"script.{lang}.json", {})
    vcheck = _read(b / "voice-check.json", {}).get("lines", {})
    lines = []
    for sg in script.get("segments", []):
        w = b / "voice" / f"{sg['id']}.wav"          # the paced take: what the video uses
        w = w if w.exists() else None
        dw = b / "demo" / f"{sg['id']}.wav"
        lines.append({"id": sg["id"], "narration": sg.get("narration"), "visual": (sg.get("visual") or {}).get("type"),
                      "sfx": sg.get("sfx"), "cite": sg.get("cite"), "voice": url(w) if w else None,
                      "demo": url(dw) if dw.exists() else None, "asr": vcheck.get(sg["id"])})
    files = {k: url(b / v) for k, v in ART.items() if (b / v).exists()}
    rv = _read(ldir / "review.en.json", {})
    logs = sorted(p.name for p in (b / "logs").glob("*.log")) if (b / "logs").exists() else []
    return {"slug": slug, "lesson": lesson, "lang": lang, "title": script.get("title"), "checks": script.get("checks"),
            "hooks": script.get("hooks"), "packaging": script.get("packaging"), "sources": script.get("sources"),
            "lines": lines, "files": files, "facts": _read(ldir / "facts.json", []),
            "review": [c for c in rv.get("claims", []) if c.get("verdict") != "correct"] if lang == "en" else [],
            "qa": _read(b / "qa.json"), "edit": _read(b / "edit" / "status.json"),
            "project": str(b / "edit" / "lesson.fcproj") if (b / "edit" / "lesson.fcproj").exists() else None,
            "stages": live_stages(tdir, lesson, lang, {}), "logs": logs}


def open_filmcraft(slug: str, lesson: str, lang: str) -> dict:
    slug, lesson, lang = _ids(slug, lesson, lang)
    proj = ROOT / "topics" / slug / "lessons" / lesson / "build" / lang / "edit" / "lesson.fcproj"
    if not proj.exists() or ".." in (slug + lesson + lang):
        raise ValueError("no FilmCraft project for this lesson yet")
    from engines import filmcraft
    cli = filmcraft.find_cli(config.load())
    app = Path(cli).with_name("filmcraft.exe") if cli else None
    if not app or not app.exists():
        raise ValueError("FilmCraft app not found next to filmcraft-cli")
    subprocess.Popen([str(app), str(proj)], cwd=str(proj.parent))
    return {"ok": True, "opened": str(proj)}


def _voice_languages(cfg: dict) -> list[dict]:
    from core import build
    try:
        return build.voice_languages(cfg)
    except (KeyError, TypeError):
        return [{"code": c, "ready": True} for c in cfg.get("languages", [])]


def check_new_topic(cfg: dict, b: dict) -> list[str]:
    """`vc new` arguments for the New topic form, or ValueError with what to fix."""
    topic = str(b.get("topic", "")).strip()
    src = str(b.get("source") or "").strip().strip('"')
    if len(topic) > 200 or not (topic or src):
        raise ValueError("topic required (max 200 characters), or an article to make it from")
    args = ["new", *([topic] if topic else []), "--lessons", str(max(1, min(12, int(b.get("lessons", 3)))))]
    if src:                                        # an article: a web address, or a PDF / text file on this PC
        if re.fullmatch(r"https?://\S{3,2000}", src):
            args += ["--from", src]
        else:
            f = Path(src).expanduser()
            if f.suffix.lower() not in (".pdf", ".txt", ".md", ".html", ".htm") or not f.is_file():
                raise ValueError("article: give a web address (https://...) or the path of a PDF, .txt, .md or .html file")
            args += ["--from", str(f.resolve())]
    if b.get("note"):                              # your angle, or a scheduled batch's custom instructions
        args += ["--note", " ".join(str(b["note"]).split())[:1500]]
    presets = {p.get("id") for p in cfg.get("formats", {}).get("gui_duration_presets", [])}
    if b.get("preset"):
        if b["preset"] not in presets:
            raise ValueError(f"unknown length preset '{b['preset']}'")
        args += ["--preset", str(b["preset"])]
    elif b.get("target_s"):
        args += ["--target-s", str(int(b["target_s"]))]
    if b.get("profiles"):
        known = {k for k, v in cfg["formats"]["platform_profiles"].items() if isinstance(v, dict) and not k.startswith("_")}
        args += ["--profile", *[str(p) for p in b["profiles"] if p in known]]
    if b.get("languages"):
        langs = [l for l in b["languages"] if isinstance(l, str) and re.fullmatch(r"[a-z]{2}", l)]
        ready = {v["code"] for v in _voice_languages(cfg) if v["ready"]}
        missing = [l for l in langs if l not in ready]
        if missing:
            raise ValueError(f"no narrator voice yet for {', '.join(missing)}; make one first with "
                             f"vc narrator --lang {missing[0]} --candidates 5, then --pick N")
        args += ["--lang", *langs]
    if b.get("series") and re.fullmatch(r"[a-z0-9_-]{1,40}", str(b["series"])):
        args += ["--series", str(b["series"])]
    if b.get("style"):                                    # animation style: only one this PC can render
        from visuals import styles
        st = {c["id"]: c for c in styles.choices(cfg)}
        if b["style"] not in st:
            raise ValueError(f"unknown animation style '{b['style']}'")
        if not st[b["style"]]["ready"]:
            raise ValueError(st[b["style"]]["why"])
        args += ["--style", str(b["style"])]
    if b.get("search_question"):
        args += ["--search-question", str(b["search_question"])[:200]]
    if b.get("review_script"):
        args += ["--review-script"]
    if b.get("scripts_only"):                             # topics scheduler: plan + write, nothing rendered
        args += ["--scripts-only"]
    if b.get("guide"):
        from brain import topic_guides
        gid = str(b["guide"])
        if not topic_guides.ID_RE.match(gid) or not topic_guides.path(gid).exists():
            raise ValueError(f"unknown topic guide '{gid}'")
        args += ["--guide", gid]
    return args


# ----------------------------------------------------------------------------- topics scheduler (Topics tab)
def _batch_jobs() -> list[dict]:
    """Waiting batches of scripts, in queue order (they share the GUI queue with every other job)."""
    out = []
    for n, j in enumerate(store().queued(), 1):
        args = [str(a) for a in j["args"]]
        if "--scripts-only" in args:
            out.append({"id": j["id"], "title": j["title"], "place": n, "after": j.get("after"),
                        "slug": _job_topic(args[1:] if args[:1] == ["--local"] else args)})
    return out


def _taken_slugs() -> set[str]:
    """Topic folders that waiting jobs will make: a new batch never picks one of them."""
    taken = set()
    for j in store().queued():
        args = [str(a) for a in j["args"]]
        if "--slug" in args:
            taken.add(args[args.index("--slug") + 1])
    return taken


def topics_catalog() -> dict:
    """The Topics tab: every topic that can be queued as a batch of scripts, and the batches waiting."""
    from core import topic_schedule
    cat = topic_schedule.catalog(config.load())
    return {**cat, "waiting": _batch_jobs(), "max_instructions": topic_schedule.MAX_INSTRUCTIONS,
            "max_ahead_days": topic_schedule.MAX_AHEAD_DAYS}


def topic_batch(b: dict, now: float | None = None) -> dict:
    """Queue one batch of scripts (or, with preview, only show the command and the folder it would make)."""
    from core import topic_schedule
    bt = topic_schedule.make_batch(config.load(), b, check_new_topic, taken=_taken_slugs(), now=now)
    out = {"title": bt["title"], "slug": bt["slug"], "after": bt["after"], "command": "vc " + " ".join(bt["args"])}
    if b.get("preview"):
        return {**out, "preview": True}
    jid = enqueue(bt["title"], bt["args"], after=bt["after"])
    place = next((n for n, j in enumerate(store().queued(), 1) if j["id"] == jid), None)
    return {**out, "job": jid, "place": place}


def topic_list(b: dict) -> dict:
    """Add a topic to the list, or take one you added off it."""
    from core import topic_schedule
    if b.get("action") == "add":
        topic_schedule.save_mine(b)
    elif b.get("action") == "remove":
        if not topic_schedule.remove_mine(str(b.get("id", ""))):
            raise ValueError("only topics you added (My topics) can be removed")
    else:
        raise ValueError("action: add or remove")
    return topics_catalog()


def job_after(b: dict) -> dict:
    """New start time for a waiting job: start_at HH:MM / YYYY-MM-DDTHH:MM, or empty for "when its turn comes"."""
    from core import topic_schedule
    after = topic_schedule.start_time(b.get("start_at"))
    if not store().set_after(str(b.get("id", "")), after):
        raise ValueError("only a waiting job can get a start time (this one has started or ended)")
    WAKE.set()
    return {"ok": True, "after": after}


# ----------------------------------------------------------------------------- topic guides
def guides_state() -> dict:
    from brain import topic_guides
    return {"guides": topic_guides.list_guides(), "template": topic_guides.template(), "default": topic_guides.DEFAULT}


def guide_text(gid: str) -> dict:
    from brain import topic_guides
    f = topic_guides.path(gid)                                  # ValueError on a bad id
    if not f.exists():
        raise ValueError(f"no guide '{gid}'")
    return {"id": gid, "markdown": f.read_text(encoding="utf-8-sig")}


def save_guide(b: dict) -> dict:
    """Save a guide the owner wrote or edited (the earlier version is kept in .zwork/topic-guides-kept/)."""
    from brain import topic_guides
    gid = str(b.get("id", "")).strip().lower()
    p = topic_guides.save(gid, str(b.get("markdown", "")))
    return {"ok": True, "id": gid, "path": str(p.relative_to(ROOT))}


def draft_guide(b: dict) -> dict:
    """The brain drafts a guide for a subject; nothing is saved until the owner presses Save."""
    from brain import topic_guides
    try:
        return topic_guides.draft(config.load(), str(b.get("subject", ""))[:200], log=lambda *_: None)
    except ValueError:
        raise
    except Exception as e:                                       # noqa: BLE001 - no model reachable
        return {"error": f"no model reachable: {str(e).splitlines()[0][:200]}"}


BRAIN_ORDERS = {
    "claude-cli": ["claude-cli", "lmstudio", "ollama"],                     # Claude Code on the owner's plan; never the API
    "claude": ["claude-cli", "claude-sdk", "cloud", "lmstudio", "ollama"],   # Claude first, then the paid API key
    "cloud": ["claude-sdk", "cloud", "claude-cli", "lmstudio", "ollama"],    # the cloud API key first
    "local": ["lmstudio", "claude-cli", "claude-sdk", "cloud", "ollama"],    # LM Studio first, Claude if it is off
    "local-only": ["lmstudio", "ollama"],                                    # never leaves this PC
}
_OLD_ORDERS = {"claude": ["claude-cli", "claude-sdk", "lmstudio", "ollama"],     # chains saved before the cloud API
               "local": ["lmstudio", "claude-cli", "claude-sdk", "ollama"]}


def _brain_order(chain: list) -> str:
    for k, v in (*BRAIN_ORDERS.items(), *_OLD_ORDERS.items()):
        if list(chain) == v:
            return k
    return "claude" if chain and str(chain[0]).startswith("claude") else ("local" if chain else "claude-cli")


_LMS_HOST = re.compile(r"https?://(127\.0\.0\.1|localhost|\[::1\]|[\w-]+|[\w.-]+\.(local|lan|home)|192\.168\.\d+\.\d+"
                       r"|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d{2,5})?", re.I)


def _lmstudio_host(value) -> str:
    """'' or the LM Studio server root on this PC or the home network ('/v1' and a missing http:// are fine)."""
    from brain import llm
    h = llm.normalize_lmstudio_host(value)
    if h and not _LMS_HOST.fullmatch(h):
        raise ValueError("LM Studio address must look like http://127.0.0.1:1234 (this PC or your home network)")
    return h


def _lmstudio_model(value) -> str:
    m = str(value or "").strip()
    if m and not re.fullmatch(r"[\w.:@/+-]{1,200}", m):
        raise ValueError("LM Studio model id: letters, digits and . : @ / + - _ only")
    return m


def _cloud_fields(body: dict) -> dict:
    """Provider, model and address of the cloud AI API as typed in Settings > Brain, checked."""
    from core import apikeys
    out = {}
    if "cloud_provider" in body:
        prov = str(body["cloud_provider"] or "").strip()
        if prov and prov not in apikeys.PROVIDERS:
            raise ValueError("unknown cloud provider")
        out["provider"] = prov or None
    if "cloud_model" in body:
        m = str(body["cloud_model"] or "").strip()
        if m and not re.fullmatch(r"[\w.:@/+-]{1,200}", m):
            raise ValueError("cloud model id: letters, digits and . : @ / + - _ only")
        out["model"] = m or None
    if "cloud_base_url" in body:
        u = str(body["cloud_base_url"] or "").strip().rstrip("/")
        if u and not (re.fullmatch(r"https://[\w.-]+(:\d{2,5})?(/[\w./-]*)?", u) or _LMS_HOST.fullmatch(u.split("/v1")[0])):
            raise ValueError("cloud API address must start with https:// (or be on this PC / your home network)")
        out["base_url"] = u or None
    if "cloud_api_key" in body and str(body["cloud_api_key"] or "").strip():
        k = str(body["cloud_api_key"]).strip()
        if not apikeys._KEY.fullmatch(k):
            raise ValueError("that does not look like an API key (no spaces; 8 to 400 characters)")
        out["key"] = k
    return out


def test_brain(backend: str, host=None, model=None, cloud: dict | None = None) -> dict:
    """One tiny call to one backend, so the owner sees before a job whether it answers. For LM Studio and the
    cloud API, what is typed in Settings is used even before it is saved (a typed key is used once, not stored)."""
    from brain import llm
    if backend not in llm.BACKENDS:
        raise ValueError("unknown backend")
    cfg = config.load()
    b = llm.Brain(cfg, "planner", log=lambda *_: None)
    if backend == "cloud":
        c = _cloud_fields(cloud or {})
        saved = cfg.get("brain", {}).get("cloud") or {}
        prov = c.get("provider", saved.get("provider")) if "provider" in c else saved.get("provider")
        if not prov:
            return {"ok": False, "backend": "cloud", "error": "choose a cloud provider first"}
        if prov == "anthropic":
            backend = "claude-sdk"
        llm.CLOUD.update(provider=prov, base_url=c.get("base_url", saved.get("base_url")),
                         key=c.get("key"), key_for=prov if c.get("key") else None)
        if c.get("model"):
            b.models[backend] = c["model"]
    if backend == "lmstudio":
        if host is not None and _lmstudio_host(host):
            llm.LMSTUDIO["host"] = _lmstudio_host(host)
        if model is not None and _lmstudio_model(model):
            b.models["lmstudio"] = _lmstudio_model(model)
    t0 = time.time()
    try:
        if backend == "lmstudio":
            models = llm.lmstudio_models()
            if not models:
                return {"ok": False, "backend": backend, "error": "LM Studio is running but no model is loaded"}
        text = llm.BACKENDS[backend]('Reply with this JSON only: {"ok": true}', "You reply with JSON only.",
                                     b.models.get(backend), 120, None)
        ok = bool(llm.extract_json(text))
        return {"ok": ok, "backend": backend, "seconds": round(time.time() - t0, 1),
                "model": b.models.get(backend) or (models[0] if backend == "lmstudio" else None)}
    except Exception as e:                                       # noqa: BLE001 - report, never crash the GUI
        return {"ok": False, "backend": backend, "error": str(e).splitlines()[0][:300]}
    finally:
        llm.CLOUD.update(key=None, key_for=None)                 # a typed, unsaved key is used for this test only


def _script_path(slug: str, lesson: str, lang: str) -> Path:
    slug, lesson, lang = _ids(slug, lesson, lang)
    f = ROOT / "topics" / slug / "lessons" / lesson / f"script.{lang}.json"
    if not f.exists():
        raise ValueError("no script for this lesson and language yet")
    return f


def _script_checks(slug: str, lesson: str, lang: str) -> dict:
    from brain import writer
    try:
        rows = writer.check_topic(config.load(), ROOT / "topics" / slug)
    except Exception as e:                                       # noqa: BLE001 - checks are advice, not a gate here
        return {"ok": None, "errors": [], "warnings": [f"checks could not run: {e}"]}
    r = next((r for r in rows if r["lesson"] == lesson and r["lang"] == lang), None) or {}
    return {"ok": r.get("ok"), "errors": r.get("errors", []), "warnings": r.get("warnings", []), "stats": r.get("stats")}


def script_state(slug: str, lesson: str, lang: str) -> dict:
    from core import build
    f = _script_path(slug, lesson, lang)
    sc = json.loads(f.read_text(encoding="utf-8-sig"))
    topic = _read(ROOT / "topics" / slug / "topic.json", {})
    ap = sc.get("approved") or {}
    hist = sorted((f.parent / "history").glob(f"script.{lang}.*.json"), reverse=True)[:10] if (f.parent / "history").exists() else []
    return {"title": sc.get("title"), "review_required": bool(topic.get("script_review")),
            "approved": bool(ap) and ap.get("hash") == build.script_hash(sc), "approved_at": ap.get("at"),
            "lines": [{"id": s["id"], "narration": s.get("narration", ""), "on_screen": s.get("on_screen"),
                       "visual": (s.get("visual") or {}).get("type")} for s in sc.get("segments", [])],
            "checks": _script_checks(slug, lesson, lang), "history": [h.name for h in hist]}


CLOCKS: dict = {}                                     # job id -> progress.LineClock (when each log line appeared)
HIST = {"at": 0.0, "data": None}


def job_progress(jid: str = "") -> dict:
    """The "Now running" card: the running job (or the one asked for), its steps and one bar per model."""
    from core import progress
    jobs = store().recent(20)
    job = next((j for j in jobs if j["id"] == jid), None) if jid else \
        next((j for j in jobs if j["status"] in ("running", "cancelling")), None)
    if not job:
        return {"idle": True, "queued": sum(1 for j in jobs if j["status"] == "queued")}
    f = Path(job["log"])
    text = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    now = time.time()
    clock = CLOCKS.setdefault(job["id"], progress.LineClock())
    times = clock.stamp(len(text.splitlines()), f.stat().st_mtime if f.exists() else now, now)
    if now - HIST["at"] > 30 or HIST["data"] is None:
        HIST.update(at=now, data=progress.history())
    topic = progress._topic_dir([str(a) for a in job["args"]], text)
    out = progress.summarize(job, text, times, now, HIST["data"],
                             probe=lambda kind, **w: progress.probe(kind, topic=topic, **w))
    out["queued"] = sum(1 for j in jobs if j["status"] == "queued")
    for k in [k for k in CLOCKS if k not in {j["id"] for j in jobs}]:
        CLOCKS.pop(k, None)
    return out


def gpu_state(lock: Path | None = None, running: dict | None = None) -> dict:
    """Who holds the GPU lock (.zwork/gpu.lock) now: a GUI job, or a vc command started outside the GUI (a
    terminal or a .bat), which the GUI queue does not see. Held is tested by taking the lock for an instant
    (a waiting build retries every 2 s, so this never holds one up)."""
    lock = lock or ROOT / ".zwork" / "gpu.lock"
    if not lock.exists():
        return {"held": False}
    held = False
    try:
        with open(lock, "a+") as fh:
            fh.seek(0)
            if os.name == "nt":
                import msvcrt
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    held = True
            else:
                import fcntl
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                except OSError:
                    held = True
    except OSError:                              # its first byte is locked: someone holds it
        held = True
    if not held:
        return {"held": False}
    from core import gpulock
    try:
        text = gpulock.who(lock).read_text(encoding="utf-8")
    except OSError:
        text = ""
    m = re.match(r"pid (\d+) since (.+)", text.strip())
    if not m:
        return {"held": True, "who": "a build that started before this GUI version (holder not recorded)"}
    pid = int(m.group(1))
    if not proc.pid_alive(pid):                  # a note left by a build that crashed: the holder is someone else
        return {"held": True, "who": "a build that started before this GUI version (holder not recorded)"}
    jobs_by_pid = {int(j["pid"]): j for j in (running or {}).values() if j.get("pid")}
    job = jobs_by_pid.get(pid)
    return {"held": True, "pid": pid, "since": m.group(2), "job": job and job["id"],
            "who": f"GUI job: {job['title']}" if job else "a vc command started outside the GUI (terminal, .bat or Claude)"}


def _tail(f: Path, n: int = 200, max_bytes: int = 200_000) -> str:
    """The last n lines of a log, reading only its end (logs of long renders get big)."""
    if not f.is_file():
        return ""
    with open(f, "rb") as fh:
        fh.seek(max(0, f.stat().st_size - max_bytes))
        data = fh.read().decode("utf-8", errors="replace")
    return "\n".join(data.splitlines()[-n:])


def queue_view(jobs: list[dict]) -> list[dict]:
    """The GUI job queue, newest first: running, then waiting (with its place in line), then finished ones."""
    waiting = sorted((j for j in jobs if j["status"] == "queued"),
                     key=lambda j: (j.get("pos") if j.get("pos") is not None else j.get("created") or 0, j.get("created") or 0))
    place = {j["id"]: n for n, j in enumerate(waiting, 1)}
    order = {"running": 0, "cancelling": 0, "queued": 1}
    rows = [{"id": j["id"], "title": j.get("title"), "status": j["status"], "place": place.get(j["id"]),
             "created": j.get("created"), "started": j.get("started"), "finished": j.get("finished"),
             "after": j.get("after") if j["status"] == "queued" else None,
             "error": (j.get("error") or "")[:200]} for j in jobs]
    return sorted(rows, key=lambda r: (order.get(r["status"], 2), r["place"] or 0,
                                       -(r["finished"] or r["started"] or r["created"] or 0)))


def job_detail(jid: str = "") -> dict:
    """The progress popup: the job's steps (job_progress), each stage with its time, the console of the stage
    running now (its stage log: the voice model, Manim or Blender output), the job's own log, the queue and
    who holds the GPU."""
    from core import progress
    base = job_progress(jid)
    jobs = store().recent(40)
    out = {**base, "queue": queue_view(jobs), "gpu": gpu_state(running={j["id"]: j for j in jobs
                                                                       if j["status"] in ("running", "cancelling")}),
           "timeline": [], "log": "", "stage_log": None,
           "paused": ({"until": time.strftime("%H:%M", time.localtime(PAUSE["until"])), "why": PAUSE["why"]}
                      if PAUSE["until"] > time.time() else None)}
    job = None if base.get("idle") else next((j for j in jobs if j["id"] == base.get("id")), None)
    if not job:
        return out
    f = Path(job["log"])
    text = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    now = time.time()
    clock = CLOCKS.setdefault(job["id"], progress.LineClock())
    times = clock.stamp(len(text.splitlines()), f.stat().st_mtime if f.exists() else now, now)
    live = job["status"] in ("running", "cancelling")
    out["timeline"] = progress.stage_timeline(text, times, now, live)
    out["log"] = "\n".join(text.splitlines()[-200:])
    topic = progress._topic_dir([str(a) for a in job["args"]], text)
    pick = next((r for r in reversed(out["timeline"]) if r["state"] in ("active", "failed", "stopped")), None)
    if topic and pick:
        sf = topic / "lessons" / pick["lesson"] / "build" / pick["lang"] / "logs" / f"{pick['stage']}.log"
        if sf.resolve().is_relative_to((ROOT / "topics").resolve()):
            out["stage_log"] = {"stage": pick["stage"], "lesson": pick["lesson"], "lang": pick["lang"],
                                "text": _tail(sf)}
    return out


def save_script(b: dict) -> dict:
    """The owner's edits to the spoken lines and title. The old file is kept in history/ first; approving
    records a hash of exactly this text, so a later rewrite needs a new approval. The visuals are untouched."""
    from core import build
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    f = _script_path(slug, lesson, lang)
    raw = f.read_text(encoding="utf-8-sig")
    sc = json.loads(raw)
    lines = b.get("lines") or {}
    if not isinstance(lines, dict):
        raise ValueError("lines must map segment id to text")
    ids = {s["id"] for s in sc.get("segments", [])}
    if set(lines) - ids:
        raise ValueError(f"unknown line(s): {', '.join(sorted(set(lines) - ids))}")
    if b.get("approve") and not b.get("anyway"):        # a picture the renderer can't draw: ask before approving
        from visuals import beats
        bad = beats.check(sc.get("segments", []))
        if bad:
            return {"error": "not approved: some pictures can't be drawn and would show plain text instead",
                    "visual_problems": bad, "needs_confirm": True}
    changed = False
    for s in sc.get("segments", []):
        if s["id"] in lines:
            text = re.sub(r"\s+", " ", str(lines[s["id"]])).strip()
            if not text or len(text) > 1000:
                raise ValueError(f"line {s['id']}: 1 to 1000 characters")
            changed |= text != s.get("narration", "").strip()
            s["narration"] = text
    if b.get("title") is not None:
        t = str(b["title"]).strip()[:200]
        changed |= t != (sc.get("title") or "")
        sc["title"] = t or sc.get("title")
    if b.get("approve"):
        sc["approved"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": build.script_hash(sc), "by": "owner (GUI)"}
    elif changed:
        sc.pop("approved", None)
    if changed or b.get("approve"):
        hist = f.parent / "history"
        hist.mkdir(exist_ok=True)
        (hist / f"script.{lang}.{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(raw, encoding="utf-8")
        f.write_text(json.dumps(sc, indent=2, ensure_ascii=False), encoding="utf-8")
    out = script_state(slug, lesson, lang)
    if b.get("approve") and b.get("build", True):
        out["job"] = enqueue(f"Build {lesson} {lang} (script approved)",
                             ["build", f"topics/{slug}", "--lesson", lesson, "--lang", lang])
    return out


def retake(b: dict) -> dict:
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    ids = [str(x) for x in (b.get("lines") or []) if re.fullmatch(r"[A-Za-z0-9_-]{1,20}", str(x))]
    if not ids:
        raise ValueError("pick a line to voice again")
    return {"job": enqueue(f"Redo voice {lesson} {lang}: {', '.join(ids)}",
                           ["retake", f"topics/{slug}", "--lesson", lesson, "--lang", lang, "--line", *ids])}


# ----------------------------------------------------------------------------- scene board (one scene at a time)
_SEG = re.compile(r"[A-Za-z0-9_-]{1,20}")


def _url(p: Path) -> str:
    return f"/files/{p.relative_to(ROOT).as_posix()}?v={int(p.stat().st_mtime)}"


def board_state(slug: str, lesson: str, lang: str) -> dict:
    """Every scene of a lesson x language: its line, words on screen, full visual beat, where it sits in the
    render (to show its frame), what the renderer would complain about, and its quick preview if one was made."""
    from visuals import beats
    f = _script_path(slug, lesson, lang)
    sc = json.loads(f.read_text(encoding="utf-8-sig"))
    b = f.parent / "build" / lang
    timing = {t["id"]: t for t in (_read(b / "timing.json", {}) or {}).get("segments", [])}
    render = b / "render.mp4"
    out = []
    for sg in sc.get("segments", []):
        prev = b / "board" / f"{sg['id']}.mp4"
        t = timing.get(sg["id"]) or {}
        out.append({"id": sg["id"], "narration": sg.get("narration", ""), "on_screen": sg.get("on_screen") or [],
                    "visual": sg.get("visual") or {}, "start_s": t.get("start_s"), "fit_s": t.get("fit_s"),
                    "problems": beats.check([sg]),
                    "preview": _url(prev) if prev.exists() else None,
                    "preview_stale": prev.exists() and prev.stat().st_mtime < f.stat().st_mtime})
    from core import editor
    others = sorted(x.stem.split(".", 1)[1] for x in f.parent.glob("script.*.json")
                    if x.stem.split(".", 1)[1] != lang and _LANG.fullmatch(x.stem.split(".", 1)[1]))
    return {"slug": slug, "lesson": lesson, "lang": lang, "title": sc.get("title"),
            "voices": [v["name"] for v in editor.voices(lang)], "voice": editor.voice_name(f.parent, lang),
            "other_langs": others,
            "render": _url(render) if render.exists() else None, "segments": out,
            "types": sorted(beats.REQUIRED), "doc": beats.DSL_DOC}


def save_scene(b: dict) -> dict:
    """The owner's change to one scene (line, words on screen, visual beat), then a quick preview of that scene
    or a remake of the lesson video. The old script is kept in history/ first. A beat the renderer can't draw is
    refused unless the owner confirms (it would show plain text). A changed line needs a new approval; choosing
    "remake" is that approval for this edit."""
    from core import build
    from visuals import beats
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    sid = str(b.get("segment", ""))
    if not _SEG.fullmatch(sid):
        raise ValueError("bad segment id")
    action = b.get("action") or "save"
    if action not in ("save", "preview", "remake"):
        raise ValueError("action must be save, preview or remake")
    f = _script_path(slug, lesson, lang)
    raw = f.read_text(encoding="utf-8-sig")
    sc = json.loads(raw)
    seg = next((x for x in sc.get("segments", []) if x.get("id") == sid), None)
    if seg is None:
        raise ValueError(f"no segment {sid}")
    new = json.loads(json.dumps(seg))
    if "narration" in b:
        text = re.sub(r"\s+", " ", str(b["narration"])).strip()
        if not text or len(text) > 1000:
            raise ValueError("the line needs 1 to 1000 characters")
        new["narration"] = text
    if "on_screen" in b:
        words = b["on_screen"] or []
        if not isinstance(words, list) or len(words) > 3 or any(len(str(w)) > 120 for w in words):
            raise ValueError("on screen: up to 3 short lines")
        words = [str(w).strip() for w in words if str(w).strip()]
        if words:
            new["on_screen"] = words
        else:
            new.pop("on_screen", None)
    if "visual" in b:
        v = b["visual"]
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except ValueError as e:
                raise ValueError(f"visual is not valid JSON: {e}") from e
        if not isinstance(v, dict) or len(json.dumps(v)) > 20000:
            raise ValueError("visual must be one beat object (see the DSL list)")
        new["visual"] = v
        notes = beats.repair([new])
    else:
        notes = []
    problems = beats.check([new])
    if problems and not b.get("anyway"):
        return {"error": "this scene can't be drawn as written; it would show plain text instead",
                "visual_problems": problems, "notes": notes, "needs_confirm": True}
    changed = new != seg
    if changed:
        if (new.get("narration") or "").strip() != (seg.get("narration") or "").strip():
            sc.pop("approved", None)                   # a new line needs a new approval
        seg.clear()
        seg.update(new)
    if action == "remake" and not (sc.get("approved") or {}).get("hash") == build.script_hash(sc):
        sc["approved"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": build.script_hash(sc),
                          "by": f"owner (scene board, {sid})"}
        changed = True
    if changed:
        hist = f.parent / "history"
        hist.mkdir(exist_ok=True)
        (hist / f"script.{lang}.{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(raw, encoding="utf-8")
        f.write_text(json.dumps(sc, indent=2, ensure_ascii=False), encoding="utf-8")
    out = board_state(slug, lesson, lang)
    out["notes"] = notes
    if action == "preview":
        out["job"] = enqueue(f"Preview {lesson} {lang} {sid}",
                             ["scene", f"topics/{slug}", "--lesson", lesson, "--lang", lang, "--segment", sid])
    elif action == "remake":
        also = [x for x in (b.get("also") or []) if isinstance(x, str) and _LANG.fullmatch(x) and x != lang]
        also = [x for x in also if (f.parent / f"script.{x}.json").exists()]
        if also:                                       # "redo the Spanish too": that scene is rewritten there first
            out["job"] = enqueue(f"Redo {lesson} scene {sid}: {lang} + {', '.join(also)}",
                                 ["edit", "redo", f"topics/{slug}", "--lesson", lesson, "--lang", lang,
                                  "--segment", sid, "--also", *also])
        else:
            out["job"] = enqueue(f"Remake {lesson} {lang} (scene {sid} changed)",
                                 ["build", f"topics/{slug}", "--lesson", lesson, "--lang", lang])
    return out


def set_voice(b: dict) -> dict:
    """A narrator for the whole video in every language: every line is voiced again, then the video rebuilt."""
    from core import editor
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    name = str(b.get("voice") or "anchor")
    if name != "anchor" and name not in {v["name"] for v in editor.voices(lang)}:
        raise ValueError(f"no narrator '{name}' for {lang}")
    f = _script_path(slug, lesson, lang)
    if not f.exists():
        raise ValueError("no script for that language")
    return {"job": enqueue(f"New voice for {lesson}, every language: {name}",
                           ["edit", "voice", f"topics/{slug}", "--lesson", lesson, "--lang", lang, "--voice", name])}


# ----------------------------------------------------------------------------- Editor tab (waveform + prompts)
VENDOR = HERE / "static" / "vendor"           # wavesurfer.js 8.1.2 (BSD-3-Clause), see vendor/README.md


def editor_state(slug: str, lesson: str, lang: str) -> dict:
    """What the Editor tab draws: the finished video, its waveform peaks, the scenes on it (id, start, end, line,
    beat type, effect), the FilmCraft project's state, narrators, other languages and recent proposals."""
    from core import editor
    from engines import filmcraft
    f = _script_path(slug, lesson, lang)
    ldir, b = f.parent, f.parent / "build" / lang
    sc = json.loads(f.read_text(encoding="utf-8-sig"))
    tim = {t["id"]: t for t in (_read(b / "timing.json", {}) or {}).get("segments", [])}
    master = b / "master.mp4"
    scenes = []
    for sg in sc.get("segments", []):
        t = tim.get(sg["id"]) or {}
        st = t.get("start_s")
        scenes.append({"id": sg["id"], "start": st, "end": None if st is None else round(st + (t.get("fit_s") or 0), 3),
                       "narration": sg.get("narration", ""), "on_screen": sg.get("on_screen") or [],
                       "visual": (sg.get("visual") or {}).get("type"), "sfx": sg.get("sfx")})
    pk = None
    if master.exists():
        try:
            pk = editor.peaks(config.ffmpeg(config.load()), master, b / "edit" / "peaks.json")
        except Exception as e:                                   # noqa: BLE001 - the tab still works without
            pk = {"error": str(e)[:200]}
    proj = b / "edit" / "lesson.fcproj"
    others = sorted(x.stem.split(".", 1)[1] for x in ldir.glob("script.*.json")
                    if x.stem.split(".", 1)[1] != lang and _LANG.fullmatch(x.stem.split(".", 1)[1]))
    recent = []
    for pf in sorted((ldir / editor.EDITS_DIR).glob("*.json"), reverse=True)[:8] if (ldir / editor.EDITS_DIR).is_dir() else []:
        p = _read(pf, {}) or {}
        if p.get("lang") == lang:
            recent.append({"id": p.get("id"), "request": p.get("request"), "note": p.get("note"),
                           "scenes": p.get("scenes"), "applied": p.get("applied")})
    return {"slug": slug, "lesson": lesson, "lang": lang, "title": sc.get("title"),
            "video": _url(master) if master.exists() else None, "peaks": pk, "scenes": scenes,
            "aspects": list(editor.ASPECTS), "voices": [v["name"] for v in editor.voices(lang)],
            "voice": editor.voice_name(ldir, lang), "other_langs": others, "recent": recent,
            "filmcraft": {"project": proj.exists(), "edited": proj.exists() and filmcraft.edited(proj),
                          "app": bool(_filmcraft_app())}}


def edit_ask(b: dict) -> dict:
    """The owner's change in words for the selected part: the brain proposes, nothing is written yet."""
    from core import editor
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    f = _script_path(slug, lesson, lang)
    tim = _read(f.parent / "build" / lang / "timing.json", {}) or {}
    try:
        a, z = float(b.get("start", 0)), float(b.get("end", b.get("start", 0)))
    except (TypeError, ValueError) as e:
        raise ValueError("bad selection") from e
    sids = editor.scenes_in(tim, a, z)
    if not sids:
        raise ValueError("the selection covers no scene (build the video first)")
    aspects = [x for x in (b.get("aspects") or []) if x in editor.ASPECTS]
    return editor.propose(config.load(), f.parent, lang, sids, aspects, str(b.get("prompt") or ""))


def edit_apply(b: dict) -> dict:
    """Apply a proposal: `vc edit apply` writes it, re-reads lines, rewrites the other language if asked and
    rebuilds; only the changed scenes are voiced and rendered again."""
    from core import editor
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    f = _script_path(slug, lesson, lang)
    p = editor.load_proposal(f.parent, str(b.get("id") or ""))
    if p.get("lang") != lang:
        raise ValueError("that proposal is for another language")
    if p.get("applied"):
        raise ValueError("this proposal was already applied")
    also = [x for x in (b.get("also") or []) if isinstance(x, str) and _LANG.fullmatch(x) and x != lang
            and (f.parent / f"script.{x}.json").exists()]
    args = ["edit", "apply", f"topics/{slug}", "--lesson", lesson, "--lang", lang, "--proposal", p["id"]]
    if also:
        args += ["--also", *also]
    if b.get("anyway"):
        args.append("--anyway")
    return {"job": enqueue(f"Edit {lesson} {lang}: {p['request'][:60]}" + (f" (+ {', '.join(also)})" if also else ""), args)}


def _filmcraft_app() -> str | None:
    """FilmCraft's own window (filmcraft.exe), next to the filmcraft-cli the edit stage uses."""
    from engines import filmcraft
    cli = filmcraft.find_cli(config.load())
    app = Path(cli).with_name("filmcraft.exe") if cli else None
    return str(app) if app and app.is_file() else None


def open_in_filmcraft(b: dict) -> dict:
    """Open this lesson's FilmCraft project for hand edits. Edits made there stay: the next build swaps in only
    the scenes that were redone (engines/filmcraft.update_edited)."""
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    proj = ROOT / "topics" / slug / "lessons" / lesson / "build" / lang / "edit" / "lesson.fcproj"
    if not proj.exists():
        raise ValueError("no FilmCraft project yet: build the video (edit stage) first")
    app = _filmcraft_app()
    if not app:
        raise ValueError("FilmCraft is not installed on this PC (engines.editor.filmcraft.cli)")
    subprocess.Popen([app, str(proj)], close_fds=True)
    return {"opened": str(proj)}


# ----------------------------------------------------------------------------- resume a stopped job
RESUMABLE = ("new", "build", "write", "resume")


def resume_topic(job: dict) -> str | None:
    """The topic slug a failed or cancelled job can be resumed on, or None. A `vc new` job made its topic from
    its text (or --slug); an article-only new job (no text) can't be told apart here, so it is not offered."""
    args = [str(x) for x in (job.get("args") or [])]
    if job.get("status") not in ("failed", "cancelled") or not args or args[0] not in RESUMABLE:
        return None
    if args[0] == "new":
        if "--slug" in args:
            slug = args[args.index("--slug") + 1]
        elif len(args) > 1 and not args[1].startswith("--"):
            from brain import writer
            slug = writer.slugify(args[1])
        else:
            return None
    else:
        slug = Path(args[1].replace("\\", "/")).name if len(args) > 1 else ""
    if not re.fullmatch(r"[a-z0-9-]{1,80}", slug) or not (ROOT / "topics" / slug / "plan.json").is_file():
        return None
    return slug


def shorts_made(folder: Path) -> list[dict]:
    """The Shorts already cut into this folder (its shorts.json): title, seconds and a link for each."""
    made = _read(folder / "shorts.json", {}) or {}
    out = []
    for c in made.get("clips", []):
        f = Path(c.get("file", ""))
        if f.is_file() and f.resolve().is_relative_to(ROOT.resolve()):
            out.append({"title": c.get("title"), "seconds": c.get("seconds"),
                        "url": f"/files/{f.resolve().relative_to(ROOT.resolve()).as_posix()}?v={int(f.stat().st_mtime)}"})
    return out


def long_videos(tdir: Path, langs: list) -> dict:
    """The topic's compiled long videos (vc compile) per language, with the Shorts cut from them."""
    out = {}
    for lang in langs:
        f = tdir / "out" / "long" / f"{tdir.name}-{lang}.mp4"
        if f.is_file():
            out[lang] = {"video": f"/files/topics/{tdir.name}/out/long/{f.name}?v={int(f.stat().st_mtime)}",
                         "shorts": shorts_made(tdir / "out" / "shorts" / "long" / lang)}
    return out


def shorts_args(b: dict) -> list[str]:
    """`vc shorts` for one lesson's video, or (no lesson) for the topic's compiled long video."""
    lesson = b.get("lesson") or None
    slug, lesson_id, lang = _ids(b.get("slug"), lesson or "long", b.get("lang"))
    tdir = ROOT / "topics" / slug
    if not (tdir / "plan.json").is_file():
        raise ValueError("no such topic")
    from core import shorts
    shorts.source_of(tdir, lang, lesson)                      # FileNotFoundError -> the page says what's missing
    args = ["shorts", f"topics/{slug}", "--lang", lang]
    if lesson:
        args += ["--lesson", lesson_id]
    if b.get("count"):
        args += ["--count", str(max(1, min(10, int(b["count"]))))]
    return args


def _job_topic(args: list[str]) -> str | None:
    """The topic slug a vc job works on (new: its --slug or its text; build/write/resume/shorts: its folder)."""
    if not args:
        return None
    if args[0] == "new":
        if "--slug" in args:
            return args[args.index("--slug") + 1]
        if len(args) > 1 and not args[1].startswith("--"):
            from brain import writer
            return writer.slugify(args[1])
        return None
    if len(args) > 1 and args[0] in ("build", "write", "resume", "shorts"):
        return Path(args[1].replace("\\", "/")).name or None
    return None


def _flag_values(args: list[str], flag: str) -> list[str]:
    if flag not in args:
        return []
    out = []
    for a in args[args.index(flag) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


def carry_on(job: dict) -> tuple[str, list[str]] | None:
    """After the GUI was closed mid-job: the job that picks it up again (first in the queue), or None.
    A build-type job becomes `vc resume` on its topic (scripts and finished stages are kept; the stage that was
    cut off runs again from its start), limited to the lessons and languages it had. A `vc new` cut off before
    its plan existed, or a Shorts job, runs again as it was. Anything else (installs, publishing, analytics) is
    left for the owner to start again."""
    args = [str(a) for a in job.get("args") or []]
    if not args:
        return None
    if args[0] == "--local":                         # a local-models-only job carries on local-only
        inner = carry_on({**job, "args": args[1:]})
        return (inner[0], ["--local", *inner[1]]) if inner else None
    if args[0] == "shorts":
        return (job.get("title") or "Shorts") + " (carried on)", args
    if args[0] not in RESUMABLE:
        return None
    slug = _job_topic(args)
    planned = bool(slug and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,80}", slug) and (ROOT / "topics" / slug / "plan.json").is_file())
    if planned and (args[0] == "write" or (args[0] == "new" and "--scripts-only" in args)):
        # a script job (vc write, or a scheduled batch of scripts) carries on writing; it never starts a build
        new = ["write", f"topics/{slug}"]
        for flag in ("--lesson", "--lang"):
            vals = _flag_values(args, flag)
            if vals:
                new += [flag, *vals]
        return f"Carry on writing: {slug}", new
    if planned:
        new = ["resume", f"topics/{slug}"]
        for flag in ("--lesson", "--lang"):
            vals = _flag_values(args, flag)
            if vals:
                new += [flag, *vals]
        return f"Carry on: {slug}" + (f" {' '.join(_flag_values(args, '--lesson'))}" if "--lesson" in args else ""), new
    if args[0] == "new":
        return (job.get("title") or "New topic") + " (started again)", args
    return None


# ----------------------------------------------------------------------------- edit and move waiting jobs
def job_form(jid: str) -> dict:
    """What a waiting job's edit form shows: its kind and current values (and, for a one-lesson build whose
    script isn't written yet, that lesson's brief from plan.json)."""
    job = store().get(str(jid))
    if not job:
        raise ValueError("no such job")
    args = [str(a) for a in job["args"]]
    kind = args[0] if args else ""
    out = {"id": job["id"], "title": job["title"], "status": job["status"], "kind": kind, "editable": False,
           "command": "vc " + " ".join(args), "after": job.get("after")}
    if job["status"] != "queued":
        return out
    if kind == "new":
        topic = args[1] if len(args) > 1 and not args[1].startswith("--") else ""
        one = lambda f: (_flag_values(args, f) or [""])[0]                       # noqa: E731
        out.update(editable=True, fields={
            "topic": topic, "source": one("--from"), "lessons": int(one("--lessons") or 3), "note": one("--note"),
            "preset": one("--preset"), "target_s": int(one("--target-s") or 0) or "",
            "profiles": _flag_values(args, "--profile"), "languages": _flag_values(args, "--lang"),
            "series": one("--series"), "search_question": one("--search-question"),
            "review_script": "--review-script" in args, "guide": one("--guide"), "slug": one("--slug"),
            "scripts_only": "--scripts-only" in args,
            # the animation style picked in the New topic form: kept through an edit (it was dropped before
            # 2026-12-18, so an edited job fell back to the config default)
            "style": one("--style")})
    elif kind in ("build", "resume", "write") and len(args) > 1:
        slug = _job_topic(args)
        plan = _read(ROOT / "topics" / str(slug) / "plan.json", {}) or {}
        topic = _read(ROOT / "topics" / str(slug) / "topic.json", {}) or {}
        lessons = [x.get("id") for x in plan.get("lessons", [])]
        out.update(editable=True, fields={"lessons": _flag_values(args, "--lesson"), "languages": _flag_values(args, "--lang")},
                   choices={"lessons": lessons, "languages": topic.get("languages", [])})
        picked = _flag_values(args, "--lesson")
        if len(picked) == 1 and picked[0] in lessons:
            L = next(x for x in plan["lessons"] if x.get("id") == picked[0])
            written = any((ROOT / "topics" / str(slug) / "lessons" / picked[0]).glob("script.*.json"))
            out["brief"] = {"lesson": picked[0], "written": written, "objective": L.get("objective", ""),
                            "target_s": L.get("target_s") or "", "facts": "\n".join(L.get("facts_to_verify") or []),
                            "avoid": "\n".join(L.get("avoid") or []), "sources": "\n".join(L.get("sources") or [])}
    elif kind == "shorts":
        one = lambda f: (_flag_values(args, f) or [""])[0]                       # noqa: E731
        out.update(editable=True, fields={"lang": one("--lang") or "en", "count": int(one("--count") or 0) or "",
                                          "mode": one("--mode")})
    return out


def edit_job(b: dict) -> dict:
    """Save the edit form of a waiting job. Re-checked like a new job; refused once the job has started."""
    form = job_form(str(b.get("id", "")))
    if not form["editable"]:
        raise ValueError("only a waiting job can be edited (this one has started, ended, or has nothing to edit)")
    job = store().get(form["id"])
    args, f = [str(a) for a in job["args"]], {**form.get("fields", {}), **(b.get("fields") or {})}
    kind, title = form["kind"], job["title"]
    if kind == "new":
        new = check_new_topic(config.load(), f)
        if f.get("slug") and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,80}", str(f["slug"])):
            new += ["--slug", str(f["slug"])]
        if "--scripts-only" in new:                       # a scheduled batch keeps its title kind
            title = f"Scripts: {str(f.get('topic') or '')[:70]} ({_flag_values(new, '--lessons')[0]} scripts)"
        else:
            title = f"New topic: {f.get('topic') or 'from ' + str(f.get('source'))[-80:]}"
        args = new
    elif kind in ("build", "resume", "write"):
        ch = form["choices"]
        lessons = [x for x in f.get("lessons") or [] if x in ch["lessons"]]
        langs = [x for x in f.get("languages") or [] if isinstance(x, str) and re.fullmatch(r"[a-z]{2}", x)]
        args = args[:2] + (["--lesson", *lessons] if lessons else []) + (["--lang", *langs] if langs else []) + \
            [a for a in args[2:] if a in ("--dry-run",)]
        if b.get("brief") and form.get("brief"):
            save_brief(_job_topic(args), form["brief"]["lesson"], b["brief"])
    elif kind == "shorts":
        lang = str(f.get("lang") or "en")
        if not re.fullmatch(r"[a-z]{2}|auto", lang):
            raise ValueError("language: two letters, e.g. en")
        keep = args[:2] + (["--lesson", *_flag_values(args, "--lesson")] if "--lesson" in args else [])
        args = keep + ["--lang", lang] + (["--count", str(max(1, min(10, int(f["count"]))))] if f.get("count") else []) + \
            (["--mode", f["mode"]] if f.get("mode") in ("fit", "crop") else [])
    if not store().edit_queued(form["id"], title, args):
        raise ValueError("this job started while you were editing; nothing was changed")
    return job_form(form["id"])


def save_brief(slug: str | None, lesson: str, brief: dict) -> None:
    """A lesson's brief in plan.json, edited before its script is written. The old plan is set aside first."""
    slug, lesson, _ = _ids(slug, lesson, "en")
    tdir = ROOT / "topics" / slug
    plan = _read(tdir / "plan.json", {}) or {}
    L = next((x for x in plan.get("lessons", []) if x.get("id") == lesson), None)
    if L is None:
        raise ValueError("no such lesson")
    if any((tdir / "lessons" / lesson).glob("script.*.json")):
        raise ValueError("this lesson's script is already written; edit the script instead (Details > Script)")
    lines = lambda k: [x.strip() for x in str(brief.get(k) or "").splitlines() if x.strip()][:30]   # noqa: E731
    if brief.get("objective") is not None:
        L["objective"] = str(brief["objective"]).strip()[:600]
    if brief.get("target_s"):
        L["target_s"] = max(15, min(1200, int(brief["target_s"])))
    for key, field in (("facts", "facts_to_verify"), ("avoid", "avoid"), ("sources", "sources")):
        if brief.get(key) is not None:
            L[field] = lines(key)
    kept = ROOT / ".zwork" / "plan-kept"
    kept.mkdir(parents=True, exist_ok=True)
    shutil.copy2(tdir / "plan.json", kept / f"{slug}-{time.strftime('%Y%m%d-%H%M%S')}-plan.json")
    tmp = tdir / "plan.json.tmp"
    tmp.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, tdir / "plan.json")


def resume_args(b: dict) -> list[str]:
    """`vc resume` for a failed job (by id) or for one video (slug, lesson, lang): keeps every script and every
    up-to-date stage, writes only missing scripts, builds the rest."""
    if b.get("id"):
        job = next((j for j in store().recent(200) if str(j.get("id")) == str(b["id"])), None)
        slug = resume_topic(job) if job else None
        if not slug:
            raise ValueError("this job can't be resumed (not a failed topic job, or its topic has no plan yet)")
        return ["resume", f"topics/{slug}"]
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    if not (ROOT / "topics" / slug / "plan.json").is_file():
        raise ValueError("no such topic")
    return ["resume", f"topics/{slug}", "--lesson", lesson, "--lang", lang]


BRAIN_NAMES = {"claude-cli": "Claude CLI (plan)", "claude-sdk": "Claude API (paid)", "cloud": "cloud API (paid)",
               "lmstudio": "LM Studio", "ollama": "Ollama"}
_ASKED = re.compile(r"brain: (\w+) -> ([\w-]+)(?: \(([^)]*)\))?")
_ANSWERED = re.compile(r"brain: (\w+) answered in")
_BRAIN_SEEN: dict = {}                                    # log path -> (size, mtime, result): the state route polls


def brains_used(log: Path) -> list[str]:
    """Which brain backends answered in a job, from its log ("brain: writer -> lmstudio (qwen3.5-9b)" followed by
    "brain: writer answered in 14s"), in order of first use, e.g. ["Claude CLI (plan) sonnet"]. A backend that
    failed and was passed over does not count."""
    try:
        st = log.stat()
    except OSError:
        return []
    hit = _BRAIN_SEEN.get(str(log))
    if hit and hit[:2] == (st.st_size, st.st_mtime_ns):
        return hit[2]
    asked, used = {}, []
    with open(log, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = _ASKED.search(line)
            if m:
                asked[m.group(1)] = (m.group(2), m.group(3))
                continue
            m = _ANSWERED.search(line)
            if m and m.group(1) in asked:
                be, model = asked[m.group(1)]
                name = f"{BRAIN_NAMES.get(be, be)} {model or ''}".strip()
                if name not in used:
                    used.append(name)
    _BRAIN_SEEN[str(log)] = (st.st_size, st.st_mtime_ns, used)
    return used


def jobs_view(jobs: list[dict]) -> list[dict]:
    return [{**j, "resume": bool(resume_topic(j)), "brains": brains_used(Path(j["log"])) if j.get("log") else []}
            for j in jobs]


# ----------------------------------------------------------------------------- delete a video (list or disk)
def _video_dirs(tdir: Path, lesson: str, lang: str) -> list[tuple[Path, Path]]:
    """(path, the output folder it must stay inside) for everything one video (lesson x language) made: its
    build folder, its voice takes, the delivered mp4s, its publish package and the Shorts cut from it. All generated and rebuildable
    (they are git-ignored); the scripts, plan and topic are not touched."""
    out, ldir = tdir / "out", tdir / "lessons" / lesson
    return [(ldir / "build" / lang, ldir / "build"), (ldir / "voice" / lang, ldir / "voice"),
            (out / f"{lesson}-{lang}.mp4", out), (out / f"{lesson}-{lang}-h.mp4", out),
            (out / "publish" / f"{lesson}-{lang}", out / "publish"), (out / "shorts" / lesson / lang, out / "shorts")]


def _linked(p: Path) -> bool:
    """A symlink or a Windows junction: never followed by a delete (it could point outside the project)."""
    return p.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def _video_target(slug: str, lesson: str, lang: str) -> tuple[Path, list[Path]]:
    """The topic folder and the existing paths of one video, each checked to sit inside its own output folder
    of this topic. ValueError for anything else (a link, a path that resolves elsewhere, an unknown video)."""
    slug, lesson, lang = _ids(slug, lesson, lang)
    tdir = ROOT / "topics" / slug
    plan = _read(tdir / "plan.json", {}) or {}
    if not (tdir / "topic.json").is_file() or lesson not in {x.get("id") for x in plan.get("lessons", [])}:
        raise ValueError("no such video")
    top = tdir.resolve()
    found = []
    for path, base in _video_dirs(tdir, lesson, lang):
        if not (path.exists() or _linked(path)):
            continue
        real, real_base = path.resolve(), base.resolve()
        if _linked(path) or _linked(base) or real == real_base or not real.is_relative_to(real_base) \
                or not real.is_relative_to(top):
            raise ValueError(f"refused: {path.relative_to(ROOT).as_posix()} is not a plain file or folder inside "
                             "this video's output folders")
        if path.is_dir():
            for sub in path.rglob("*"):
                if _linked(sub):
                    raise ValueError(f"refused: {sub.relative_to(ROOT).as_posix()} is a link")
        found.append(path)
    return tdir, found


def video_files(slug: str, lesson: str, lang: str) -> dict:
    """What deleting one video from disk would remove, for the confirmation dialog."""
    tdir, found = _video_target(slug, lesson, lang)
    files = [f for p in found for f in ([p] if p.is_file() else p.rglob("*")) if f.is_file()]
    pkg = _read(tdir / "out" / "publish" / f"{lesson}-{lang}" / "package.json", {}) or {}
    return {"paths": [p.relative_to(ROOT).as_posix() + ("/" if p.is_dir() else "") for p in found],
            "files": len(files), "bytes": sum(f.stat().st_size for f in files),
            "hand_edited": [f.relative_to(ROOT).as_posix() for f in files if f.suffix == ".fcproj"],
            "package_status": pkg.get("status"), "busy": _topic_busy(slug),
            "keeps": [f"topics/{slug}/lessons/{lesson}/script.{lang}.json", f"topics/{slug}/plan.json"]}


def _topic_busy(slug: str) -> bool:
    """A queued or running job for this topic (it could be writing the very files a delete removes)."""
    want = {f"topics/{slug}", f"topics\\{slug}"}
    return any(j["status"] in ("queued", "running", "cancelling") and want & {str(a) for a in j.get("args", [])}
               for j in store().recent(50))


def _set_hidden(slug: str, key: str, hidden: bool) -> None:
    """Hide or show one video in the list: topic.json "hidden_videos" (read-modify-write, other keys kept)."""
    f = ROOT / "topics" / slug / "topic.json"
    topic = json.loads(f.read_text(encoding="utf-8-sig"))
    have = [k for k in topic.get("hidden_videos", []) if k != key]
    topic["hidden_videos"] = have + [key] if hidden else have
    if not topic["hidden_videos"]:
        topic.pop("hidden_videos")
    f.write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def delete_video(b: dict) -> dict:
    """mode "hide": off the list only, nothing on disk changes (undo: mode "show").
    mode "disk": also delete the video's generated files (see _video_dirs). Needs confirm == "delete <lesson>-<lang>"
    from the dialog, and no job running for the topic. Scripts, plan and other videos stay."""
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    mode = b.get("mode")
    if mode not in ("hide", "show", "disk"):
        raise ValueError("mode must be hide, show or disk")
    tdir, found = _video_target(slug, lesson, lang)
    key = f"{lesson}|{lang}"
    if mode == "show":
        _set_hidden(slug, key, False)
        return {"ok": True, "shown": key}
    removed = []
    if mode == "disk":
        if b.get("confirm") != f"delete {lesson}-{lang}":
            raise ValueError("deleting from disk needs the confirmation from the dialog")
        if _topic_busy(slug):
            raise ValueError("a job for this topic is queued or running; wait for it or cancel it first")
        for p in found:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            removed.append(p.relative_to(ROOT).as_posix())
    _set_hidden(slug, key, True)
    return {"ok": True, "hidden": key, "removed": removed}


def project_presets(cfg: dict) -> list[dict]:
    f = cfg.get("formats", {})
    return [dict(p, mine=False) for p in f.get("project_presets", [])] + \
           [dict(p, mine=True) for p in f.get("project_presets_local", [])]


def save_preset(b: dict) -> dict:
    """Save (or delete) one of the owner's own project presets on this PC (pipeline.local.json)."""
    cfg = config.load()
    p = ROOT / "config" / "pipeline.local.json"
    local = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    mine = list(local.get("formats", {}).get("project_presets_local", []))
    if b.get("delete"):
        mine = [x for x in mine if x.get("id") != b["delete"]]
    else:
        label = str(b.get("label", "")).strip()[:80]
        if not label:
            raise ValueError("give the preset a name")
        known = {k for k in cfg["formats"]["platform_profiles"] if not k.startswith("_") and k != "selected"}
        lengths = {x.get("id") for x in cfg["formats"].get("gui_duration_presets", [])}
        ready = {v["code"] for v in _voice_languages(cfg) if v["ready"]}
        pr = {"id": "my-" + re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:40], "label": label,
              "profiles": [x for x in b.get("profiles", []) if x in known],
              "languages": [x for x in b.get("languages", []) if x in ready],
              "length": b.get("length") if b.get("length") in lengths else "short"}
        if not pr["profiles"] or not pr["languages"]:
            raise ValueError("pick at least one platform and one language")
        mine = [x for x in mine if x.get("id") != pr["id"]] + [pr]
    local.setdefault("formats", {})["project_presets_local"] = mine
    p.write_text(json.dumps(local, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"presets": project_presets(config.load())}


def publish_preview() -> dict:
    """What a Postiz run would send now: only approved packages (the publish gate is in postiz.plan)."""
    from publish import postiz
    items = postiz.plan(config.load())
    return {"items": [{"package": Path(it["package"]).parent.name, "title": (it.get("pkg") or {}).get("title"),
                       "lang": it.get("lang"), "platform": it.get("key") or it.get("platform"),
                       "privacy": it.get("privacy"), "approved_at": (it.get("pkg") or {}).get("reviewed_at")}
                      for it in items][:100], "count": len(items)}


def open_folder(slug: str, lesson: str | None = None, lang: str | None = None, what: str = "out") -> dict:
    """Open a topic's outputs (out/) or a lesson's build folder in Explorer. Only folders under topics/."""
    if lesson:
        slug, lesson, lang = _ids(slug, lesson, lang or "en")
    elif not _ID.fullmatch(str(slug)):
        raise ValueError("bad topic")
    tdir = ROOT / "topics" / slug
    if what == "output":                                         # videos ready to upload (core/outbox.py)
        from core import outbox
        target = outbox.topic_folder(config.load(), tdir)
        if not target.is_dir():
            raise ValueError("no video of this topic is ready to upload yet")
        if os.name == "nt":
            os.startfile(str(target))                            # noqa: S606 - the configured output folder
        return {"ok": True, "opened": str(target)}
    target = {"out": tdir / "out", "topic": tdir,
              "build": tdir / "lessons" / str(lesson) / "build" / str(lang) if lesson else None,
              "edit": tdir / "lessons" / str(lesson) / "build" / str(lang) / "edit" if lesson else None}.get(what)
    if target is None or not target.resolve().is_relative_to((ROOT / "topics").resolve()):
        raise ValueError("unknown folder")
    if not target.is_dir():
        raise ValueError(f"{target.relative_to(ROOT)} does not exist yet")
    if os.name == "nt":
        os.startfile(str(target))                                # noqa: S606 - a folder under topics/, checked above
    return {"ok": True, "opened": str(target)}
def _styles(cfg: dict) -> list[dict]:
    from visuals import styles
    return styles.choices(cfg)


def _code2image_state(cfg: dict) -> dict:
    from engines import code2image
    ok, why = code2image.skill_ready(cfg)
    return {"ready": ok, "why": why}


def settings_state(cfg: dict) -> dict:
    f = cfg.get("formats", {})
    pp = f.get("platform_profiles", {})
    return {
        "languages": cfg.get("languages", []),
        "voice_languages": _voice_languages(cfg),
        "profiles": {k: v for k, v in pp.items() if not k.startswith("_") and k != "selected"},
        "profiles_selected": pp.get("selected", []),
        "presets": f.get("gui_duration_presets", []),
        "project_presets": project_presets(cfg),
        "styles": _styles(cfg),
        "music": cfg.get("engines", {}).get("music", {}).get("default"),
        "music_prompt": cfg.get("engines", {}).get("music", {}).get("prompt") or "",
        "renderer": cfg.get("engines", {}).get("visuals", {}).get("manim", {}).get("renderer", "cairo"),
        "image_source": cfg.get("engines", {}).get("images", {}).get("source") or "auto",
        "code2image": _code2image_state(cfg),
        "music_rel_db": cfg.get("audio", {}).get("music_rel_db", -20),
        "sfx": cfg.get("audio", {}).get("sfx", {}).get("transitions", "whoosh"),
        "pace_target": cfg.get("audio", {}).get("pace", {}).get("target_wps", {}),
        "brain_chain": cfg.get("brain", {}).get("chain", []),
        "brain_order": _brain_order(cfg.get("brain", {}).get("chain", [])),
        "lmstudio_model": (cfg.get("brain", {}).get("models") or {}).get("lmstudio") or "",
        "lmstudio_host": cfg.get("brain", {}).get("lmstudio_host") or "http://127.0.0.1:1234",
        **_cloud_state(cfg),
        "asr_engine": cfg.get("qa", {}).get("asr_engine") or "faster-whisper",
        "asr_model": cfg.get("audio", {}).get("voice_check", {}).get("model") or "small",
        "spot_check": cfg.get("publishing", {}).get("spot_check", {}),
        "voice_clean": _voice_clean_state(cfg),
        "output": _output_state(cfg),
        "narrators": _narrators_state(cfg),
    }


def _narrators_state(cfg: dict) -> dict:
    """Every voice with its es/en 10 s samples, the one that reads every language ("selected", None while languages
    still differ) and what each language uses now (core/narrators.py)."""
    from core import narrators
    try:
        vs = narrators.voices(cfg)
        langs = {lang: narrators.selected(cfg, lang) for lang in cfg.get("languages", [])}
        try:
            one = narrators.in_use(cfg)
        except RuntimeError:                             # a hand-typed name that is not a narrator name
            one = None
        samples = {v["id"]: {lang: narrators.sample_ready(cfg, v["id"], lang) for lang in narrators.SAMPLE_TEXT}
                   for v in vs}
    except (KeyError, TypeError):
        return {"voices": [], "languages": {}, "selected": None}
    return {"selected": one, "voices": [{"id": v["id"], "lang": v["lang"], "name": v["name"], "samples": samples[v["id"]]} for v in vs],
            "languages": langs}


def _output_state(cfg: dict) -> dict:
    from core import outbox
    o = outbox.settings(cfg)
    return {**o, "path": str(outbox.folder(cfg))}


def _voice_clean_state(cfg: dict) -> dict:
    from core.build import voice_clean_cfg
    c = voice_clean_cfg(cfg)
    raw = (cfg.get("audio", {}).get("voice_clean", {}) or {}).get("python")
    py = config.local(raw) if raw else None
    return {"enabled": c["enabled"], "strength": c["strength"], "device": c["device"],
            "ready": bool(py and Path(py).exists())}


ASR_ENGINES = {"faster-whisper": "faster-whisper (MIT)"}
ASR_LOCKED = {"crisperwhisper": "CrisperWhisper: its model licence (nyra health, non-commercial) forbids use in a "
                                "monetised channel's production, even offline; usable once a commercial licence is bought"}
ASR_SIZES = ("tiny", "base", "small", "medium", "large-v3")


def _cloud_state(cfg: dict) -> dict:
    from core import apikeys
    c = cfg.get("brain", {}).get("cloud") or {}
    prov = c.get("provider") or ""
    models = cfg.get("brain", {}).get("models") or {}
    return {"cloud_provider": prov, "cloud_base_url": c.get("base_url") or "",
            "cloud_model": (models.get("claude-sdk") if prov == "anthropic" else models.get("cloud")) or "",
            "cloud_keys": {p: {"masked": apikeys.masked(p), "from": apikeys.source(p)} for p in apikeys.PROVIDERS}}


def save_settings(body: dict) -> dict:
    """GUI settings go to config/pipeline.local.json (this PC, not in git), never the tracked pipeline.json,
    so SYNC FROM GITHUB never stops on local edits. Only the keys the GUI changes are written there."""
    p = ROOT / "config" / "pipeline.local.json"
    local = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    cfg = config.load()
    before = json.loads(json.dumps(cfg))
    if "languages" in body:
        langs = [l for l in body["languages"] if isinstance(l, str) and re.fullmatch(r"[a-z]{2}", l)]
        ready = {v["code"] for v in _voice_languages(cfg) if v["ready"]}
        missing = [l for l in langs if l not in ready]
        if missing:
            raise ValueError(f"no narrator voice yet for {', '.join(missing)}; run vc narrator --lang {missing[0]} --candidates 5 first")
        cfg["languages"] = langs
    if "profiles_selected" in body:
        known = set(cfg["formats"]["platform_profiles"])
        cfg["formats"]["platform_profiles"]["selected"] = [x for x in body["profiles_selected"] if x in known]
    if "music" in body and body["music"] in ("ace-music-flash", "ace-step-1.5", "pad", "none"):
        cfg["engines"]["music"]["default"] = body["music"]
    if "music_prompt" in body:
        cfg["engines"]["music"]["prompt"] = " ".join(str(body["music_prompt"] or "").split())[:400]
    if "music_rel_db" in body:
        cfg.setdefault("audio", {})["music_rel_db"] = max(-40.0, min(-6.0, float(body["music_rel_db"])))
    if "image_source" in body:
        from engines import code2image
        if body["image_source"] not in code2image.SOURCES:
            raise ValueError("picture source: " + ", ".join(code2image.SOURCES))
        cfg.setdefault("engines", {}).setdefault("images", {})["source"] = body["image_source"]
    if "renderer" in body and body["renderer"] in ("cairo", "opengl"):
        cfg.setdefault("engines", {}).setdefault("visuals", {}).setdefault("manim", {})["renderer"] = body["renderer"]
    if "sfx" in body and body["sfx"] in ("whoosh", "rise", "click", "pop", "impact", "none"):
        cfg.setdefault("audio", {}).setdefault("sfx", {})["transitions"] = body["sfx"]
    if body.get("brain_order") in BRAIN_ORDERS:
        cfg.setdefault("brain", {})["chain"] = list(BRAIN_ORDERS[body["brain_order"]])
    if "lmstudio_model" in body:
        m = _lmstudio_model(body["lmstudio_model"])
        cfg.setdefault("brain", {}).setdefault("models", {})["lmstudio"] = m or None
    if "lmstudio_host" in body:
        h = _lmstudio_host(body["lmstudio_host"])
        cfg.setdefault("brain", {})["lmstudio_host"] = h or None
    if "voice_clean_enabled" in body or "voice_clean_strength" in body or "voice_clean_device" in body:
        vc = cfg.setdefault("audio", {}).setdefault("voice_clean", {})
        if "voice_clean_enabled" in body:
            on = bool(body["voice_clean_enabled"])
            if on and not _voice_clean_state(cfg)["ready"]:
                raise ValueError("voice cleanup needs its own python first: see pipeline/engines/voice_clean.py")
            vc["enabled"] = on
        if "voice_clean_strength" in body:
            try:
                vc["strength"] = round(max(0.0, min(1.0, float(body["voice_clean_strength"]))), 2)
            except (TypeError, ValueError):
                raise ValueError("voice cleanup strength: a number from 0 to 1") from None
        if "voice_clean_device" in body:
            if body["voice_clean_device"] not in ("cpu", "cuda"):
                raise ValueError("voice cleanup runs on cpu or cuda")
            vc["device"] = body["voice_clean_device"]
    if body.get("narrator"):                                  # one voice, every language
        from core import narrators
        cfg["engines"]["voice"]["narrator"] = {**(cfg["engines"]["voice"].get("narrator") or {}),
                                               **narrators.everywhere(cfg, str(body["narrator"]))}
    cloud = _cloud_fields(body)
    brain = cfg.setdefault("brain", {})
    prov = cloud.get("provider", (brain.get("cloud") or {}).get("provider"))
    if ("provider" in cloud or "base_url" in cloud) and (prov or brain.get("cloud") or cloud.get("base_url")):
        brain["cloud"] = {"provider": prov, "base_url": cloud.get("base_url", (brain.get("cloud") or {}).get("base_url"))}
    if "model" in cloud and prov:
        brain.setdefault("models", {})["claude-sdk" if prov == "anthropic" else "cloud"] = cloud["model"]
    if "key" in cloud and not prov:
        raise ValueError("choose the cloud provider this key belongs to")
    if "asr_engine" in body:
        e = str(body["asr_engine"])
        if e in ASR_LOCKED:
            raise ValueError(ASR_LOCKED[e])
        if e not in ASR_ENGINES:
            raise ValueError("unknown speech recognition engine")
        cfg.setdefault("qa", {})["asr_engine"] = e
    if "output_folder" in body or "output_enabled" in body:
        o = cfg.setdefault("output", {})
        if "output_enabled" in body:
            o["enabled"] = bool(body["output_enabled"])
        if "output_folder" in body:
            f = str(body["output_folder"] or "").strip() or "output"
            if len(f) > 260 or any(c in f for c in '<>"|?*\n'):
                raise ValueError("output folder: not a valid path")
            o["folder"] = f
    if "asr_model" in body:
        if body["asr_model"] not in ASR_SIZES:
            raise ValueError("speech model size: " + ", ".join(ASR_SIZES))
        cfg.setdefault("audio", {}).setdefault("voice_check", {})["model"] = body["asr_model"]
    for path in (("languages",), ("formats", "platform_profiles", "selected"), ("engines", "music", "default"), ("engines", "music", "prompt"),
                 ("audio", "music_rel_db"), ("audio", "sfx", "transitions"),
                 ("engines", "visuals", "manim", "renderer"), ("engines", "images", "source"), ("brain", "chain"), ("brain", "models", "lmstudio"),
                 ("brain", "lmstudio_host"), ("brain", "cloud"), ("brain", "models", "cloud"),
                 ("brain", "models", "claude-sdk"), ("qa", "asr_engine"), ("audio", "voice_check", "model"),
                 ("audio", "voice_clean", "enabled"), ("audio", "voice_clean", "strength"), ("audio", "voice_clean", "device"),
                 ("output", "enabled"), ("output", "folder"), ("engines", "voice", "narrator")):
        new, old = cfg, before
        for k in path:
            new, old = (new or {}).get(k), (old or {}).get(k)
        if new != old:
            node = local
            for k in path[:-1]:
                node = node.setdefault(k, {})
            node[path[-1]] = new
    p.write_text(json.dumps(local, indent=2, ensure_ascii=False), encoding="utf-8")
    if "key" in cloud:                                        # last, once everything else passed its checks
        from core import apikeys
        apikeys.put(prov, cloud["key"])
    if body.get("cloud_forget_key") and prov:
        from core import apikeys
        apikeys.put(prov, None)
    return settings_state(config.load())


_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,80}")
_LANG = re.compile(r"[a-z]{2}")


# ----------------------------------------------------------------------------- brand kit
BRAND_FILES = {"logo": (".png", ".webp"), "intro": (".mp4", ".mov", ".webm"), "outro": (".mp4", ".mov", ".webm"),
               "font_title": (".ttf", ".otf"), "font_captions": (".ttf", ".otf")}
BRAND_MAX_BYTES = 60 * 1024 * 1024


def brand_state(root: Path | None = None) -> dict:
    """The kit for Settings > Brand kit, with its problems and which of its files exist."""
    from core import brand
    root = root or ROOT
    kit = brand.load(root / "config" / "brand" / "brand.json")
    files = {"logo": kit.get("logo"), "intro": kit["intro"].get("file"), "outro": kit["outro"].get("file"),
             "font_title": kit["fonts"]["title"].get("file"), "font_captions": kit["fonts"]["captions"].get("file")}
    return {"kit": kit, "problems": brand.check(kit, root),
            "files": {k: {"path": v or "", "exists": bool(brand.rel_ok(v, root))} for k, v in files.items()}}


def save_brand(b: dict, root: Path | None = None) -> dict:
    """Save the kit typed in the GUI (checked first; the kit it replaces is set aside in .zwork/brand-kept/)."""
    from core import brand
    root = root or ROOT
    kit = b.get("kit")
    if not isinstance(kit, dict):
        raise ValueError("kit required")
    keep = {k: kit[k] for k in ("name", "colours", "fonts", "logo", "watermark", "intro", "outro") if k in kit}
    keep["name"] = str(keep.get("name", "")).strip()[:60]
    brand.save(keep, root / "config" / "brand" / "brand.json", root / ".zwork" / "brand-kept", root)
    return {"ok": True, **brand_state(root)}


def brand_file(b: dict, root: Path | None = None) -> dict:
    """An uploaded kit file (base64 in the JSON body): saved as library/brand/<kind><ext>, never anywhere else.
    A file it replaces is set aside in .zwork/brand-kept/. Returns its path for the kit."""
    import base64
    root = root or ROOT
    kind = str(b.get("kind", ""))
    if kind not in BRAND_FILES:
        raise ValueError("unknown brand file")
    ext = Path(str(b.get("name", ""))).suffix.lower()
    if ext not in BRAND_FILES[kind]:
        raise ValueError(f"{kind}: use {' or '.join(BRAND_FILES[kind])}")
    data = base64.b64decode(str(b.get("data", "")).split(",")[-1], validate=True)
    if not data or len(data) > BRAND_MAX_BYTES:
        raise ValueError("file empty or over 60 MB")
    folder = root / "library" / "brand"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{kind}.*"):
        kept = root / ".zwork" / "brand-kept"
        kept.mkdir(parents=True, exist_ok=True)
        old.replace(kept / f"{time.strftime('%Y%m%d-%H%M%S')}-{old.name}")
    out = folder / f"{kind}{ext}"
    out.write_bytes(data)
    return {"ok": True, "kind": kind, "path": out.relative_to(root).as_posix()}


def _ids(slug, lesson, lang) -> tuple[str, str, str]:
    """Topic slug, lesson id and language as sent by the page; anything that could leave topics/ is refused."""
    slug, lesson, lang = str(slug), str(lesson), str(lang)
    if not (_ID.fullmatch(slug) and _ID.fullmatch(lesson) and _LANG.fullmatch(lang)):
        raise ValueError("bad topic, lesson or language")
    return slug, lesson, lang


def add_owner_input(b: dict) -> dict:
    """Record the owner's line, opinion, example or rewrite for a lesson (core/owner_input.py)."""
    from core import owner_input
    slug, lesson, lang = _ids(b.get("slug"), b.get("lesson"), b.get("lang"))
    ldir = ROOT / "topics" / slug / "lessons" / lesson
    kind = str(b.get("kind") or "line")
    if kind not in owner_input.KINDS:
        raise ValueError("unknown kind")
    owner_input.add(ldir, kind, str(b.get("text") or ""), lang=lang, by="owner (gui)")
    return owner_input.status(ldir)


def set_package_status(slug: str, lesson: str, lang: str, status: str, note: str) -> dict:
    slug, lesson, lang = _ids(slug, lesson, lang)
    f = ROOT / "topics" / slug / "out" / "publish" / f"{lesson}-{lang}" / "package.json"
    if status not in ("approved", "needs fix", "rejected", "awaiting spot-check") or not f.exists():
        raise ValueError("unknown package or status")
    pkg = json.loads(f.read_text(encoding="utf-8"))
    pkg["status"], pkg["review_note"], pkg["reviewed_at"] = status, note, time.strftime("%Y-%m-%dT%H:%M:%S")
    f.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    return pkg


def set_primary_thumb(slug: str, lesson: str, lang: str, name: str) -> dict:
    """Move the chosen thumbnail to the front: Postiz uploads thumbnails[0] to YouTube."""
    slug, lesson, lang = _ids(slug, lesson, lang)
    f = ROOT / "topics" / slug / "out" / "publish" / f"{lesson}-{lang}" / "package.json"
    pkg = json.loads(f.read_text(encoding="utf-8"))
    th = pkg.get("thumbnails") or []
    if name not in th:
        raise ValueError("unknown thumbnail")
    pkg["thumbnails"] = [name] + [t for t in th if t != name]
    f.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    return pkg


# ----------------------------------------------------------------------------- who may call the API
# The GUI listens on 127.0.0.1 only, but every web page open in a browser on this PC can still send it
# requests (cross-site request forgery), and a hostile domain can point its name at 127.0.0.1 (DNS
# rebinding). Three checks stop both: the Host header must name this machine, a POST must come from
# this page (Origin), and it must carry the token this server put into the page when it started.
TOKEN = os.environ.pop("VC_GUI_TOKEN", "") or secrets.token_urlsafe(32)   # a reload keeps the open page's token
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")


def remote_hosts() -> tuple[str, ...]:
    """Hostnames a Cloudflare Tunnel with Cloudflare Access in front may reach the GUI by (gui.remote_hosts in
    pipeline.local.json, e.g. ["studio.sinwav.es"]). Empty by default: then only this PC can open it."""
    try:
        hosts = (config.load().get("gui") or {}).get("remote_hosts") or []
    except Exception:                                    # noqa: BLE001 - no config: local only
        return ()
    return tuple(str(h).strip().lower() for h in hosts if re.fullmatch(r"[a-z0-9.-]{1,253}", str(h).strip().lower()))


REMOTE_HOSTS = remote_hosts()


def request_allowed(method: str, headers, port: int, token: str = None,
                    remote: tuple[str, ...] = None) -> tuple[bool, int, str]:
    token = TOKEN if token is None else token
    remote = REMOTE_HOSTS if remote is None else remote
    host = (headers.get("Host") or "").strip().lower()
    allowed = {f"{h}:{port}" for h in LOCAL_HOSTS} | (set(LOCAL_HOSTS) if port == 80 else set())
    origins = {f"http://{h}:{port}" for h in LOCAL_HOSTS}
    if host in remote:
        # through the tunnel: Cloudflare Access has checked the owner's login and signs every request it lets
        # through; no signed header means it didn't come through Access, so refuse it
        if not (headers.get("Cf-Access-Jwt-Assertion") or "").strip():
            return False, 403, "remote access needs the Cloudflare Access login"
        allowed, origins = {host}, {f"https://{host}"}
    if host not in allowed:
        return False, 421, "unknown host"
    if method == "GET":
        return True, 200, ""
    origin = (headers.get("Origin") or "").strip().lower()
    if origin and origin not in origins:
        return False, 403, "request from another site"
    if (headers.get("Sec-Fetch-Site") or "same-origin").lower() not in ("same-origin", "none"):
        return False, 403, "request from another site"
    if not (headers.get("Content-Type") or "").lower().startswith("application/json"):
        return False, 415, "JSON only"
    if not secrets.compare_digest(headers.get("X-VC-Token") or "", token):
        return False, 403, "missing or wrong GUI token (reload the page)"
    return True, 200, ""


# ----------------------------------------------------------------------------- chat
CHAT_LOG = ROOT / ".zwork" / "chat.json"
CHAT_SYSTEM = ("You are the assistant inside an educational-video pipeline GUI. The owner plans topics, lessons "
               "and series with you. Be concise. When the owner wants videos made, propose a topic line, the number "
               "of lessons and an angle; finish with a line 'NEW TOPIC: <topic> | <lessons> | <note>' that the GUI "
               "can turn into a job. Reply as JSON: {\"reply\": \"...\"}.")


def chat(message: str) -> dict:
    from brain import schemas
    from brain.llm import Brain
    hist = _read(CHAT_LOG, [])[-12:]
    ctx = "\n".join(f"{h['role']}: {h['text']}" for h in hist)
    topics = ", ".join(t["topic"] for t in topics_state())[:600]
    brain = Brain(config.load(), "planner", log=lambda *_: None)
    try:
        res = brain.ask_json(f"Existing topics: {topics or 'none'}\n\nConversation so far:\n{ctx}\n\nowner: {message}",
                             CHAT_SYSTEM, schemas.GUI_CHAT)
        reply = res.get("reply") if isinstance(res, dict) else str(res)
    except Exception as e:                                       # noqa: BLE001
        reply = f"(no model reachable: {str(e).splitlines()[0]})"
    m = re.search(r"NEW TOPIC:\s*(.+?)\s*\|\s*(\d+)\s*\|\s*(.*)", reply or "")
    hist += [{"role": "owner", "text": message, "t": time.time()},
             {"role": "assistant", "text": reply, "t": time.time(), "by": brain.used}]
    CHAT_LOG.parent.mkdir(parents=True, exist_ok=True)
    CHAT_LOG.write_text(json.dumps(hist[-50:], indent=1, ensure_ascii=False), encoding="utf-8")
    proposal = {"topic": m.group(1), "lessons": int(m.group(2)), "note": m.group(3)} if m else None
    return {"reply": reply, "by": brain.used, "proposal": proposal}


# ----------------------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    server_version = "vc-gui/1"

    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > BRAND_MAX_BYTES * 4 // 3 + 4096:             # the largest body is a brand file in base64
            raise ValueError("request too large")
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def _file(self, path: Path):
        if not path.is_file():
            return self._json({"error": "not found"}, 404)
        size = path.stat().st_size
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
            if m.group(1):
                start = int(m.group(1))
            if m.group(2):
                end = min(int(m.group(2)), size - 1)
            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        with open(path, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = fh.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def _guard(self, method: str) -> bool:
        ok, code, why = request_allowed(method, self.headers, self.server.server_address[1])
        if not ok:
            self._json({"error": why}, code)
        return ok

    def _index(self):
        page = (HERE / "static" / "index.html").read_text(encoding="utf-8").replace("__VC_TOKEN__", TOKEN)
        data = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._guard("GET"):
            return
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self._index()
        if u.path == "/api/state":
            cfg = config.load()
            return self._json({"settings": settings_state(cfg), "topics": topics_state(), "jobs": jobs_view(store().recent(20)),
                               "chat": _read(CHAT_LOG, [])[-30:]})
        if u.path == "/api/topic_catalog":
            return self._json(topics_catalog())
        if u.path == "/api/backlog":
            return self._json(_read(ROOT / "data" / "backlog.json", {"candidates": []}))
        if u.path == "/api/brand":
            return self._json(brand_state())
        if u.path == "/api/guides":
            return self._json(guides_state())
        if u.path == "/api/guide":
            try:
                return self._json(guide_text(parse_qs(u.query).get("id", [""])[0]))
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/guide_pick":
            from brain import topic_guides
            return self._json({"id": topic_guides.pick(parse_qs(u.query).get("topic", [""])[0][:200])})
        if u.path == "/api/health":
            from core import health, installers
            return self._json({**health.run(), "installers": installers.listing()})
        if u.path == "/api/script":
            q = parse_qs(u.query)
            try:
                return self._json(script_state(q["slug"][0], q["lesson"][0], q["lang"][0]))
            except (KeyError, ValueError) as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/video_files":
            q = parse_qs(u.query)
            try:
                return self._json(video_files(q["slug"][0], q["lesson"][0], q["lang"][0]))
            except (KeyError, ValueError) as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/editor":
            q = parse_qs(u.query)
            try:
                return self._json(editor_state(*_ids(q["slug"][0], q["lesson"][0], q["lang"][0])))
            except (KeyError, ValueError) as e:
                return self._json({"error": str(e)}, 400)
        if u.path.startswith("/vendor/"):
            name = u.path[len("/vendor/"):]
            f = VENDOR / name
            if not re.fullmatch(r"[a-z0-9.-]{1,60}\.js", name) or not f.is_file():
                return self._json({"error": "not found"}, 404)
            data = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return None
        if u.path == "/api/board":
            q = parse_qs(u.query)
            try:
                return self._json(board_state(*_ids(q["slug"][0], q["lesson"][0], q["lang"][0])))
            except (KeyError, ValueError) as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/publish_preview":
            try:
                return self._json(publish_preview())
            except Exception as e:                               # noqa: BLE001
                return self._json({"error": str(e)[:300], "items": [], "count": 0})
        if u.path == "/api/inbox":
            from publish import inbox
            return self._json(inbox.load())
        if u.path == "/api/analytics":
            from core import analytics
            return self._json(analytics.latest_report() or {})
        if u.path == "/api/queue":
            from core import batch
            return self._json({"items": batch.load()})
        if u.path == "/api/metrics":
            from core import batch
            return self._json(batch.metrics(7))
        if u.path == "/api/lesson":
            q = parse_qs(u.query)
            try:
                return self._json(lesson_detail(q["slug"][0], q["lesson"][0], q["lang"][0]))
            except (KeyError, ValueError) as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/stagelog":
            q = parse_qs(u.query)
            name = re.sub(r"[^a-z_]", "", q.get("stage", [""])[0])
            f = ROOT / "topics" / re.sub(r"[^a-z0-9-]", "", q.get("slug", [""])[0]) / "lessons" / \
                re.sub(r"[^a-z0-9-]", "", q.get("lesson", [""])[0]) / "build" / re.sub(r"[^a-z]", "", q.get("lang", [""])[0]) / "logs" / f"{name}.log"
            return self._json({"text": f.read_text(encoding="utf-8", errors="replace")[-20000:] if f.exists() else ""})
        if u.path == "/api/progress":
            return self._json(job_progress(parse_qs(u.query).get("id", [""])[0]))
        if u.path == "/api/job":
            try:
                return self._json(job_form(parse_qs(u.query).get("id", [""])[0]))
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
        if u.path == "/api/job_detail":
            return self._json(job_detail(parse_qs(u.query).get("id", [""])[0]))
        if u.path == "/api/log":
            jid = parse_qs(u.query).get("id", [""])[0]
            job = store().get(jid)
            if not job:
                return self._json({"error": "no such job"}, 404)
            text = Path(job["log"]).read_text(encoding="utf-8", errors="replace") if Path(job["log"]).exists() else ""
            return self._json({"status": job["status"], "text": text[-20000:]})
        if u.path == "/api/voice_sample":                  # a narrator's 10 s sample (library/voices/samples/)
            from core import narrators
            q = parse_qs(u.query)
            vid, lang = q.get("voice", [""])[0], q.get("lang", [""])[0]
            if lang not in narrators.SAMPLE_TEXT or not re.fullmatch(r"[a-z]{2}/[a-z0-9][a-z0-9_-]{0,31}", vid):
                return self._json({"error": "bad voice or language"}, 400)
            return self._file(narrators.sample_file(config.load(), vid, lang))
        if u.path.startswith("/files/"):
            rel = Path(unquote(u.path[len("/files/"):]))
            full = (ROOT / rel).resolve()
            allowed = full.is_relative_to((ROOT / "topics").resolve()) and \
                ("out" in full.parts or "build" in full.parts) and full.suffix.lower() in (".mp4", ".jpg", ".png", ".srt", ".txt", ".wav")
            return self._file(full) if allowed else self._json({"error": "not allowed"}, 403)
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        if not self._guard("POST"):
            return
        u = urlparse(self.path)
        try:
            b = self._body()
            if u.path == "/api/new":
                args = check_new_topic(config.load(), b)
                what = args[1] if args[1] != "--lessons" else "from " + args[args.index("--from") + 1][-80:]
                return self._json({"job": enqueue(f"New topic: {what}", args)})
            if u.path == "/api/backlog":
                return self._json({"job": enqueue("Refresh topic backlog", ["backlog"])})
            if u.path == "/api/topic_batch":
                return self._json(topic_batch(b))
            if u.path == "/api/topic_catalog":
                return self._json(topic_list(b))
            if u.path == "/api/job_after":
                return self._json(job_after(b))
            if u.path == "/api/queue":
                from core import batch
                act = b.get("action")
                if act == "add":
                    t = str(b.get("topic", "")).strip()[:200]
                    if not t:
                        return self._json({"error": "topic required"}, 400)
                    batch.add(t, lessons=max(1, min(12, int(b.get("lessons", 3)))), note=(b.get("note") or None),
                              log=lambda *_: None)
                elif act == "next":
                    return self._json({"job": enqueue("Queue best backlog ideas",
                                                      ["batch", "add", "--next", str(int(b.get("n", 3))),
                                                       "--lessons", str(max(1, min(12, int(b.get("lessons", 3)))))])})
                elif act == "remove":
                    q = batch.load()
                    n = int(b.get("n", 0)) - 1
                    if 0 <= n < len(q) and (q[n]["status"] != "running" or not batch.run_active()):
                        q.pop(n)
                        batch.save(q)
                elif act == "run":
                    return self._json({"job": enqueue("Run the topic queue", ["batch", "run", "--max-hours", "12"])})
                return self._json({"items": batch.load()})
            if u.path == "/api/inbox":
                from publish import inbox
                act = b.get("action")
                if act == "fetch":
                    return self._json({"job": enqueue("Fetch YouTube comments", ["inbox", "fetch"])})
                if act == "send":
                    return self._json({"job": enqueue("Post approved replies", ["inbox", "send"])})
                return self._json(inbox.set_status(str(b["comment_id"]), str(b["status"]), b.get("text")))
            if u.path == "/api/analytics":
                act = "report" if b.get("action") == "report" else "pull"
                return self._json({"job": enqueue(f"Analytics: {act}", ["analytics", act])})
            if u.path == "/api/open_filmcraft":
                return self._json(open_filmcraft(str(b["slug"]), str(b["lesson"]), str(b["lang"])))
            if u.path == "/api/rebuild":
                slug = re.sub(r"[^a-z0-9-]", "", str(b.get("slug", "")))
                if b.get("lesson") and not _ID.fullmatch(str(b["lesson"])):
                    raise ValueError("bad lesson")
                from core.build import STAGES
                if b.get("stages") and not all(s in STAGES for s in b["stages"]):
                    raise ValueError("unknown stage")
                args = ["build", f"topics/{slug}"] + (["--lesson", b["lesson"]] if b.get("lesson") else []) + \
                       (["--lang", b["lang"]] if re.fullmatch(r"[a-z]{2}", str(b.get("lang", ""))) else []) + \
                       (["--stage", *b["stages"]] if b.get("stages") else []) + (["--force"] if b.get("force") else [])
                return self._json({"job": enqueue(f"Rebuild {slug} {b.get('lesson') or ''}".strip(), args)})
            if u.path == "/api/publish":
                args = ["publish"] + (["--dry-run"] if b.get("dry_run") else []) + \
                       (["--integrations"] if b.get("integrations") else [])
                title = "Postiz: " + ("list channels" if b.get("integrations") else
                                      "preview schedule" if b.get("dry_run") else "schedule approved videos")
                return self._json({"job": enqueue(title, args)})
            if u.path == "/api/voice_samples":
                return self._json({"job": enqueue("Narrator samples", ["narrator", "--samples"])})
            if u.path == "/api/thumbs":
                slug = re.sub(r"[^a-z0-9-]", "", str(b.get("slug", "")))
                return self._json({"job": enqueue(f"Thumbnails {slug}", ["thumbs", "--topic", slug, "--force"])})
            if u.path == "/api/thumb_primary":
                return self._json(set_primary_thumb(b["slug"], b["lesson"], b["lang"], str(b["name"])))
            if u.path == "/api/cancel":
                return self._json(cancel(str(b.get("id", ""))))
            if u.path == "/api/owner_input":
                return self._json(add_owner_input(b))
            if u.path == "/api/review":
                return self._json(set_package_status(b["slug"], b["lesson"], b["lang"], b["status"], b.get("note", "")))
            if u.path == "/api/settings":
                return self._json(save_settings(b))
            if u.path == "/api/script":
                return self._json(save_script(b))
            if u.path == "/api/retake":
                return self._json(retake(b))
            if u.path == "/api/scene":
                return self._json(save_scene(b))
            if u.path == "/api/voice":
                return self._json(set_voice(b))
            if u.path == "/api/edit/ask":
                return self._json(edit_ask(b))
            if u.path == "/api/edit/apply":
                return self._json(edit_apply(b))
            if u.path == "/api/edit/filmcraft":
                return self._json(open_in_filmcraft(b))
            if u.path == "/api/resume":
                args = resume_args(b)
                return self._json({"job": enqueue(f"Resume {args[1].split('/')[-1]}"
                                                  + (f" {args[3]} {args[5]}" if len(args) > 2 else ""), args)})
            if u.path == "/api/delete_video":
                return self._json(delete_video(b))
            if u.path == "/api/brand":
                return self._json(save_brand(b))
            if u.path == "/api/queue_resume":
                return self._json(resume_queue())
            if u.path == "/api/job_move":
                ok = store().move(str(b.get("id", "")), str(b.get("to", "")))
                WAKE.set()
                return self._json({"ok": ok} if ok else {"error": "only a waiting job can be moved"})
            if u.path == "/api/job_edit":
                return self._json(edit_job(b))
            if u.path == "/api/shorts":
                args = shorts_args(b)
                what = args[1].split("/")[-1] + (f" {args[args.index('--lesson') + 1]}" if "--lesson" in args else " long")
                return self._json({"job": enqueue(f"Shorts: {what} {args[3]}", args)})
            if u.path == "/api/brand_file":
                return self._json(brand_file(b))
            if u.path == "/api/preset":
                return self._json(save_preset(b))
            if u.path == "/api/install":
                from core import installers
                ids = [str(i) for i in (b.get("ids") or [])][:20]
                if not ids or any(i not in installers.INSTALLERS for i in ids):
                    raise ValueError("unknown install")
                ids = list(dict.fromkeys(ids))
                return self._json({"job": enqueue("Install: " + ", ".join(ids), ["install", *ids])})
            if u.path == "/api/reload":
                return self._json(begin_reload(self.server))
            if u.path == "/api/brain_test":
                return self._json(test_brain(str(b.get("backend", "")), b.get("lmstudio_host"), b.get("lmstudio_model"),
                                             {k: b[k] for k in ("cloud_provider", "cloud_model", "cloud_base_url",
                                                                "cloud_api_key") if k in b}))
            if u.path == "/api/open_folder":
                return self._json(open_folder(str(b.get("slug", "")), b.get("lesson"), b.get("lang"), str(b.get("what", "out"))))
            if u.path == "/api/chat":
                return self._json(chat(str(b.get("message", ""))[:4000]))
            if u.path == "/api/guide":
                return self._json(save_guide(b))
            if u.path == "/api/guide_draft":
                return self._json(draft_guide(b))
        except (ValueError, KeyError) as e:
            return self._json({"error": str(e)}, 400)
        return self._json({"error": "not found"}, 404)


_INSTANCE: "proc.FileLock | None" = None


def single_instance() -> bool:
    """Hold .zwork/jobs/gui.lock for as long as this GUI runs. False if another GUI already holds it: a
    second GUI would mark the first one's running jobs as interrupted and could run the same queue."""
    global _INSTANCE
    lock = proc.FileLock(JOBS_DIR / "gui.lock")
    if not lock.acquire():
        return False
    lock.write(json.dumps({"pid": os.getpid(), "since": time.strftime("%Y-%m-%dT%H:%M:%S")}))
    _INSTANCE = lock
    return True


RELOAD = threading.Event()


def begin_reload(srv) -> dict:
    """Restart this GUI with the newest code, settings and PATH, without closing its window: the worker stops
    picking jobs, the server lets go of its port and lock, and main() starts a fresh copy in the same console.
    Refused while a job runs, so nothing is cut off; queued jobs wait and the new copy runs them."""
    with CLAIM:
        if BUSY["job"] or RUNNING:
            raise ValueError("a job is running; reload when it has finished, or cancel it first")
        STOP.set()
    RELOAD.set()
    threading.Thread(target=lambda: (time.sleep(0.3), srv.shutdown()), daemon=True).start()
    return {"ok": True, "reloading": True}


def _restart(port: int) -> int:
    """Run a fresh copy of this server in the same console and wait for it; the window keeps one GUI."""
    if _INSTANCE:
        _INSTANCE.release()
    env = dict(os.environ, VC_GUI_TOKEN=TOKEN, VC_GUI_OPEN="0", VC_GUI_PORT=str(port))
    print("reloading the GUI with the newest code, settings and tools...", flush=True)
    child = subprocess.Popen([sys.executable, str(Path(__file__).resolve())], env=env)
    while True:
        try:
            return child.wait()
        except KeyboardInterrupt:                 # Ctrl+C reaches the child too; wait for it to stop
            continue


def main():
    port = int(os.environ.get("VC_GUI_PORT", "8765"))
    if not single_instance():
        print(f"the video creator GUI is already open on this PC: http://127.0.0.1:{port}")
        if os.environ.get("VC_GUI_OPEN", "1") == "1" and os.name == "nt":
            import webbrowser
            webbrowser.open(f"http://127.0.0.1:{port}")
        return
    config.refresh_windows_path()             # jobs and the health check see installs made after Explorer started
    lost = store().recover(alive=proc.pid_alive, carry_on=carry_on)
    if lost:
        print(f"{len(lost)} job(s) were running when the GUI last stopped; they carry on first in the queue "
              "where they can (the rest are marked interrupted)")
    store().prune()
    threading.Thread(target=worker, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"video creator GUI: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    if os.environ.get("VC_GUI_OPEN", "1") == "1" and os.name == "nt":
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()
    if RELOAD.is_set():
        sys.exit(_restart(port))


if __name__ == "__main__":
    main()
