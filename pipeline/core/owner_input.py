"""The owner's own part in every lesson (research 2026-12-20, suggestion 1).

YouTube's inauthentic-content policy does not pay for AI content made from generic templates "without adding the
creator's original, authentic insights or perspective". So every lesson carries at least one thing Joseph gave it
before it can be published: a line, an opinion, a real example from his own production work, or a rewrite he
approved in the Editor tab. It is recorded in the lesson folder, shown in READY.md, kept in the making-of record,
and a publish package without it is held back (`vc publish` skips it, the package says why).

    vc owner topics\\x --lesson 01-a --kind opinion --text "I cut 200 Hz on every vocal first"
    vc owner topics\\x --lesson 01-a                     # what is recorded, and whether it is enough

File: topics/<topic>/lessons/<lesson>/owner_input.json
  {"entries": [{"kind": "opinion", "text": "...", "lang": "en", "segment": "s04", "at": "2026-12-21T10:00:00",
                "by": "owner (cli)"}]}
Lines, opinions and examples given before the script is written go into the writer's brief (the writer uses them
in the owner's words); given afterwards, they are a note on the lesson, and an Editor rewrite records itself.
An "approval" alone (the owner watched it and said yes) is recorded but does not count: it is not his own input.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

FILE = "owner_input.json"
KINDS = ("line", "opinion", "example", "rewrite", "approval")
COUNTS = ("line", "opinion", "example", "rewrite")      # what makes the lesson his; an approval alone does not
FOR_WRITER = ("line", "opinion", "example")
MAX_TEXT = 600


def path(ldir: Path) -> Path:
    return Path(ldir) / FILE


def entries(ldir: Path) -> list[dict]:
    try:
        data = json.loads(path(ldir).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    return [e for e in data.get("entries", []) if isinstance(e, dict) and e.get("kind") in KINDS]


def add(ldir: Path, kind: str, text: str, lang: str | None = None, segment: str | None = None,
        by: str = "owner") -> dict:
    """Record one piece of owner input. Keeps every earlier entry."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    text = " ".join(str(text or "").split())
    if not text:
        raise ValueError("the owner input is empty")
    if len(text) > MAX_TEXT:
        raise ValueError(f"keep it under {MAX_TEXT} characters")
    if lang is not None and not (isinstance(lang, str) and len(lang) == 2 and lang.isalpha()):
        raise ValueError("bad language")
    ldir = Path(ldir)
    if not ldir.is_dir():
        raise FileNotFoundError(f"no lesson folder {ldir}")
    e = {"kind": kind, "text": text, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": by}
    if lang:
        e["lang"] = lang
    if segment:
        e["segment"] = str(segment)
    all_ = entries(ldir) + [e]
    path(ldir).write_text(json.dumps({"entries": all_}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return e


def status(ldir: Path) -> dict:
    """{"ok": True when at least one line, opinion, example or approved rewrite is recorded, "kinds", "count",
    "summary": one line for READY.md and the GUI}."""
    es = entries(ldir)
    own = [e for e in es if e["kind"] in COUNTS]
    kinds = sorted({e["kind"] for e in own})
    if own:
        last = own[-1]
        summary = f"{len(own)} owner input(s) ({', '.join(kinds)}); latest {last['kind']} {last.get('at', '')[:10]}: " \
                  f"\"{last['text'][:80]}\""
    else:
        summary = "MISSING: no owner line, opinion, example or approved rewrite yet (vc owner ... --kind ... --text ...)"
    return {"ok": bool(own), "kinds": kinds, "count": len(own), "summary": summary}


def for_writer(ldir: Path) -> list[dict]:
    """Lines, opinions and examples the writer must use, in the owner's words."""
    return [{"kind": e["kind"], "text": e["text"]} for e in entries(ldir) if e["kind"] in FOR_WRITER]


def required(cfg: dict) -> bool:
    """publishing.owner_input_required (default on): a package without owner input is not published."""
    return bool(cfg.get("publishing", {}).get("owner_input_required", True))
