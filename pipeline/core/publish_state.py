"""Publish state that must survive a rebuild.

The Package stage writes out/publish/<lesson>-<lang>/package.json from the build. Later steps add to the
same file: the owner's review in the GUI, thumbnails, and the Postiz post ids. A rebuild used to write a
fresh file and lose all of that, so approving again could schedule the same video twice.

merge() keeps those keys from the existing file. A rebuild means the video changed, so the package always
goes back to "awaiting spot-check" and the earlier review is kept in review_history. When some platforms were
already scheduled, their Postiz ids stay (they are never posted again) and the package is flagged, because
those posts still use the old upload; the platforms still missing wait for a new approval, so an unreviewed
video never goes out. Drawn thumbnails stay while the title and the thumbnail's words and idea are the same (one scene
redone keeps the owner's pick); otherwise, or when they are cover frames, a rebuild drops them (kept in
previous_thumbnails) and the next publish run makes fresh ones.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

# Keys written after the build (GUI review, thumbs.py, postiz.py). The build never owns them.
KEPT_KEYS = ("postiz", "privacy", "licences", "review_note", "reviewed_at", "review_history")
THUMB_KEYS = ("thumbnails", "thumbnail_source")
THUMB_FROM = ("title", "thumbnail_text", "thumbnail_prompt", "thumbnail_prompts")     # what a thumbnail is drawn from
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
    stamp = now or time.strftime("%Y-%m-%dT%H:%M:%S")
    if any(old.get(k) for k in THUMB_KEYS):
        thumbs = {k: old[k] for k in THUMB_KEYS if k in old}
        same = all(old.get(k) == new.get(k) for k in THUMB_FROM) and old.get("thumbnail_source") not in (None, "cover-frame")
        out.update(thumbs if same else {"previous_thumbnails": thumbs})
    status = old.get("status")
    if old.get("postiz"):
        out["rebuilt_after_scheduling"] = stamp
        out["needs_attention"] = True
    if status in REVIEWED or status == "scheduled":
        hist = list(old.get("review_history") or [])
        hist.append({"status": status, "note": old.get("review_note", ""), "at": old.get("reviewed_at"),
                     "superseded_by_rebuild": stamp})
        out["review_history"] = hist[-10:]
    return out


def write(path: Path, new: dict) -> dict:
    pkg = merge(load(path), new)
    path.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    return pkg
