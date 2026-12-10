"""Publish state that must survive a rebuild.

The Package stage writes out/publish/<lesson>-<lang>/package.json from the build. Later steps add to the
same file: the owner's review in the GUI, thumbnails, and the Postiz post ids. A rebuild used to write a
fresh file and lose all of that, so approving again could schedule the same video twice.

merge() keeps those keys from the existing file. When the video was already scheduled, the package stays
"scheduled" (Postiz will not post it again) and is flagged so the owner knows the scheduled post still
uses the old upload. Otherwise a rebuild goes back to "awaiting spot-check", since the video changed,
and the earlier review is kept in review_history.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

# Keys written after the build (GUI review, thumbs.py, postiz.py). The build never owns them.
KEPT_KEYS = ("postiz", "privacy", "thumbnails", "thumbnail_source", "licences", "review_note", "reviewed_at", "review_history")
REVIEWED = ("approved", "needs fix", "rejected")


def load(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def merge(old: dict | None, new: dict, now: str | None = None) -> dict:
    """The package.json to write: the build's fresh fields plus everything later steps added to `old`."""
    if not old:
        return new
    out = dict(new)
    for k in KEPT_KEYS:
        if k in old:
            out[k] = old[k]
    status = old.get("status")
    if old.get("postiz"):
        out["status"] = "scheduled" if status == "scheduled" else status or out.get("status")
        out["rebuilt_after_scheduling"] = now or time.strftime("%Y-%m-%dT%H:%M:%S")
        out["needs_attention"] = True
    elif status in REVIEWED:
        hist = list(old.get("review_history") or [])
        hist.append({"status": status, "note": old.get("review_note", ""), "at": old.get("reviewed_at"),
                     "superseded_by_rebuild": now or time.strftime("%Y-%m-%dT%H:%M:%S")})
        out["review_history"] = hist[-10:]
    return out


def write(path: Path, new: dict) -> dict:
    pkg = merge(load(path), new)
    path.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    return pkg
