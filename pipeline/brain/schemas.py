"""JSON Schemas for every brain reply, plus a small checker.

The schemas are passed to the model where the backend supports it (claude -p --json-schema, Ollama's
"format"), and every reply is checked here whatever the backend, so a malformed reply gets one retry with
the exact problem instead of failing later in the build. They list only what the pipeline reads: extra
keys are allowed, so prompts can grow without breaking old replies.
"""

from __future__ import annotations

STR = {"type": "string"}
STRS = {"type": "array", "items": STR}

SEGMENT = {
    "type": "object",
    "required": ["id", "narration"],              # "visual" is optional: hand-made lessons (fourier) have their own scene.py
    "properties": {
        "id": {"type": "string", "pattern": r"^s\d{2,3}$"},
        "kind": STR,
        "narration": {"type": "string", "minLength": 1},
        "on_screen": STRS,
        "visual": {"type": "object", "required": ["type"], "properties": {"type": STR}},
        "duration_s": {"type": "number"},
        "math": {"type": "array", "items": {"type": "object", "required": ["expr"],
                                             "properties": {"expr": STR, "claim": STR, "unit": STR}}},
        "cite": STR,
    },
}

SCRIPT = {
    "type": "object",
    "required": ["title", "segments"],
    "properties": {
        "title": STR,
        "language": STR,
        "objectives": STRS,
        "segments": {"type": "array", "minItems": 1, "items": SEGMENT},
        "ui": {"type": "object"},
        "packaging": {"type": "object", "properties": {"title": STR, "description": STR, "hashtags": STRS,
                                                       "thumbnail_text": STR, "thumbnail_prompt": STR}},
        "sources": STRS,
    },
}

PLAN = {
    "type": "object",
    "required": ["lessons"],
    "properties": {"lessons": {"type": "array", "minItems": 1, "items": {
        "type": "object", "required": ["title", "objective"],
        "properties": {"id": STR, "title": STR, "objective": STR, "search_question": STR, "hook_idea": STR,
                       "key_visual": STR, "visual_beats": STRS, "facts_to_verify": STRS}}}},
}

WRITE_EN = {
    "type": "object",
    "required": ["script"],
    "properties": {"hooks": STRS, "chosen_hook": {"type": "integer"}, "script": SCRIPT},
}

WRITE_NATIVE = {
    "type": "object",
    "required": ["script"],
    "properties": {"script": SCRIPT, "glossary_proposed": {"type": "object"}},
}

REVISE = {"type": "object", "required": ["script"], "properties": {"script": SCRIPT}}

REVIEW = {
    "type": "object",
    "required": ["claims"],
    "properties": {
        "claims": {"type": "array", "items": {
            "type": "object", "required": ["segment", "claim", "verdict"],
            "properties": {"segment": STR, "claim": STR, "verdict": {"enum": ["correct", "wrong", "uncertain"]},
                           "fix": STR, "cite": STR}}},
        "tone": STRS, "removable": STRS, "one_idea": {"type": "boolean"}, "takeaway_ok": {"type": "boolean"},
        "sources": STRS,
    },
}

INBOX_REPLY = {
    "type": "object",
    "required": ["action"],
    "properties": {"action": {"enum": ["reply", "needs_owner", "skip"]}, "reply": STR, "why": STR},
}

GUI_CHAT = {"type": "object", "required": ["reply"], "properties": {"reply": STR}}

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}


def problems(value, schema: dict, path: str = "$", limit: int = 12) -> list[str]:
    """What is wrong with value against the subset of JSON Schema used above (empty list when fine)."""
    out: list[str] = []
    _walk(value, schema, path, out)
    return out[:limit]


def _walk(v, s: dict, path: str, out: list[str]) -> None:
    t = s.get("type")
    if t:
        py = _TYPES[t]
        if isinstance(v, bool) and t in ("integer", "number") or not isinstance(v, py):
            out.append(f"{path}: expected {t}, got {type(v).__name__}")
            return
    if "enum" in s and v not in s["enum"]:
        out.append(f"{path}: {v!r} is not one of {s['enum']}")
    if isinstance(v, str):
        if len(v) < s.get("minLength", 0):
            out.append(f"{path}: empty")
        if "pattern" in s:
            import re
            if not re.search(s["pattern"], v):
                out.append(f"{path}: {v!r} does not match {s['pattern']}")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                out.append(f"{path}: missing {k!r}")
        for k, sub in s.get("properties", {}).items():
            if k in v and v[k] is not None:
                _walk(v[k], sub, f"{path}.{k}", out)
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0):
            out.append(f"{path}: needs at least {s['minItems']} item(s)")
        if "items" in s:
            for i, x in enumerate(v):
                _walk(x, s["items"], f"{path}[{i}]", out)
