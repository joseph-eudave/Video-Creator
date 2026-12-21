"""Postiz connector: approved publish packages -> scheduled posts on every account (owner choice 2026-12-07).

    vc publish --integrations          list the channels connected in Postiz (to fill config)
    vc publish --dry-run               show what would be scheduled, call nothing
    vc publish                         upload + schedule every approved package that is not scheduled yet

Config (config/pipeline.json -> publishing.postiz):
  base_url    https://api.postiz.com/public/v1 (Cloud) or https://<your-host>/api/public/v1 (self-hosted)
  accounts    {"youtube": {"en": "<integration id>"}, "tiktok": {"en": "...", "es": "..."}, "instagram": {...}}
  slots       {"youtube": ["18:30"], "tiktok": ["19:15"], "instagram": ["20:00"]}   local times, one post per slot
  utc_offset  "-06:00"
  rate_per_hour     requests per hour this client allows itself (default 28). Postiz's docs give 30/hour in
                    one place and 90/hour (self-hosted, env API_LIMIT) for creating posts in another; 28 is safe
                    for both. A 429 answer waits for Retry-After and tries once more.
Privacy (publishing.privacy) is sent on every post, never left to the platform's default:
  youtube  "private" | "unlisted" | "public"            tiktok  "SELF_ONLY" | "FOLLOWER_OF_CREATOR" |
                                                                "MUTUAL_FOLLOW_FRIENDS" | "PUBLIC_TO_EVERYONE"
  Default private / SELF_ONLY until the owner switches it. A package can override it: package.json "privacy".
YouTube gets the horizontal video (package "video_horizontal") as a regular upload when the lesson has a
horizontal YouTube profile (youtube_mid, youtube_long); with "shorts" too, both are posted.
The API key is read from the environment variable POSTIZ_API_KEY (Postiz Settings -> Public API); it is
never written to the project.

Never twice: only one `vc publish` runs at a time on this PC (data/publish.lock, an OS lock that a crashed run
lets go of). Before each post is sent, package.json gets a "postiz_pending" entry for it. A clear answer
replaces it with the post id, and a clear refusal (HTTP 4xx) removes it. Anything else (a timeout, a dropped
connection, a server error, a reply that can't be read, the run being stopped) leaves it: Postiz may have
scheduled the post, so later runs skip it instead of posting it a second time. After checking the Postiz
calendar, `vc publish --clear-pending` lets those posts be sent again.

Per the playbook: YouTube Spanish goes in as an extra audio track on the English video (multi-language
audio), which the API cannot do, so ES packages are not posted to YouTube; TikTok gets the AI label.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "pipeline") not in sys.path:
    sys.path.insert(0, str(ROOT / "pipeline"))
from core import config  # noqa: E402

STATE = ROOT / "data" / "publish-schedule.json"
CALLS = {"t": []}
RATE = 28                                       # default; publishing.postiz.rate_per_hour overrides
PRIVACY = {"youtube": ("private", "unlisted", "public"),
           "tiktok": ("SELF_ONLY", "FOLLOWER_OF_CREATOR", "MUTUAL_FOLLOW_FRIENDS", "PUBLIC_TO_EVERYONE")}
PRIVACY_DEFAULT = {"youtube": "private", "tiktok": "SELF_ONLY"}


class PostizError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status          # the HTTP status Postiz answered with, None when there was no answer


# ----------------------------------------------------------------------------- http
def _throttle(log, rate: int = RATE, reserve: bool = True):
    """Wait until one more request fits in the hour. reserve=False only waits (the request comes next)."""
    now = time.time()
    CALLS["t"] = [t for t in CALLS["t"] if now - t < 3600]
    if len(CALLS["t"]) >= max(1, rate):
        wait = 3600 - (now - CALLS["t"][0]) + 1
        log(f"Postiz rate limit: waiting {wait / 60:.0f} min")
        time.sleep(wait)
        CALLS["t"] = [t for t in CALLS["t"] if time.time() - t < 3600]
    if reserve:
        CALLS["t"].append(time.time())


def _req(cfg, method, path, body=None, files=None, log=print):
    key = os.environ.get("POSTIZ_API_KEY")
    if not key:
        raise PostizError("set POSTIZ_API_KEY (Postiz Settings -> Public API) in your environment first")
    _throttle(log, int(cfg.get("rate_per_hour") or RATE))
    url = cfg["base_url"].rstrip("/") + path
    headers = {"Authorization": key}
    data = None
    if files:
        boundary = uuid.uuid4().hex
        name, p = files
        parts = [f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{p.name}\"\r\n"
                 f"Content-Type: {mimetypes.guess_type(p.name)[0] or 'application/octet-stream'}\r\n\r\n".encode(),
                 p.read_bytes(), f"\r\n--{boundary}--\r\n".encode()]
        data = b"".join(parts)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        headers["Content-Type"] = "application/json"
    for attempt in (1, 2):
        if body is not None and not files:              # a callable body is built at send time (fresh slot)
            data = json.dumps(body() if callable(body) else body).encode()
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 1:
                wait = _retry_after(e.headers.get("Retry-After"))
                log(f"Postiz says too many requests; waiting {wait / 60:.0f} min, then trying once more")
                time.sleep(wait)
                continue
            raise PostizError(f"{method} {path}: HTTP {e.code} {e.read()[:400]!r}", status=e.code) from e
    raise PostizError(f"{method} {path}: still rate limited", status=429)


def _retry_after(value) -> float:
    """Seconds to wait from a Retry-After header (seconds or HTTP date); 15 min if missing, at most an hour."""
    try:
        return min(3600.0, max(1.0, float(value)))
    except (TypeError, ValueError):
        pass
    try:
        from email.utils import parsedate_to_datetime
        return min(3600.0, max(1.0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()))
    except (TypeError, ValueError, IndexError):
        return 900.0


def integrations(cfg, log=print) -> list[dict]:
    return _req(cfg, "GET", "/integrations", log=log)


def upload(cfg, path: Path, log=print) -> dict:
    res = _req(cfg, "POST", "/upload", files=("file", path), log=log)
    return {"id": res.get("id"), "path": res.get("path")}


# ----------------------------------------------------------------------------- never twice
def _lock_path() -> Path:
    return ROOT / "data" / "publish.lock"


def _write_pkg(f: Path, pkg: dict) -> None:
    """Write package.json whole or not at all, so a run stopped mid-write can't leave a broken file."""
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    for n in range(5):
        try:
            os.replace(tmp, f)
            return
        except PermissionError:                         # Windows: the GUI has the file open for a moment
            if n == 4:
                raise
            time.sleep(0.2 * (n + 1))


