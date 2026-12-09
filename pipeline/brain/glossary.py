"""Channel glossary (config/glossary.json) + per-topic terms: what the native writer must use,
and a check that it did.

    for_script(cfg_glossary, topic, en_script, "es") -> {"sine wave": "onda senoidal", ...} only terms the EN script uses
    check(es_script, en_script, "es", entries)       -> warnings for missing terms
"""

from __future__ import annotations

import json
import re
import unicodedata

from core import config


def load() -> dict:
    f = config.ROOT / "config" / "glossary.json"
    return json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else {}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return " " + " ".join(re.findall(r"[a-z0-9]+", t)) + " "


def _variants(en: str) -> list[str]:
    base = en.replace("-", " ")
    return list({base, base + "s", base + "es"})


def _text(script: dict) -> str:
    parts = []
    for s in script.get("segments", []):
        parts.append(s.get("narration", ""))
        parts += [str(x) for x in s.get("on_screen", [])]
    return _norm(" ".join(parts))


def _has(text: str, term: str) -> bool:
    """Each word of the term may take an ending: onda senoidal ~ ondas senoidales, armonico ~ armonicos."""
    ws = _norm(term).split()
    return bool(ws) and re.search(r"\b" + r"\w*\s+".join(map(re.escape, ws)) + r"\w*\b", text) is not None


def entries(lang: str, topic: dict | None = None) -> dict[str, dict]:
    """Channel entries merged with the topic's own glossary (topic wins). Values: {'term', 'also'}."""
    out = {k: v for k, v in load().get(lang, {}).items()}
    for k, v in ((topic or {}).get("glossary", {}).get(lang, {}) or {}).items():
        out[k] = v if isinstance(v, dict) else {"term": str(v)}
    return out


def for_script(lang: str, topic: dict, en_script: dict) -> dict[str, str]:
    text = _text(en_script)
    ents = entries(lang, topic)
    return {en: e["term"] for en, e in ents.items() if any(_norm(v) in text for v in _variants(en))}


def check(script: dict, en_script: dict, lang: str, topic: dict | None = None) -> list[str]:
    text = _text(script)
    en_text = _text(en_script)
    warns = []
    for en, e in entries(lang, topic).items():
        if not any(_norm(v) in en_text for v in _variants(en)):
            continue
        ok = [e["term"]] + list(e.get("also", []))
        if not any(_has(text, t) for t in ok):
            warns.append(f"glossary: '{en}' should be '{e['term']}' in {lang}")
    return warns
