"""Topics scheduler: pick a topic, add your own instructions, queue a batch of scripts.

A batch is one GUI job, `vc new "<topic>" --slug <topic>-batch-N --lessons N --scripts-only ...`: the brain plans
the topic into N lessons and writes, checks and fact-checks every script in every language, then stops. Nothing
is voiced or rendered; the owner reads the scripts (GUI Create tab) and builds the ones he wants with `vc build`.

The batch goes into the GUI job queue (core/jobs.py), the same queue as every other job: one job at a time, the
order can be changed, a waiting batch can be edited or cancelled, the Claude plan limit pauses it, and a batch cut
off by closing the GUI carries on with `vc write` (never a build). A batch may wait for a start time ("start
at"); until then the worker runs the jobs behind it.

The list of topics (catalog) has three parts:
  - config/topic-catalog.json: hand-kept topics (Sinwave Topic 1 and 2 with their briefs, sine wave, Fourier,
    high-pass filter) and topics the owner adds in the GUI ("mine").
  - config/series.json: the backlog seeds of every pillar, per language.
  - topics/*/topic.json: every topic made before on this PC (test topics marked).
A topic that reads as finance, health, legal or political advice is listed but cannot be queued (the planner
refuses it: publish/disclosure.py).

Step card: core/TOPIC_SCHEDULER_STEP_CARD.md. Guide: core/TOPIC_SCHEDULER_GUIDE.md.

Why not an outside scheduler (APScheduler, Huey, Celery, n8n): the GUI queue already runs one job at a time from
SQLite, survives a closed GUI and pauses on the Claude limit; a start time is one column on that table. Batch
generators such as MoneyPrinterTurbo make whole videos from a keyword with their own script writer, which would
skip our planner, fact-check and script rules.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from . import config

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
MAX_INSTRUCTIONS = 1500              # what `vc new --note` keeps (the planner and every lesson brief see it)
MAX_AHEAD_DAYS = 14                  # a start time further away than this is a mistake, not a plan
SLUG_BASE_LEN = 40


def catalog_file(root: Path | None = None) -> Path:
    return Path(root or config.ROOT) / "config" / "topic-catalog.json"


def slugify(text: str) -> str:
    """Same rule as brain.writer.slugify (kept here so the GUI doesn't load the brain to list topics)."""
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:48] or "topic"


def _read(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _blocked(text: str) -> str | None:
    try:
        from publish import disclosure
    except ImportError:                                   # core used without pipeline/ on the path
        return None
    cat = disclosure.sensitive(text)
    return (f"reads as {cat} advice; a synthetic narrator never gives finance, health, legal or political advice, "
            "so the planner refuses it. Reword it as how something works") if cat else None


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore")
                  .decode().lower()).strip()


def catalog(cfg: dict | None = None, root: Path | None = None) -> dict:
    """Every topic that can be queued: {"topics": [...], "groups": [names in order]}."""
    root = Path(root or config.ROOT)
    cfg = cfg if cfg is not None else {}
    out, seen = [], set()

    def add(e: dict) -> None:
        key = _norm(e["topic"])
        if not key or key in seen:
            return
        seen.add(key)
        briefs = e.get("briefs")
        e = {"lessons": 3, "languages": [], "guide": None, "series": None, "briefs": None, "instructions": "",
             "from": "", "mine": False, "made": [], "test": False, **e}
        e["briefs_ok"] = bool(briefs) and (root / str(briefs)).is_file()
        e["blocked"] = _blocked(e["topic"])
        out.append(e)

    for e in _read(catalog_file(root), {}).get("topics", []):
        if isinstance(e, dict) and ID_RE.match(str(e.get("id", ""))) and str(e.get("topic", "")).strip():
            add({k: e[k] for k in e if not k.startswith("_")})

    made: dict[str, list] = {}
    prefixes = tuple((cfg.get("output") or {}).get("test_prefixes") or ("test-", "bl1-"))
    for tj in sorted((root / "topics").glob("*/topic.json")):
        t = _read(tj, {})
        text = str(t.get("topic") or "").strip()
        if not text:
            continue
        slug = tj.parent.name
        n = len(_read(tj.parent / "plan.json", {}).get("lessons", []))
        made.setdefault(_norm(text), []).append({"slug": slug, "lessons": n})
        add({"id": "folder-" + slugify(slug)[:50], "topic": text,
             "group": "Tests made before" if slug.startswith(prefixes) or t.get("test") else "Made before on this PC",
             "lessons": max(1, min(12, n or 3)), "languages": t.get("languages") or [], "guide": t.get("guide"),
             "series": t.get("series"), "instructions": "", "from": f"topics/{slug}",
             "test": slug.startswith(prefixes) or bool(t.get("test"))})

    ser = _read(root / "config" / "series.json", {})
    for p in ser.get("pillars", []):
        for lang, seeds in (p.get("seeds") or {}).items():
            for i, s in enumerate(seeds, 1):
                add({"id": f"seed-{p['id']}-{lang}-{i}", "topic": s, "group": f"Backlog ideas: {p.get('name', p['id'])}",
                     "lessons": 3, "languages": [lang], "guide": None, "series": p["id"],
                     "from": f"config/series.json, pillar {p['id']}"})

    for e in out:                                          # which folders already hold this topic
        e["made"] = made.get(_norm(e["topic"]), [])
    groups = []
    for e in out:
        if e["group"] not in groups:
            groups.append(e["group"])
    return {"topics": out, "groups": groups}