def _update_pkg(f: Path, change) -> dict:
    pkg = json.loads(f.read_text(encoding="utf-8"))     # re-read: the GUI may have changed it
    change(pkg)
    _write_pkg(f, pkg)
    return pkg


def _drop_pending(pkg: dict, key: str) -> None:
    (pkg.get("postiz_pending") or {}).pop(key, None)
    if not pkg.get("postiz_pending"):
        pkg.pop("postiz_pending", None)


def _unclear(e: BaseException) -> bool:
    """True when Postiz may have created the post anyway: no answer, a server error or an unreadable reply.
    A 4xx answer (429 after its retry included) is a clear refusal."""
    status = getattr(e, "status", None)
    return not (isinstance(e, PostizError) and status is not None and 400 <= status < 500)


def pending(root: Path | None = None) -> list[tuple[Path, str, dict]]:
    """(package.json, post key, entry) for every post whose outcome is unknown."""
    out = []
    for f in sorted((root or ROOT).glob("topics/*/out/publish/*/package.json")):
        try:
            pkg = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key, entry in (pkg.get("postiz_pending") or {}).items():
            out.append((f, key, entry))
    return out


def clear_pending(log=print) -> int:
    """Forget the unknown-outcome markers, after the owner checked the Postiz calendar."""
    items = pending()
    if not items:
        log("no posts with an unknown outcome")
        return 0
    lock = _acquire_lock(log)
    if not lock:
        return 3
    try:
        for f, key, entry in items:
            _update_pkg(f, lambda pkg, key=key: _drop_pending(pkg, key))
            log(f"cleared {key:9} {f.parent.name} (tried {entry.get('attempted_at', '?')}); the next run sends it")
    finally:
        lock.release()
    return 0


def _acquire_lock(log):
    from core.proc import FileLock
    lock = FileLock(_lock_path())
    if not lock.acquire():
        log("another `vc publish` is running on this PC (GUI, PUBLISH.bat or a terminal); "
            "wait for it to finish, then try again")
        return None
    lock.write(json.dumps({"pid": os.getpid(), "since": time.strftime("%Y-%m-%dT%H:%M:%S")}))
    return lock


# ----------------------------------------------------------------------------- scheduling
def _load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"taken": {}}


def _save_state(st: dict):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1), encoding="utf-8")


