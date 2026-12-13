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


def store() -> "jobs.Store":
    global _STORE
    if _STORE is None:
        _STORE = jobs.Store(JOBS_DIR / "jobs.db")
    return _STORE


# ----------------------------------------------------------------------------- jobs (one at a time, kept on disk)
def enqueue(title: str, args: list[str]) -> str:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    jid = store().add(title, args, JOBS_DIR)["id"]
    WAKE.set()
    return jid


def worker():
    """One job at a time, from the job table. An error in one job is logged on that job; the worker keeps going."""
    while True:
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
        except Exception as e:                                           # noqa: BLE001 - keep the queue alive
            store().update(job["id"], status="failed", error=str(e)[:500], finished=time.time())
            try:
                with open(job["log"], "a", encoding="utf-8") as fh:
                    fh.write(f"\nGUI worker error: {e}\n")
            except OSError:
                pass
        finally:
            BUSY["job"] = None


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
    out = []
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
                }
            lessons.append({"id": l["id"], "title": l.get("title"), "objective": l.get("objective"),
                            "variation": l.get("variation"), "langs": langs})
        spot = (tdir / "out" / "publish" / "SPOT-CHECK.md")
        out.append({"slug": tdir.name, "topic": topic.get("topic", tdir.name), "languages": topic.get("languages"),
                    "script_review": bool(topic.get("script_review")),
                    "profiles": topic.get("profiles"), "note": topic.get("creator_note"), "lessons": lessons,
                    "report": {"ok": report.get("ok"), "finished": report.get("finished"), "minutes": report.get("minutes")},
                    "spotcheck": spot.read_text(encoding="utf-8") if spot.exists() else None})
    return out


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
    if not topic or len(topic) > 200:
        raise ValueError("topic required (max 200 characters)")
    args = ["new", topic, "--lessons", str(max(1, min(12, int(b.get("lessons", 3)))))]
    if b.get("note"):
        args += ["--note", str(b["note"])[:500]]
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
    if b.get("search_question"):
        args += ["--search-question", str(b["search_question"])[:200]]
    if b.get("review_script"):
        args += ["--review-script"]
    if b.get("guide"):
        from brain import topic_guides
        gid = str(b["guide"])
        if not topic_guides.ID_RE.match(gid) or not topic_guides.path(gid).exists():
            raise ValueError(f"unknown topic guide '{gid}'")
        args += ["--guide", gid]
    return args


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
    "claude": ["claude-cli", "claude-sdk", "cloud", "lmstudio", "ollama"],   # Claude first, local models if it fails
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
    return "claude" if chain and str(chain[0]).startswith("claude") else ("local" if chain else "claude")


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
        "music": cfg.get("engines", {}).get("music", {}).get("default"),
        "renderer": cfg.get("engines", {}).get("visuals", {}).get("manim", {}).get("renderer", "cairo"),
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
    }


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
    if "music" in body and body["music"] in ("ace-step-1.5", "pad", "none"):
        cfg["engines"]["music"]["default"] = body["music"]
    if "music_rel_db" in body:
        cfg.setdefault("audio", {})["music_rel_db"] = max(-40.0, min(-6.0, float(body["music_rel_db"])))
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
    if "asr_model" in body:
        if body["asr_model"] not in ASR_SIZES:
            raise ValueError("speech model size: " + ", ".join(ASR_SIZES))
        cfg.setdefault("audio", {}).setdefault("voice_check", {})["model"] = body["asr_model"]
    for path in (("languages",), ("formats", "platform_profiles", "selected"), ("engines", "music", "default"),
                 ("audio", "music_rel_db"), ("audio", "sfx", "transitions"),
                 ("engines", "visuals", "manim", "renderer"), ("brain", "chain"), ("brain", "models", "lmstudio"),
                 ("brain", "lmstudio_host"), ("brain", "cloud"), ("brain", "models", "cloud"),
                 ("brain", "models", "claude-sdk"), ("qa", "asr_engine"), ("audio", "voice_check", "model")):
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


def _ids(slug, lesson, lang) -> tuple[str, str, str]:
    """Topic slug, lesson id and language as sent by the page; anything that could leave topics/ is refused."""
    slug, lesson, lang = str(slug), str(lesson), str(lang)
    if not (_ID.fullmatch(slug) and _ID.fullmatch(lesson) and _LANG.fullmatch(lang)):
        raise ValueError("bad topic, lesson or language")
    return slug, lesson, lang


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


def request_allowed(method: str, headers, port: int, token: str = None) -> tuple[bool, int, str]:
    token = TOKEN if token is None else token
    host = (headers.get("Host") or "").strip().lower()
    allowed = {f"{h}:{port}" for h in LOCAL_HOSTS} | (set(LOCAL_HOSTS) if port == 80 else set())
    if host not in allowed:
        return False, 421, "unknown host"
    if method == "GET":
        return True, 200, ""
    origin = (headers.get("Origin") or "").strip().lower()
    if origin and origin not in {f"http://{h}:{port}" for h in LOCAL_HOSTS}:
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
            return self._json({"settings": settings_state(cfg), "topics": topics_state(), "jobs": store().recent(20),
                               "chat": _read(CHAT_LOG, [])[-30:]})
        if u.path == "/api/backlog":
            return self._json(_read(ROOT / "data" / "backlog.json", {"candidates": []}))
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
        if u.path == "/api/log":
            jid = parse_qs(u.query).get("id", [""])[0]
            job = store().get(jid)
            if not job:
                return self._json({"error": "no such job"}, 404)
            text = Path(job["log"]).read_text(encoding="utf-8", errors="replace") if Path(job["log"]).exists() else ""
            return self._json({"status": job["status"], "text": text[-20000:]})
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
                return self._json({"job": enqueue(f"New topic: {args[1]}", args)})
            if u.path == "/api/backlog":
                return self._json({"job": enqueue("Refresh topic backlog", ["backlog"])})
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
            if u.path == "/api/thumbs":
                slug = re.sub(r"[^a-z0-9-]", "", str(b.get("slug", "")))
                return self._json({"job": enqueue(f"Thumbnails {slug}", ["thumbs", "--topic", slug, "--force"])})
            if u.path == "/api/thumb_primary":
                return self._json(set_primary_thumb(b["slug"], b["lesson"], b["lang"], str(b["name"])))
            if u.path == "/api/cancel":
                return self._json(cancel(str(b.get("id", ""))))
            if u.path == "/api/review":
                return self._json(set_package_status(b["slug"], b["lesson"], b["lang"], b["status"], b.get("note", "")))
            if u.path == "/api/settings":
                return self._json(save_settings(b))
            if u.path == "/api/script":
                return self._json(save_script(b))
            if u.path == "/api/retake":
                return self._json(retake(b))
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
    lost = store().recover(alive=proc.pid_alive)
    if lost:
        print(f"{len(lost)} job(s) were running when the GUI last stopped; marked interrupted")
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