def find(tid: str, cfg: dict | None = None, root: Path | None = None) -> dict | None:
    return next((e for e in catalog(cfg, root)["topics"] if e["id"] == tid), None)


def start_time(value, now: float | None = None) -> float | None:
    """The batch's start time from the form: empty = as soon as its turn comes; "HH:MM" = the next time the clock
    shows it (today, else tomorrow); "YYYY-MM-DDTHH:MM" = that day (a date-time field). Local time of this PC."""
    v = str(value or "").strip()
    if not v or v.lower() == "now":
        return None
    now = time.time() if now is None else now
    base = datetime.fromtimestamp(now)
    if re.fullmatch(r"\d{1,2}:\d{2}", v):
        h, m = map(int, v.split(":"))
        if not (0 <= h < 24 and 0 <= m < 60):
            raise ValueError("start time: HH:MM, e.g. 23:30")
        at = base.replace(hour=h, minute=m, second=0, microsecond=0)
        if at.timestamp() <= now:
            at += timedelta(days=1)
    else:
        try:
            at = datetime.fromisoformat(v.replace(" ", "T"))
        except ValueError:
            raise ValueError("start time: HH:MM or YYYY-MM-DDTHH:MM") from None
        if at.tzinfo is not None:
            at = at.astimezone().replace(tzinfo=None)
    ts = at.timestamp()
    if ts <= now:
        return None                                        # in the past: run when its turn comes
    if ts - now > MAX_AHEAD_DAYS * 86400:
        raise ValueError(f"start time: at most {MAX_AHEAD_DAYS} days ahead")
    return ts


def batch_slug(entry: dict, taken: set[str] | frozenset = frozenset(), root: Path | None = None) -> str:
    """A new topic folder for this batch: <topic>-batch-N, the first N with no folder and no waiting job."""
    root = Path(root or config.ROOT)
    base = entry["id"] if not entry["id"].startswith(("folder-", "seed-", "custom")) else slugify(entry["topic"])
    base = base[:SLUG_BASE_LEN].strip("-") or "topic"
    for n in range(1, 1000):
        slug = f"{base}-batch-{n}"
        if slug not in taken and not (root / "topics" / slug).exists():
            return slug
    raise ValueError("no free batch number for this topic")


def form_body(entry: dict, form: dict, root: Path | None = None) -> dict:
    """The New-topic fields (gui.server.check_new_topic) for one batch of scripts."""
    root = Path(root or config.ROOT)
    raw = form.get("instructions")
    if raw is None:                                        # not sent at all: the topic's own default instructions
        raw = entry.get("instructions") or ""
    instructions = " ".join(str(raw).split())
    if len(instructions) > MAX_INSTRUCTIONS:
        raise ValueError(f"custom instructions: at most {MAX_INSTRUCTIONS} characters ({len(instructions)} now)")
    langs = form.get("languages") or entry.get("languages") or []
    body = {"topic": entry["topic"], "lessons": int(form.get("lessons") or entry.get("lessons") or 3),
            "note": instructions or None, "languages": langs, "scripts_only": True}
    for k in ("guide", "series"):
        v = form.get(k) if form.get(k) is not None else entry.get(k)
        if v:
            body[k] = v
    for k in ("style", "preset"):
        if form.get(k):
            body[k] = form[k]
    if form.get("profiles"):
        body["profiles"] = form["profiles"]
    use_briefs = form.get("use_briefs", True)
    if entry.get("briefs") and use_briefs not in (False, "false", 0, "0"):
        f = (root / str(entry["briefs"])).resolve()
        if not f.is_file():
            raise ValueError(f"the briefs file {entry['briefs']} is missing")
        body["source"] = str(f)
    return body