def next_slot(cfg, platform: str, lang: str, st: dict, now: datetime | None = None) -> datetime:
    """Next free local slot for this platform x language account, at least 30 minutes ahead."""
    off = cfg.get("utc_offset", "-06:00")
    sign = -1 if off.startswith("-") else 1
    hh, mm = off.lstrip("+-").split(":")
    tz = timezone(sign * timedelta(hours=int(hh), minutes=int(mm)))
    now = (now or datetime.now(tz)).astimezone(tz)
    slots = cfg.get("slots", {})
    times = slots.get(platform) or slots.get(platform.split("_")[0]) or ["18:00"]     # youtube_h -> youtube
    taken = set(st["taken"].get(f"{platform}:{lang}", []))
    day = now.date()
    for _ in range(366):
        for t in sorted(times):
            h, m = (int(x) for x in t.split(":"))
            cand = datetime(day.year, day.month, day.day, h, m, tzinfo=tz)
            if cand > now + timedelta(minutes=30) and cand.isoformat() not in taken:
                return cand
        day += timedelta(days=1)
    raise PostizError("no free slot within a year")


def privacy(cfg_all: dict, platform: str, pkg: dict | None = None) -> str | None:
    """The privacy every post states explicitly: package override, else publishing.privacy, else private."""
    if platform not in PRIVACY:
        return None
    val = ((pkg or {}).get("privacy") or {}).get(platform) \
        or (cfg_all.get("publishing", {}).get("privacy") or {}).get(platform) or PRIVACY_DEFAULT[platform]
    if val not in PRIVACY[platform]:
        raise PostizError(f"privacy '{val}' is not valid for {platform}; use one of {', '.join(PRIVACY[platform])}")
    return val


def _settings(platform: str, pkg: dict, thumb: dict | None, flags: dict, priv: str | None = None,
              tiktok: dict | None = None) -> dict:
    if platform == "youtube":
        s = {"__type": "youtube", "title": pkg["title"][:100], "type": priv or PRIVACY_DEFAULT["youtube"],
             "selfDeclaredMadeForKids": "yes" if flags.get("selfDeclaredMadeForKids") else "no",
             "tags": [{"value": t.lstrip("#"), "label": t.lstrip("#")} for t in pkg.get("hashtags", [])]}
        if thumb:
            s["thumbnail"] = thumb
        return s
    if platform == "tiktok":
        tk = {"duet": True, "stitch": True, "comment": True, **(tiktok or {})}
        return {"__type": "tiktok", "privacy_level": priv or PRIVACY_DEFAULT["tiktok"], "duet": bool(tk["duet"]),
                "stitch": bool(tk["stitch"]), "comment": bool(tk["comment"]), "autoAddMusic": "no",
                "brand_content_toggle": False, "brand_organic_toggle": False,
                "video_made_with_ai": bool((flags.get("ai_label") or {}).get("tiktok", True)),
                "content_posting_method": "DIRECT_POST"}
    if platform == "instagram":
        return {"__type": "instagram", "post_type": "post", "is_trial_reel": False, "collaborators": []}
    return {"__type": platform}


def youtube_variants(cfg_all: dict, pkg: dict) -> list[tuple[str, str]]:
    """(post key, package field) for YouTube: "youtube" = the vertical video (a Short), "youtube_h" = the
    horizontal copy as a regular upload, when the lesson has a horizontal YouTube profile and the copy exists."""
    defs = cfg_all.get("formats", {}).get("platform_profiles", {})
    names = pkg.get("platforms") or []
    horiz = [n for n in names if n.startswith("youtube") and (defs.get(n) or {}).get("orientation") == "horizontal"]
    out = []
    if not horiz or "shorts" in names:
        out.append(("youtube", "video"))
    if horiz and pkg.get("video_horizontal"):
        out.append(("youtube_h", "video_horizontal"))
    return out or [("youtube", "video")]


def _scheduled_before_variants(done: dict) -> bool:
    """True if this package went to YouTube before posts were split into "youtube" and "youtube_h". Those
    entries carry no "platform" field. Such a package is on YouTube once already; adding the horizontal
    copy now would publish the same lesson twice."""
    return any(k.startswith("youtube") and isinstance(v, dict) and "platform" not in v for k, v in done.items())


def remember_published(package_file: Path, pkg: dict) -> None:
    """The lesson's one-sentence summary joins data/published-summaries.json the first time it is scheduled, so
    later plans are checked against it (brain/similarity.py). Never stops publishing."""
    try:
        from brain import similarity
        tdir = package_file.parents[3]
        plan = json.loads((tdir / "plan.json").read_text(encoding="utf-8-sig"))
        lesson = next((x for x in plan.get("lessons", []) if x.get("id") == pkg.get("lesson")), {})
        similarity.record_published(ROOT, tdir.name, str(pkg.get("lesson")), similarity.summary_of(lesson))
    except (OSError, ValueError, StopIteration):
        pass


