"""Fact list gate: every number, year and named fact a video shows or says comes from a fact list with a source.

The fact list sits next to the script: lessons/<id>/factlist.json

    {"facts": [{"id": "speed-of-sound",
                "claim": "Sound travels at about 343 m/s in dry air at 20 °C",
                "kind": "number",                  number | year | name
                "value": 343, "unit": "m/s",       for a name: "value": "Joseph Fourier"
                "also": [20, 1235],                optional: other numbers the same quote supports (the 20 °C
                                                   condition, a rounded form, a unit conversion)
                "source": {"title": "Speed of sound", "publisher": "Encyclopaedia Britannica",
                           "url": "https://www.britannica.com/science/sound-physics/The-speed-of-sound"},
                "quote": "the words from the source that state it, copied exactly",
                "read_on": "2026-12-16"}]}

check(script, factlist) returns errors and the facts each segment uses:
  - every fact has a source URL, a quote and the date it was read, and its value appears in its quote
  - every number in the narration, on-screen text and visual labels matches a fact (1 % tolerance) or a
    computed maths check (brain/facts.py). Small counts (0-10 with no unit) and numbers inside formulas
    (tex, expr, code) are not facts and are skipped
  - every fact of kind "name" that the script uses is spelled the same way as in the fact list
draft(script) lists every number the gate will ask about, as a fact list to fill in.
sources_md(...) writes sources.md for the description and the archive.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SKIP_KEYS = {"expr", "terms", "tex", "code", "x", "colors", "highlight", "notes", "panels", "type", "demo", "math",
             "sfx", "id", "kind", "cite", "min_s", "duration_s", "mode", "on_word"}
# Toolbox v2 3D beats (scene, assembly) carry layout numbers: positions, sizes, paths, camera shots and
# part moves. They are where things sit on screen, never facts. Timeline "at" (a year) stays a fact.
LAYOUT_TYPES = {"scene", "assembly"}
LAYOUT_KEYS = {"at", "size", "points", "from", "to", "start", "end", "depth", "style", "rotate", "turn", "box", "count", "scale",
               "shots", "moves"}
SMALL = 10
TOL = 0.01
_NUM = re.compile(r"(?<![\w.])[-−]?\d[\d.,   ]*\d(?!\w)|(?<![\w.])[-−]?\d(?![\w])")
_UNIT_AFTER = re.compile(r"^\s?(%|°|k?hz|khz|mhz|db|dbfs|lufs|ms|s\b|m/s|km|m\b|cm|mm|kg|g\b|bpm|bits?|kbps|mbps|"
                         r"samples|years?|años?|centuries|siglos?|x\b|×|\$|usd|eur|mxn)", re.I)


def parse_number(tok: str, lang: str = "en") -> float | None:
    """'1,000' -> 1000; '44.1' -> 44.1; Spanish '1.000' -> 1000 and '343,5' -> 343.5."""
    t = tok.replace(" ", "").replace(" ", "").replace(" ", "").replace("−", "-")
    if lang.startswith("es"):
        if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t) or re.fullmatch(r"-?\d+,\d+", t):
            t = t.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"-?\d{1,3}(,\d{3})+", t):           # English-style thousands in a Spanish script
            t = t.replace(",", "")
    else:
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t):
            t = t.replace(",", "")
        elif re.fullmatch(r"-?\d+,\d+", t):                    # decimal comma in an English script
            t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def numbers_in(text: str, lang: str = "en") -> list[dict]:
    out = []
    for m in _NUM.finditer(str(text)):
        tok = m.group(0).strip().rstrip(".,")
        v = parse_number(tok, lang)
        if v is None:
            continue
        after = str(text)[m.end():m.end() + 12]
        before = str(text)[max(0, m.start() - 1):m.start()]
        unit = bool(_UNIT_AFTER.match(after)) or before in "$€"
        out.append({"text": tok, "value": v, "has_unit": unit})
    return out


def is_fact_number(n: dict) -> bool:
    v = n["value"]
    if n["has_unit"]:
        return True
    return not (float(v).is_integer() and 0 <= v <= SMALL)


def _strings(obj, path="", skip=None):
    """Every string or number shown on screen, with where it is; formulas and code are skipped, and so are
    layout fields of the 3D beats (LAYOUT_KEYS) when the call starts at a visual."""
    if skip is None:
        skip = SKIP_KEYS | (LAYOUT_KEYS if isinstance(obj, dict) and obj.get("type") in LAYOUT_TYPES else set())
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            yield from _strings(v, f"{path}.{k}" if path else k, skip)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]", skip)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        yield path, str(obj), True
    elif isinstance(obj, str):
        yield path, obj, False


def mentions(script: dict, lang: str | None = None) -> list[dict]:
    """Every fact-like number in the script: segment, where (narration, on_screen, visual.<field>), the number."""
    lang = lang or script.get("language", "en")
    out = []
    for s in script.get("segments", []):
        sid = s.get("id")
        places = [("narration", s.get("narration", ""), False)]
        places += [(f"on_screen[{i}]", t, False) for i, t in enumerate(s.get("on_screen", []) or [])]
        places += [(f"visual.{p}", t, raw) for p, t, raw in _strings(s.get("visual") or {})]
        for where, text, raw in places:
            nums = [{"text": text, "value": float(text), "has_unit": True}] if raw else numbers_in(text, lang)
            for n in nums:
                if is_fact_number(n):
                    out.append({"segment": sid, "where": where, "text": n["text"], "value": n["value"],
                                "context": str(text)[:80]})
    return out


def _close(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= max(abs(b) * tol, 1e-9)


def _fact_values(f: dict) -> list[float]:
    vals = [f.get("value"), *(f.get("also") or [])]
    return [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]


def check_list(factlist: dict) -> list[str]:
    errs, seen = [], set()
    for i, f in enumerate(factlist.get("facts", [])):
        fid = f.get("id") or f"#{i + 1}"
        if fid in seen:
            errs.append(f"fact {fid}: id used twice")
        seen.add(fid)
        src = f.get("source") or {}
        url = src.get("url", "") if isinstance(src, dict) else ""
        if not str(url).startswith(("https://", "http://")):
            errs.append(f"fact {fid}: needs source.url (the page the quote comes from)")
        q = str(f.get("quote", "")).strip()
        if not q:
            errs.append(f"fact {fid}: needs a quote copied from the source")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(f.get("read_on", ""))):
            errs.append(f"fact {fid}: needs read_on as YYYY-MM-DD (the day the source was read)")
        kind = f.get("kind", "number")
        if kind not in ("number", "year", "name"):
            errs.append(f"fact {fid}: kind must be number, year or name")
        elif q and kind == "name":
            if str(f.get("value", "")).lower() not in q.lower():
                errs.append(f"fact {fid}: the name '{f.get('value')}' is not in its quote")
        elif q:
            vals = _fact_values(f)
            if not vals:
                errs.append(f"fact {fid}: needs a numeric value")
            else:
                inq = [n["value"] for lang in ("en", "es") for n in numbers_in(q, lang)]
                if not any(_close(v, x) for v in vals[:1] for x in inq) and not f.get("derived"):
                    errs.append(f"fact {fid}: the value {vals[0]:g} is not in its quote; quote the sentence that states "
                                f"it, or set \"derived\": \"how it was worked out from the quote\"")
    return errs


def check(script: dict, factlist: dict | None, math_facts: list[dict] | None = None,
          lang: str | None = None) -> tuple[list[str], dict]:
    """(errors, used) where used maps fact id -> segments that use it. No fact list: one error per number."""
    lang = lang or script.get("language", "en")
    fl = factlist or {"facts": []}
    errs = check_list(fl) if factlist else []
    computed = [float(x) for m in (math_facts or []) for x in (m.get("value"), m.get("computed"))
                if isinstance(x, (int, float)) and not isinstance(x, bool)]
    nums = [f for f in fl.get("facts", []) if f.get("kind", "number") in ("number", "year")]
    used: dict[str, list[str]] = {}
    missing = []
    for m in mentions(script, lang):
        hit = next((f for f in nums if any(_close(m["value"], v) for v in _fact_values(f))), None)
        if hit:
            used.setdefault(hit.get("id", "?"), [])
            if m["segment"] not in used[hit.get("id", "?")]:
                used[hit.get("id", "?")].append(m["segment"])
        elif any(_close(m["value"], c, 0.02) for c in computed):
            continue
        else:
            missing.append(m)
    for m in missing:
        errs.append(f"{m['segment']}: {m['text']} in {m['where']} (\"{m['context']}\") is not in the fact list; "
                    f"add a fact with its source and quote, or remove the number")
    all_text = " ".join([s.get("narration", "") + " " + " ".join(s.get("on_screen", []) or []) + " " +
                         " ".join(t for _, t, raw in _strings(s.get("visual") or {}) if not raw)
                         for s in script.get("segments", [])]).lower()
    for f in fl.get("facts", []):
        if f.get("kind") == "name":
            name = str(f.get("value", ""))
            if name and name.lower() in all_text:
                used.setdefault(f.get("id", "?"), [])
            for alt in f.get("wrong_spellings", []) or []:
                if str(alt).lower() in all_text:
                    errs.append(f"name '{alt}' should be spelled '{name}' (fact {f.get('id')})")
    if factlist is None and missing:
        errs.insert(0, "no factlist.json next to the script: every number below needs a source")
    return errs, used


def draft(script: dict, lang: str | None = None) -> dict:
    """A fact list to fill in: one entry per distinct number the gate will ask about."""
    seen, facts = {}, []
    for m in mentions(script, lang):
        key = round(m["value"], 6)
        if key in seen:
            if m["segment"] not in seen[key]["used_in"]:
                seen[key]["used_in"].append(m["segment"])
            continue
        f = {"id": f"f{len(facts) + 1:02d}", "claim": m["context"], "kind": "year" if
             (m["value"].is_integer() and 1000 <= m["value"] <= 2100 and not re.search(r"\d[.,]\d", m["text"])) else "number",
             "value": m["value"] if not m["value"].is_integer() else int(m["value"]), "unit": "",
             "source": {"title": "", "publisher": "", "url": ""}, "quote": "", "read_on": "",
             "used_in": [m["segment"]]}
        seen[key] = f
        facts.append(f)
    return {"facts": facts}


def sources_md(factlist: dict, used: dict, title: str = "") -> str:
    lines = [f"# Sources{(': ' + title) if title else ''}", ""]
    n = 0
    for f in factlist.get("facts", []):
        if f.get("id") not in used:
            continue
        n += 1
        s = f.get("source") or {}
        who = ", ".join(x for x in (s.get("publisher"), s.get("title")) if x)
        lines.append(f"{n}. {f.get('claim', '')} ({who}, read {f.get('read_on', '')}): {s.get('url', '')}")
        lines.append(f"   > {f.get('quote', '')}")
    if n == 0:
        lines.append("No sourced facts are used in this video.")
    return "\n".join(lines) + "\n"


def load(lesson_dir: Path) -> dict | None:
    f = Path(lesson_dir) / "factlist.json"
    return json.loads(f.read_text(encoding="utf-8-sig")) if f.exists() else None


def gate(lesson_dir: Path, lang: str) -> dict:
    """Run the gate for one lesson and language; writes sources.<lang>.md next to the script."""
    from . import facts as maths
    d = Path(lesson_dir)
    script = json.loads((d / f"script.{lang}.json").read_text(encoding="utf-8-sig"))
    fl = load(d)
    _, mf = maths.check(script)
    errs, used = check(script, fl, mf, lang)
    if fl:
        (d / f"sources.{lang}.md").write_text(sources_md(fl, used, script.get("title", "")), encoding="utf-8")
    return {"ok": not errs, "errors": errs, "used": used, "has_factlist": fl is not None}
