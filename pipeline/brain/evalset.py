"""Golden-set eval: write the fixed lessons in evals/golden.json and score the scripts, so a change to a prompt,
model or rule can be compared with the run before it. Uses Claude like a normal topic (about four calls per lesson
and language), so it runs only when asked: `vc eval`.

Scores come from the pipeline's own checks (rules, beats, maths, glossary), the fact-checker's flags, and the
golden file's must_mention / must_not lists. Runs are kept in .zwork/evals/<time>/ (not in git).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from core import config

GOLDEN = config.ROOT / "evals" / "golden.json"
RUNS = config.ROOT / ".zwork" / "evals"
VARIATION = {"hook_style": "question", "pacing": "brisk"}


def _text(script: dict) -> str:
    return " ".join(str(s.get("narration", "")) for s in script.get("segments", [])).lower()


def score(script: dict, lang: str, gold: dict) -> dict:
    """One script against its golden entry. Pure: reads only the script and the entry."""
    text = _text(script)
    checks = script.get("checks", {})
    missing = [g for g in gold.get("must_mention", {}).get(lang, []) if not any(w.lower() in text for w in g)]
    wrong = [w for w in gold.get("must_not", {}).get(lang, []) if w.lower() in text]
    words = len(re.findall(r"\w+", text))
    s = {"rules_ok": bool(checks.get("ok")), "errors": len(checks.get("errors", [])),
         "warnings": len(checks.get("warnings", [])), "flags_first": checks.get("review_flags_first", 0),
         "flags_open": checks.get("review_flags", 0), "missing": [" / ".join(g) for g in missing],
         "wrong": wrong, "words": words, "segments": len(script.get("segments", []))}
    s["pass"] = s["rules_ok"] and not s["flags_open"] and not missing and not wrong
    return s


def summary(rows: list[dict]) -> dict:
    n = len(rows) or 1
    return {"scripts": len(rows), "passed": sum(r.get("pass", False) for r in rows),
            "pass_rate": round(sum(r.get("pass", False) for r in rows) / n, 2),
            "flags_first": sum(r.get("flags_first", 0) for r in rows), "flags_open": sum(r.get("flags_open", 0) for r in rows),
            "errors": sum(r.get("errors", 0) for r in rows), "failed_to_write": sum("error" in r for r in rows)}


def compare(now: dict, before: dict | None) -> list[str]:
    if not before:
        return []
    out = []
    for k in ("pass_rate", "flags_first", "flags_open", "errors", "failed_to_write"):
        a, b = before.get(k), now.get(k)
        if a != b:
            better = (b > a) if k == "pass_rate" else (b < a)
            out.append(f"{k}: {a} -> {b} ({'better' if better else 'worse'})")
    return out


def run(cfg: dict, langs: list[str] | None = None, only: list[str] | None = None, log=print) -> dict:
    from brain import writer
    gold = json.loads(GOLDEN.read_text(encoding="utf-8"))
    langs = langs or cfg.get("languages") or ["en"]
    lessons = [g for g in gold["lessons"] if not only or g["id"] in only]
    prev = sorted(RUNS.glob("*/summary.json"))
    before = json.loads(prev[-1].read_text(encoding="utf-8")) if prev else None
    tdir = RUNS / time.strftime("%Y%m%d-%H%M%S")
    _, target, _ = writer.length_window(cfg, gold["topic"]["profiles"])
    plan = [{k: v for k, v in g.items() if k not in ("must_mention", "must_not")}
            | {"target_s": target, "variation": VARIATION, "visuals": {"engine": "manim-beats", "orientation": "vertical"}}
            for g in lessons]
    tdir.mkdir(parents=True)
    (tdir / "topic.json").write_text(json.dumps({**gold["topic"], "languages": langs}, indent=2), encoding="utf-8")
    (tdir / "plan.json").write_text(json.dumps({"lessons": plan}, indent=2), encoding="utf-8")
    log(f"eval: {len(plan)} lessons x {langs} -> {tdir}")
    rep = writer.write_topic(cfg, tdir, langs=langs, force=True, log=log)
    rows = []
    for g in lessons:
        for lang in langs:
            f = tdir / "lessons" / g["id"] / f"script.{lang}.json"
            if not f.exists():
                err = next((x.get("error") for x in rep["lessons"] if x.get("lesson") == g["id"]), "not written")
                rows.append({"lesson": g["id"], "lang": lang, "pass": False, "error": err})
                continue
            rows.append({"lesson": g["id"], "lang": lang, **score(json.loads(f.read_text(encoding="utf-8")), lang, g)})
    summ = summary(rows) | {"models": cfg.get("brain", {}).get("models", {}), "when": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (tdir / "rows.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (tdir / "summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    return {"dir": str(tdir), "rows": rows, "summary": summ, "changes": compare(summ, before)}
