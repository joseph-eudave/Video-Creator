"""JSON Schemas for every brain reply, plus a small checker.

The schemas are passed to the model where the backend supports it (claude -p --json-schema, Ollama's
"format"), and every reply is checked here whatever the backend, so a malformed reply gets one retry with
the exact problem instead of failing later in the build. They list only what the pipeline reads: extra
keys are allowed, so prompts can grow without breaking old replies.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from visuals.beats import anchor_schema, beat_schema  # noqa: E402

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
        "visual": beat_schema(),                 # one known beat type with the fields it needs (visuals/beats.py)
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
        "anchor": anchor_schema(),               # optional object kept on screen across segments (visuals/beats.py)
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
                       "key_visual": STR, "cold_open": STR, "summary": STR, "visual_beats": STRS,
                       "facts_to_verify": STRS}}}},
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

NATIVE_SEGMENT = {"type": "object", "required": ["segment"], "properties": {"segment": SEGMENT}}   # core/editor.redo_in

SEGMENT_ID = re.compile(r"s\d{2,3}")


def mend(data):
    """Fix, without asking the model again, what can be fixed mechanically. Now: segment ids. A local model may
    name an extra segment "s01_demo" or repeat an id; ids are only labels within one language's script (voice
    takes, timing and retakes are per language), so the segments are renumbered s01, s02... in their order.
    Returns notes for the log (empty when nothing changed)."""
    script = data.get("script") if isinstance(data, dict) and isinstance(data.get("script"), dict) else data
    segs = script.get("segments") if isinstance(script, dict) else None
    if not isinstance(segs, list) or not all(isinstance(x, dict) for x in segs):
        return []
    ids = [x.get("id") for x in segs]
    if all(isinstance(i, str) and SEGMENT_ID.fullmatch(i) for i in ids) and len(set(ids)) == len(ids):
        return []
    width = 3 if len(segs) > 99 else 2
    for n, x in enumerate(segs, 1):
        x["id"] = f"s{n:0{width}d}"
    return [f"segment ids {', '.join(repr(i) for i in ids)} renumbered s01..{segs[-1]['id']}"]


REVISE = {"type": "object", "required": ["script"], "properties": {"script": SCRIPT}}

REVIEW = {
    "type": "object",
    "required": ["claims"],
    "properties": {
        "claims": {"type": "array", "items": {
            "type": "object", "required": ["segment", "claim", "verdict"],
            "properties": {"segment": STR, "claim": STR, "verdict": {"enum": ["correct", "wrong", "uncertain"]},
                           "fix": STR, "cite": STR}}},
        "tone": STRS, "removable": STRS, "promise": STRS, "one_idea": {"type": "boolean"}, "takeaway_ok": {"type": "boolean"},
        "sources": STRS,
    },
}

INBOX_REPLY = {
    "type": "object",
    "required": ["action"],
    "properties": {"action": {"enum": ["reply", "needs_owner", "skip"]}, "reply": STR, "why": STR},
}

WEB_ANSWER = {"type": "object", "required": ["answer", "citations"], "properties": {        # brain/websearch.ask
    "answer": STR,
    "citations": {"type": "array", "minItems": 1, "items": {
        "type": "object", "required": ["source", "quote"],
        "properties": {"source": {"type": "string", "pattern": "^S[0-9]{1,2}$"}, "quote": STR}}}}}
GUI_CHAT = {"type": "object", "required": ["reply"], "properties": {"reply": STR}}
# long video -> Shorts (core/shorts.py): clips as numbered sentence ranges of the transcript
SHORTS = {"type": "object", "required": ["clips"], "properties": {"clips": {"type": "array", "items": {
    "type": "object", "required": ["first", "last", "title"],
    "properties": {"first": {"type": "integer"}, "last": {"type": "integer"}, "title": STR, "hook": STR,
                   "score": {"type": "integer"}, "why": STR}}}}}

TOPIC_GUIDE = {"type": "object", "required": ["markdown"],
               "properties": {"id": STR, "markdown": {"type": "string", "minLength": 20}}}

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}


def problems(value, schema: dict, path: str = "$", limit: int = 12) -> list[str]:
    """What is wrong with value against the subset of JSON Schema used above (empty list when fine)."""
    out: list[str] = []
    _walk(value, schema, path, out)
    return out[:limit]


def _any_of(v, branches: list[dict], path: str, out: list[str]) -> None:
    """anyOf: fine when one branch fits. For beats (branches told apart by "type") name the real problem:
    an unknown type, or what the chosen type is missing."""
    found = []
    for b in branches:
        bad: list[str] = []
        _walk(v, b, path, bad)
        if not bad:
            return
        found.append((b, bad))
    kinds = [k for b, _ in found for k in b.get("properties", {}).get("type", {}).get("enum", [])]
    if isinstance(v, dict) and kinds:
        same = [bad for b, bad in found if v.get("type") in b.get("properties", {}).get("type", {}).get("enum", [])]
        if same:
            out.extend(same[0])
        else:
            out.append(f"{path}.type: {v.get('type')!r} is not one of {kinds}")
        return
    out.append(f"{path}: fits none of the allowed shapes ({found[0][1][0]})")


def _walk(v, s: dict, path: str, out: list[str]) -> None:
    if "anyOf" in s:
        _any_of(v, s["anyOf"], path, out)
        return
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


def for_style(schema: dict, allowed: list[str] | None) -> dict:
    """A copy of a script schema where every segment must have a visual whose type is one of `allowed`.
    Backends that constrain decoding (claude --json-schema, Ollama "format", LM Studio response_format)
    then cannot leave a picture out or invent a type; the checker above enforces it for every backend."""
    import copy
    out = copy.deepcopy(schema)
    if not allowed:
        return out

    def walk(s):
        if isinstance(s, dict):
            props = s.get("properties", {})
            if "narration" in props and "visual" in props:
                s["required"] = list(dict.fromkeys(list(s.get("required", [])) + ["visual"]))
                vis = props["visual"]
                vis.setdefault("properties", {})["type"] = {"type": "string", "enum": list(allowed)}
            for v in s.values():
                walk(v)
        elif isinstance(s, list):
            for v in s:
                walk(v)
    walk(out)
    return out


SFX_CUE = {"anyOf": [STR, STRS, {"type": "object", "required": ["tag"], "properties": {"tag": STR, "at": STR}}]}
EDIT_SCENES = {                                                     # core/editor.propose (GUI Editor tab)
    "type": "object",
    "required": ["scenes", "note"],
    "properties": {
        "note": STR,
        "narrator": STR,
        "scenes": {"type": "array", "items": {
            "type": "object", "required": ["id"],
            "properties": {"id": {"type": "string", "pattern": r"^s\d{2,3}$"}, "narration": {"type": "string", "minLength": 1},
                           "on_screen": STRS, "visual": beat_schema(), "sfx": SFX_CUE,
                           "sfx_off": {"type": "boolean"}, "reread": {"type": "boolean"}}}},
    },
}