def held_for_owner_input(cfg_all: dict, package_file: Path, pkg: dict) -> bool:
    """True when the lesson has no owner input yet and publishing.owner_input_required is on (the default).
    Research 2026-12-20, suggestion 1: every published lesson carries something Joseph gave it."""
    from core import owner_input
    if not owner_input.required(cfg_all):
        return False
    ldir = package_file.parents[3] / "lessons" / str(pkg.get("lesson") or "")
    return not owner_input.status(ldir)["ok"]


def held(cfg_all: dict) -> list[str]:
    """Approved packages that wait for owner input (for the dry run and the log)."""
    out = []
    for f in sorted((ROOT / "topics").glob("*/out/publish/*/package.json")):
        try:
            pkg = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if pkg.get("status") in ("approved", "scheduled") and held_for_owner_input(cfg_all, f, pkg):
            out.append(f"{f.parents[3].name}/{f.parent.name}")
    return out


def plan(cfg_all: dict) -> list[dict]:
    """Every (package, platform) pair that should be scheduled."""
    pub = cfg_all.get("publishing", {})
    pz = pub.get("postiz", {})
    dist = cfg_all.get("distribution", {})
    out = []
    for f in sorted((ROOT / "topics").glob("*/out/publish/*/package.json")):
        pkg = json.loads(f.read_text(encoding="utf-8"))
        if pkg.get("status") not in ("approved", "scheduled"):   # scheduled: finish platforms a failed run missed
            continue
        rebuilt = pkg.get("rebuilt_after_scheduling")
        if rebuilt and (pkg.get("reviewed_at") or "") < rebuilt:   # new video nobody has approved yet
            continue
        if held_for_owner_input(cfg_all, f, pkg):                 # no line, opinion, example or rewrite of his
            continue
        lang = pkg.get("language", "en")
        done = pkg.get("postiz", {})
        for platform, by_lang in pz.get("accounts", {}).items():
            if platform == "youtube" and dist.get("youtube", {}).get("mode") == "multi_audio" and \
                    lang != dist["youtube"].get("primary_language", "en"):
                continue                                   # ES = audio track on the EN video (manual in Studio)
            integ = (by_lang or {}).get(lang)
            if not integ:
                continue
            variants = youtube_variants(cfg_all, pkg) if platform == "youtube" else [(platform, "video")]
            if platform == "youtube" and _scheduled_before_variants(done):
                continue                                   # already on YouTube from before the horizontal upload
            unknown = pkg.get("postiz_pending") or {}
            for key, field in variants:
                if key in done or key in unknown:          # unknown: Postiz may already have it
                    continue
                out.append({"package": f, "pkg": pkg, "platform": platform, "key": key, "video_field": field,
                            "lang": lang, "integration": integ, "privacy": privacy(cfg_all, platform, pkg)})
    return out


def run(cfg_all: dict, dry_run: bool = False, log=print) -> int:
    pz = cfg_all.get("publishing", {}).get("postiz", {})
    if not pz.get("base_url"):
        log("publishing.postiz.base_url is not set in config/pipeline.json")
        return 2
    flags = cfg_all.get("publishing", {}).get("flags", {})
    tiktok = cfg_all.get("publishing", {}).get("tiktok", {})
    lock = None
    if not dry_run:
        lock = _acquire_lock(log)                       # one run at a time: two would post the same videos
        if not lock:
            return 3
    try:
        if not dry_run:
            try:                                        # packages approved before thumbnails existed
                from publish import thumbs
                thumbs.run(log=log)
            except Exception as e:                      # never block scheduling on thumbnails
                log(f"thumbnails skipped: {e}")
        return _run(cfg_all, pz, flags, tiktok, dry_run, log)
    finally:
        if lock:
            lock.release()


