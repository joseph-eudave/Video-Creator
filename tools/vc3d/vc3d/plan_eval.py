"""Score explainer plans written for the briefs in evals/explainer_briefs.jsonl (pure Python).

A plan scores on: it passes the check (after the safe fixes), how many fixes and problems it
needed, truth warnings, and whether it did what the brief asked (the brief's "expect")."""
from __future__ import annotations


def expectations(plan: dict, expect: dict) -> dict[str, bool]:
    beats = plan.get("beats", [])
    shows = [b.get("show") for b in beats]
    sound_parts = {p for b in beats for p in (b.get("move") or {}).get("parts", [])
                   if (b.get("move") or {}).get("with") == "sound"}
    close_parts = {p for b in beats if b.get("show") == "close" for p in b.get("parts", [])}
    labels = {p for b in beats for p in (b.get("labels") or {})}
    out = {}
    if "shows_include" in expect:
        out["shows_include"] = all(s in shows for s in expect["shows_include"])
    if "sound_move_parts_any" in expect:
        out["sound_move_parts_any"] = bool(sound_parts & set(expect["sound_move_parts_any"]))
    if "close_parts_any" in expect:
        out["close_parts_any"] = bool(close_parts & set(expect["close_parts_any"]))
    if "labels_any" in expect:
        out["labels_any"] = bool(labels & set(expect["labels_any"]))
    for k in ("format", "sound"):
        if k in expect:
            out[k] = plan.get(k) == expect[k]
    return out


def score(check_result: dict, expect: dict, rounds: int) -> dict:
    exp = expectations(check_result["plan"] or {}, expect) if check_result.get("plan") else {}
    met = sum(exp.values())
    return {"passes_check": check_result["ok"], "rounds": rounds,
            "problems": len(check_result["problems"]), "auto_fixes": len(check_result["changes"]),
            "truth_warnings": len(check_result.get("warnings", [])),
            "brief_met": f"{met}/{len(exp)}", "brief_details": exp,
            "score": round((1.0 if check_result["ok"] else 0.0) * (0.5 + 0.5 * met / max(1, len(exp)))
                           - 0.1 * len(check_result.get("warnings", [])), 3)}
