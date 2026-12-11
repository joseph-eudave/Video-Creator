"""Postiz connector: approved publish packages -> scheduled posts on every account (owner choice 2026-12-07).

    vc publish --integrations          list the channels connected in Postiz (to fill config)
    vc publish --dry-run               show what would be scheduled, call nothing
    vc publish                         upload + schedule every approved package that is not scheduled yet

Config (config/pipeline.json -> publishing.postiz):
  base_url    https://api.postiz.com/public/v1 (Cloud) or https://<your-host>/api/public/v1 (self-hosted)
  accounts    {"youtube": {"en": "<integration id>"}, "tiktok": {"en": "...", "es": "..."}, "instagram": {...}}
  slots       {"youtube": ["18:30"], "tiktok": ["19:15"], "instagram": ["20:00"]}   local times, one post per slot
  utc_offset  "-06:00"
The API key is read from the environment variable POSTIZ_API_KEY (Postiz Settings -> Public API); it is
never written to the project. Postiz rate limit: 30 requests/hour, so long batches pause between calls.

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
RATE = 28                                       # stay under 30 requests per hour


class PostizError(RuntimeError):
    pass


# ----------------------------------------------------------------------------- http
def _throttle(log):
    now = time.time()
    CALLS["t"] = [t for t in CALLS["t"] if now - t < 3600]
    if len(CALLS["t"]) >= RATE:
        wait = 3600 - (now - CALLS["t"][0]) + 1
        log(f"Postiz rate limit: waiting {wait / 60:.0f} min")
        time.sleep(wait)
    CALLS["t"].append(time.time())


def _req(cfg, method, path, body=None, files=None, log=print):
    key = os.environ.get("POSTIZ_API_KEY")
    if not key:
        raise PostizError("set POSTIZ_API_KEY (Postiz Settings -> Public API) in your environment first")
    _throttle(log)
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
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise PostizError(f"{method} {path}: HTTP {e.code} {e.read()[:400]!r}") from e


def integrations(cfg, log=print) -> list[dict]:
    return _req(cfg, "GET", "/integrations", log=log)


def upload(cfg, path: Path, log=print) -> dict:
    res = _req(cfg, "POST", "/upload", files=("file", path), log=log)
    return {"id": res.get("id"), "path": res.get("path")}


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
    times = cfg.get("slots", {}).get(platform) or ["18:00"]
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


def _settings(platform: str, pkg: dict, thumb: dict | None, flags: dict) -> dict:
    if platform == "youtube":
        s = {"__type": "youtube", "title": pkg["title"][:100], "type": "public",
             "selfDeclaredMadeForKids": "yes" if flags.get("selfDeclaredMadeForKids") else "no",
             "tags": [{"value": t.lstrip("#"), "label": t.lstrip("#")} for t in pkg.get("hashtags", [])]}
        if thumb:
            s["thumbnail"] = thumb
        return s
    if platform == "tiktok":
        return {"__type": "tiktok", "privacy_level": "PUBLIC_TO_EVERYONE", "duet": True, "stitch": True,
                "comment": True, "autoAddMusic": "no", "brand_content_toggle": False, "brand_organic_toggle": False,
                "video_made_with_ai": bool((flags.get("ai_label") or {}).get("tiktok", True)),
                "content_posting_method": "DIRECT_POST"}
    if platform == "instagram":
        return {"__type": "instagram", "post_type": "post", "is_trial_reel": False, "collaborators": []}
    return {"__type": platform}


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
        lang = pkg.get("language", "en")
        done = pkg.get("postiz", {})
        for platform, by_lang in pz.get("accounts", {}).items():
            if platform == "youtube" and dist.get("youtube", {}).get("mode") == "multi_audio" and \
                    lang != dist["youtube"].get("primary_language", "en"):
                continue                                   # ES = audio track on the EN video (manual in Studio)
            integ = (by_lang or {}).get(lang)
            if not integ or platform in done:
                continue
            out.append({"package": f, "pkg": pkg, "platform": platform, "lang": lang, "integration": integ})
    return out


def run(cfg_all: dict, dry_run: bool = False, log=print) -> int:
    pz = cfg_all.get("publishing", {}).get("postiz", {})
    if not pz.get("base_url"):
        log("publishing.postiz.base_url is not set in config/pipeline.json")
        return 2
    flags = cfg_all.get("publishing", {}).get("flags", {})
    if not dry_run:
        try:                                            # packages approved before thumbnails existed
            from publish import thumbs
            thumbs.run(log=log)
        except Exception as e:                          # never block scheduling on thumbnails
            log(f"thumbnails skipped: {e}")
    st = _load_state()
    todo = plan(cfg_all)
    if not todo:
        log("nothing to schedule (no approved packages without a Postiz post)")
        return 0
    uploaded: dict[str, dict] = {}
    for item in todo:
        f, pkg, platform, lang = item["package"], item["pkg"], item["platform"], item["lang"]
        d = f.parent
        when = next_slot(pz, platform, lang, st)
        caption = (d / "description.txt").read_text(encoding="utf-8") if (d / "description.txt").exists() else pkg["title"]
        if platform != "youtube":
            caption = pkg["title"] + "\n\n" + caption
        log(f"{'[dry run] ' if dry_run else ''}{platform:9} {lang}  {when:%Y-%m-%d %H:%M}  {pkg['title']}")
        if dry_run:
            st["taken"].setdefault(f"{platform}:{lang}", []).append(when.isoformat())
            continue
        key = str(d)
        if key not in uploaded:
            thumb = d / ((pkg.get("thumbnails") or [None])[0] or pkg.get("cover", ""))   # vc thumbs output first
            uploaded[key] = {"video": upload(pz, d / pkg["video"], log),
                             "cover": upload(pz, thumb, log) if thumb.is_file() and thumb != d else None}
        media = uploaded[key]
        body = {"type": "schedule", "date": when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                "shortLink": False, "tags": [],
                "posts": [{"integration": {"id": item["integration"]},
                           "value": [{"content": caption[:2200], "image": [media["video"]]}],
                           "settings": _settings(platform, pkg, media["cover"] if platform == "youtube" else None, flags)}]}
        res = _req(pz, "POST", "/posts", body=body, log=log)
        post_id = (res[0].get("postId") if isinstance(res, list) and res else res.get("id") or res.get("postId")) \
            if res else None
        pkg = json.loads(f.read_text(encoding="utf-8"))          # re-read: GUI may have changed it
        pkg.setdefault("postiz", {})[platform] = {"post": post_id, "scheduled_at": when.isoformat()}
        pkg["status"] = "scheduled"
        f.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
        st["taken"].setdefault(f"{platform}:{lang}", []).append(when.isoformat())
        _save_state(st)
    if dry_run:
        log("dry run: nothing was uploaded or scheduled")
    return 0


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="vc publish")
    ap.add_argument("--integrations", action="store_true", help="list connected Postiz channels")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    cfg = config.load()            # pipeline.json + this PC's pipeline.local.json
    pz = cfg.get("publishing", {}).get("postiz", {})
    try:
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