def _run(cfg_all, pz, flags, tiktok, dry_run, log) -> int:
    st = _load_state()
    for f, key, entry in pending():
        log(f"skipped {key:9} {f.parent.name}: an earlier run got no clear answer from Postiz "
            f"({entry.get('attempted_at', '?')}). Check the Postiz calendar, then `vc publish --clear-pending`.")
    for name in held(cfg_all):
        log(f"held      {name}: no owner input yet (a line, opinion, example or approved rewrite); "
            f"record it with vc owner, then publish again")
    todo = plan(cfg_all)
    if not todo:
        log("nothing to schedule (no approved packages without a Postiz post)")
        return 0
    uploaded: dict[str, dict] = {}
    for item in todo:
        f, pkg, platform, lang, key = item["package"], item["pkg"], item["platform"], item["lang"], item["key"]
        d = f.parent
        caption = (d / "description.txt").read_text(encoding="utf-8") if (d / "description.txt").exists() else pkg["title"]
        if platform != "youtube":
            caption = pkg["title"] + "\n\n" + caption
        if dry_run:
            when = next_slot(pz, key, lang, st)
            log(f"[dry run] {key:9} {lang}  {when:%Y-%m-%d %H:%M}  {item['privacy'] or '-':10} {pkg['title']}")
            st["taken"].setdefault(f"{key}:{lang}", []).append(when.isoformat())
            continue
        if str(d) not in uploaded:
            thumb = d / ((pkg.get("thumbnails") or [None])[0] or pkg.get("cover", ""))   # vc thumbs output first
            uploaded[str(d)] = {"cover": upload(pz, thumb, log) if thumb.is_file() and thumb != d else None}
        media = uploaded[str(d)]
        if item["video_field"] not in media:
            media[item["video_field"]] = upload(pz, d / pkg[item["video_field"]], log)
        picked = {}

        def body():
            # The slot is picked when the post is sent, after the uploads and any rate-limit wait, so a long
            # wait can never schedule a post in the past or closer than 30 minutes.
            picked["when"] = when = next_slot(pz, key, lang, st)
            return {"type": "schedule", "date": when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "shortLink": False, "tags": [],
                    "posts": [{"integration": {"id": item["integration"]},
                               "value": [{"content": caption[:2200], "image": [media[item["video_field"]]]}],
                               "settings": _settings(platform, pkg, media["cover"] if platform == "youtube" else None,
                                                     flags, item["privacy"], tiktok)}]}

        _throttle(log, int(pz.get("rate_per_hour") or RATE), reserve=False)   # wait for room before picking
        marker = {"attempted_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "platform": platform,
                  "integration": item["integration"]}
        _update_pkg(f, lambda p: p.setdefault("postiz_pending", {}).__setitem__(key, marker))
        try:
            res = _req(pz, "POST", "/posts", body=body, log=log)
            when = picked["when"]
            post_id = (res[0].get("postId") if isinstance(res, list) and res else res.get("id") or res.get("postId")) \
                if res else None
        except BaseException as e:                     # a timeout, Ctrl+C, a closed GUI ... decide what is safe
            if _unclear(e):
                if picked.get("when"):                  # keep its slot taken, in case Postiz did schedule it
                    marker["slot"] = picked["when"].isoformat()
                    st["taken"].setdefault(f"{key}:{lang}", []).append(picked["when"].isoformat())
                    _save_state(st)

                marker["error"] = str(e).splitlines()[0][:300] if str(e) else type(e).__name__

                def keep(p):
                    p.setdefault("postiz_pending", {})[key] = marker
                    p["needs_attention"] = True
                _update_pkg(f, keep)
                if isinstance(e, Exception):
                    raise PostizError(
                        f"POST /posts for '{pkg['title']}' ({key}, {lang}) got no clear answer: {e}. Postiz may have "
                        "scheduled it, so it is skipped until you check the Postiz calendar and run "
                        "`vc publish --clear-pending`.") from e
                raise
            _update_pkg(f, lambda p: _drop_pending(p, key))   # a clear refusal: nothing was created
            raise
        log(f"{key:9} {lang}  {when:%Y-%m-%d %H:%M}  {item['privacy'] or '-':10} {pkg['title']}")

        def done(p):
            p.setdefault("postiz", {})[key] = {"post": post_id, "scheduled_at": when.isoformat(),
                                               "privacy": item["privacy"], "platform": platform}
            _drop_pending(p, key)
            p["status"] = "scheduled"
        pkg = _update_pkg(f, done)
        remember_published(f, pkg)
        st["taken"].setdefault(f"{key}:{lang}", []).append(when.isoformat())
        _save_state(st)
    if dry_run:
        log("dry run: nothing was uploaded or scheduled")
    return 0


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="vc publish")
    ap.add_argument("--integrations", action="store_true", help="list connected Postiz channels")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--clear-pending", action="store_true",
                    help="after checking the Postiz calendar: let posts with an unknown outcome be sent again")
    a = ap.parse_args(argv)
    cfg = config.load()            # pipeline.json + this PC's pipeline.local.json
    pz = cfg.get("publishing", {}).get("postiz", {})
    try:
        if a.clear_pending:
            return clear_pending()
        if a.integrations:
            for i in integrations(pz):
                print(f"{i.get('identifier', i.get('providerIdentifier', '?')):12} {i.get('id')}  {i.get('name')}")
            return 0
        return run(cfg, a.dry_run)
    except PostizError as e:
        print(f"FAILED: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
