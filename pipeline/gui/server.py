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

JOBS_DIR = ROOT / ".zwork" / "jobs"
_STORE: "jobs.Store | None" = None
RUNNING: dict[str, "proc.Tree"] = {}               # job id -> its process tree, while it runs
WAKE = threading.Event()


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
        job = store().claim_next()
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
                    "package": pkg, "checks": script.get("checks"),
                    "title": (script.get("packaging") or {}).get("title") or script.get("title"),
                    "narration": [s.get("narration") for s in script.get("segments", [])],
                }
            lessons.append({"id": l["id"], "title": l.get("title"), "objective": l.get("objective"),
                            "variation": l.get("variation"), "langs": langs})
        spot = (tdir / "out" / "publish" / "SPOT-CHECK.md")
        out.append({"slug": tdir.name, "topic": topic.get("topic", tdir.name), "languages": topic.get("languages"),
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
    return args


def settings_state(cfg: dict) -> dict:
    f = cfg.get("formats", {})
    pp = f.get("platform_profiles", {})
    return {
        "languages": cfg.get("languages", []),
        "voice_languages": _voice_languages(cfg),
        "profiles": {k: v for k, v in pp.items() if not k.startswith("_") and k != "selected"},
        "profiles_selected": pp.get("selected", []),
        "presets": f.get("gui_duration_presets", []),
        "music": cfg.get("engines", {}).get("music", {}).get("default"),
        "renderer": cfg.get("engines", {}).get("visuals", {}).get("manim", {}).get("renderer", "cairo"),
        "music_rel_db": cfg.get("audio", {}).get("music_rel_db", -20),
        "sfx": cfg.get("audio", {}).get("sfx", {}).get("transitions", "whoosh"),
        "pace_target": cfg.get("audio", {}).get("pace", {}).get("target_wps", {}),
        "brain_chain": cfg.get("brain", {}).get("chain", []),
        "spot_check": cfg.get("publishing", {}).get("spot_check", {}),
    }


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
    for path in (("languages",), ("formats", "platform_profiles", "selected"), ("engines", "music", "default"),
                 ("audio", "music_rel_db"), ("audio", "sfx", "transitions"),
                 ("engines", "visuals", "manim", "renderer")):
        new, old = cfg, before
        for k in path:
            new, old = (new or {}).get(k), (old or {}).get(k)
        if new != old:
            node = local
            for k in path[:-1]:
                node = node.setdefault(k, {})
            node[path[-1]] = new
    p.write_text(json.dumps(local, indent=2, ensure_ascii=False), encoding="utf-8")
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
TOKEN = secrets.token_urlsafe(32)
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
            if u.path == "/api/chat":
                return self._json(chat(str(b.get("message", ""))[:4000]))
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


def main():
    port = int(os.environ.get("VC_GUI_PORT", "8765"))
    if not single_instance():
        print(f"the video creator GUI is already open on this PC: http://127.0.0.1:{port}")
        if os.environ.get("VC_GUI_OPEN", "1") == "1" and os.name == "nt":
            import webbrowser
            webbrowser.open(f"http://127.0.0.1:{port}")
        return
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


if __name__ == "__main__":
    main()