def make_batch(cfg: dict, form: dict, check, taken: set[str] | frozenset = frozenset(), now: float | None = None,
               root: Path | None = None) -> dict:
    """One batch from the Topics form: {"title", "args", "slug", "after", "entry"}.

    form: id (a catalog topic) or topic (typed text), lessons, languages, instructions, guide, style, preset,
    profiles, use_briefs, start_at. check: gui.server.check_new_topic (validates every field and builds the
    `vc new` arguments), passed in so this module doesn't load the GUI."""
    root = Path(root or config.ROOT)
    tid = str(form.get("id") or "").strip()
    if tid:
        entry = find(tid, cfg, root)
        if not entry:
            raise ValueError(f"no topic '{tid}' in the list")
    else:
        text = " ".join(str(form.get("topic") or "").split())
        if not text:
            raise ValueError("pick a topic from the list, or type one")
        entry = {"id": "custom", "topic": text, "lessons": 3, "languages": [], "guide": None, "series": None,
                 "briefs": None, "blocked": _blocked(text)}
    if entry.get("blocked"):
        raise ValueError(f"'{entry['topic']}' {entry['blocked']}")
    body = form_body(entry, form, root)
    args = check(cfg, body)
    if "--scripts-only" not in args:                      # never let a batch fall through to a full build
        raise ValueError("internal: the batch lost --scripts-only")
    slug = str(form.get("slug") or "").strip() or batch_slug(entry, taken, root)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,80}", slug) or (root / "topics" / slug).exists() or slug in taken:
        raise ValueError(f"topic folder '{slug}' is taken; leave the folder name empty for a new one")
    args += ["--slug", slug]
    after = start_time(form.get("start_at"), now)
    n = body["lessons"]
    title = f"Scripts: {entry['topic'][:70]} ({n} script{'s' if n != 1 else ''}, {', '.join(body['languages']) or 'default languages'})"
    return {"title": title, "args": args, "slug": slug, "after": after, "entry": entry}


def save_mine(form: dict, root: Path | None = None) -> dict:
    """Add a topic to the list (config/topic-catalog.json, "mine": true). The file is shared through git."""
    root = Path(root or config.ROOT)
    text = " ".join(str(form.get("topic") or "").split())
    if not text or len(text) > 200:
        raise ValueError("topic: 1 to 200 characters")
    f = catalog_file(root)
    data = _read(f, {"topics": []})
    data.setdefault("topics", [])
    if any(_norm(e.get("topic", "")) == _norm(text) for e in data["topics"]):
        raise ValueError("that topic is already in the list")
    tid = "mine-" + slugify(text)[:50]
    langs = [x for x in form.get("languages") or [] if isinstance(x, str) and re.fullmatch(r"[a-z]{2}", x)]
    instructions = " ".join(str(form.get("instructions") or "").split())[:MAX_INSTRUCTIONS]
    entry = {"id": tid, "topic": text, "group": "My topics", "lessons": max(1, min(12, int(form.get("lessons") or 3))),
             "languages": langs, "instructions": instructions, "mine": True, "from": time.strftime("added in the GUI %Y-%m-%d")}
    for k in ("guide", "series"):
        if form.get(k) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", str(form[k])):
            entry[k] = str(form[k])
    data["topics"].append(entry)
    _write(f, data)
    return entry


def remove_mine(tid: str, root: Path | None = None) -> bool:
    """Take a topic the owner added off the list. Hand-kept topics stay."""
    f = catalog_file(root)
    data = _read(f, {"topics": []})
    keep = [e for e in data.get("topics", []) if not (e.get("id") == tid and e.get("mine"))]
    if len(keep) == len(data.get("topics", [])):
        return False
    data["topics"] = keep
    _write(f, data)
    return True


def _write(f: Path, data: dict) -> None:
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, f)
