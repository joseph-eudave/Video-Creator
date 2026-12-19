"""Checks a script's pictures against its animation style, so a video can never quietly become text slides.

check(script, style) returns errors the writer must fix (they join the revision loop). repair(script, style)
fixes only what is certain (a beat type written in capitals or with a known alias); it never invents a beat.
"""

from __future__ import annotations

import json
import math

try:
    from .styles import TEXT_ONLY
except ImportError:
    from styles import TEXT_ONLY

ALIASES = {"text": "statement", "title": "statement", "quote": "statement", "slide": "statement",
           "graph": "plot", "chart": "bars", "bar": "bars", "flow": "diagram", "flowchart": "diagram",
           "list": "steps", "bullets": "steps", "formula": "equation", "math": "equation", "icon": "icons",
           "3d": "scene", "model": "scene", "object": "scene", "blender": "scene", "exploded": "assembly",
           "parts": "assembly", "piano": "keyboard", "oscilloscope": "scope", "fft": "spectrum", "stat": "number"}


def _segs(script: dict) -> list[dict]:
    return [s for s in script.get("segments", []) if isinstance(s, dict)]


def repair(script: dict, style: dict | None) -> list[str]:
    """Normalise beat types in place. Returns one note per change."""
    notes, allowed = [], set((style or {}).get("allowed", []))
    for s in _segs(script):
        b = s.get("visual")
        if not isinstance(b, dict) or not isinstance(b.get("type"), str):
            continue
        t = b["type"].strip().lower().replace("-", "_").replace(" ", "_")
        t = ALIASES.get(t, t)
        if t != b["type"] and (not allowed or t in allowed):
            notes.append(f"{s.get('id')}: visual type {b['type']!r} read as {t!r}")
            b["type"] = t
    return notes


def kinds(script: dict) -> list[str | None]:
    return [(s.get("visual") or {}).get("type") if isinstance(s.get("visual"), dict) else None for s in _segs(script)]


def check(script: dict, style: dict | None) -> list[str]:
    """Errors when the pictures do not fit the style. With no style, only missing visuals and the text share."""
    segs = _segs(script)
    if not segs:
        return []
    errs, types = [], kinds(script)
    n = len(segs)
    if style:
        allowed = set(style["allowed"])
        for s, t in zip(segs, types):
            if t and t not in allowed:
                errs.append(f"{s.get('id')}: visual type {t!r} is not part of the {style['label']} style "
                            f"(use one of: {', '.join(style['main'])})")
        main = sum(1 for t in types if t in style["main"])
        need = max(1, math.ceil(style["min_main"] * n))
        if main < need:
            others = [f"{x.get('id')} ({t})" for x, t in zip(segs, types) if t not in style["main"]][:need - main + 2]
            errs.append(f"only {main} of {n} segments use a {style['label']} main beat ({', '.join(style['main'])}); "
                        f"at least {need} must - turn {need - main} of {', '.join(others)} into one, e.g. "
                        f"{json.dumps(style['example'])}")
    max_text = (style or {}).get("max_text", 0.34)
    text = [s.get("id") for s, t in zip(segs, types) if t in TEXT_ONLY or t is None]
    allowed_text = max(1, math.floor(max_text * n)) if n > 2 else 1
    if len(text) > allowed_text:
        errs.append(f"{len(text)} of {n} segments show only text ({', '.join(map(str, text))}); at most "
                    f"{allowed_text} may - give them an animated beat")
    return errs


def text_share(script: dict) -> float:
    t = kinds(script)
    return (sum(1 for k in t if k in TEXT_ONLY or k is None) / len(t)) if t else 0.0


def promote(script: dict, style: dict | None) -> list[str]:
    """Last step after the revision loop gave up, when a style with scene beats still has too few main beats: an
    icons beat (2-4 real things in a row) becomes a 3D scene of the same icons floating in depth, until the share
    is met. Nothing is invented: the scene shows exactly what the icons showed. Returns one note per change."""
    if not style or "scene" not in style.get("main", []):
        return []
    segs, notes = _segs(script), []
    n = len(segs)
    need = max(1, math.ceil(style["min_main"] * n))
    have = sum(1 for t in kinds(script) if t in style["main"])
    for s in segs:
        if have >= need:
            break
        b = s.get("visual")
        names = [str(x) for x in (b.get("names") or [])] if isinstance(b, dict) and b.get("type") == "icons" else []
        if not 2 <= len(names) <= 4:
            continue
        labels = list(b.get("labels") or [])
        xs = [round(-0.6 + 1.2 * i / (len(names) - 1), 2) for i in range(len(names))]
        items = []
        for i, (nm, x) in enumerate(zip(names, xs)):
            it = {"kind": "icon", "name": nm, "at": [x, 0], "size": 0.3, "motion": "float", "start": round(0.12 * i, 2)}
            if i < len(labels) and str(labels[i]).strip():
                it["label"] = " ".join(str(labels[i]).split()[:4])
            items.append(it)
        s["visual"] = {"type": "scene", "style": "3d", "camera": "push_in", "items": items, "repaired_from": "icons"}
        have += 1
        notes.append(f"{s.get('id')}: icons shown as a 3D scene of the same icons (style needs {need} main beats)")
    return notes
