"""The scoring rubric and the review record (review.json).

A round = sheets + automatic checks + a score from 1 to 10 on each criterion, with a short reason that names
the tile or second it is about. The three lowest scores become the fix list. The video passes when every
score is at least `pass_score` (8) and the automatic checks have no errors. After `max_rounds` (3) without
a pass, stop and ask the owner instead of looping.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

PASS_SCORE = 8
MAX_ROUNDS = 3

CRITERIA = [
    {"id": "hook", "question": "Do the first 3 seconds show the key idea, already moving, so a viewer stays?",
     "look_at": "contact sheet tiles 1-2, action strip near 0 s",
     "eight": "the first tile already shows the subject and something is changing; no title card, no empty screen"},
    {"id": "first_frame", "question": "With the sound off, does frame 0 alone show what is happening and why it is "
                                      "interesting, before a word is said?",
     "look_at": "frame0.png (the very first frame), contact sheet tile 1",
     "eight": "frame 0 shows the lesson's most striking picture, not a title, an empty stage or a caption alone; "
              "a stranger could say what the video is about from it"},
    {"id": "readability", "question": "Can every word on screen be read at phone size, inside the frame?",
     "look_at": "phone sheet",
     "eight": "every label readable on the phone sheet; nothing touches an edge or hides under captions"},
    {"id": "motion", "question": "Is the motion smooth and purposeful, with no jumps, flicker or stray frames?",
     "look_at": "action strips, automatic checks",
     "eight": "each move eases in and out and means something; no flicker; nothing pops in for no reason"},
    {"id": "variety", "question": "Does something new appear every 2-4 seconds, without repeating the same picture?",
     "look_at": "contact sheet as a whole",
     "eight": "neighbouring tiles differ; no two stretches of the video look the same; no still stretch over 6 s"},
    {"id": "sound_sync", "question": "Do sound effects and visual changes land on the spoken word or the music beat?",
     "look_at": "words.json, sfx.json, the video at the cue times",
     "eight": "every cue is within 0.1 s of its word or beat; no effect under speech that hides a word"},
    {"id": "accuracy", "question": "Is every name, date and number on screen in the fact list, with its source?",
     "look_at": "facts check (sources.md), contact sheet",
     "eight": "the fact check passes and every on-screen number matches the narration"},
    {"id": "house_style", "question": "Does it follow the house rules (no banned looks, one font, one accent colour)?",
     "look_at": "contact sheet, house rules check",
     "eight": "no banned look; one display font, one accent colour, calm background"},
]
IDS = [c["id"] for c in CRITERIA]


def validate(scores: dict) -> list[str]:
    """Problems with a score card: {"hook": {"score": 7, "why": "tile 1 is a title card"}, ...}."""
    errs = []
    for cid in IDS:
        v = scores.get(cid)
        if v is None:
            errs.append(f"{cid}: missing")
            continue
        s = v.get("score") if isinstance(v, dict) else v
        if not isinstance(s, int) or isinstance(s, bool) or not 1 <= s <= 10:
            errs.append(f"{cid}: score must be a whole number from 1 to 10, got {s!r}")
        if isinstance(v, dict) and s is not None and isinstance(s, int) and s < PASS_SCORE and not str(v.get("why", "")).strip():
            errs.append(f"{cid}: a score under {PASS_SCORE} needs a reason (which tile or second, what is wrong)")
    for k in scores:
        if k not in IDS:
            errs.append(f"{k}: not a criterion (use {', '.join(IDS)})")
    return errs


def _score(v) -> int:
    return v["score"] if isinstance(v, dict) else v


def fix_list(scores: dict, n: int = 3) -> list[dict]:
    """The n lowest scores under the pass mark, lowest first (ties in rubric order)."""
    low = [(_score(scores[c]), i, c) for i, c in enumerate(IDS) if _score(scores[c]) < PASS_SCORE]
    out = []
    for s, _, c in sorted(low)[:n]:
        crit = CRITERIA[IDS.index(c)]
        why = scores[c].get("why", "") if isinstance(scores[c], dict) else ""
        out.append({"criterion": c, "score": s, "why": why, "an_eight_looks_like": crit["eight"]})
    return out


def load(record: Path) -> dict:
    return json.loads(Path(record).read_text(encoding="utf-8")) if Path(record).exists() else {"rounds": []}


def record_round(record: Path, scores: dict, auto: dict | None = None, reviewer: str = "",
                 max_rounds: int = MAX_ROUNDS) -> dict:
    """Add a scored round to review.json and say what happens next: done, fix these, or ask the owner."""
    errs = validate(scores)
    if errs:
        raise ValueError("score card: " + "; ".join(errs))
    rec = load(record)
    auto_errors = [i for i in (auto or {}).get("issues", []) if i.get("severity") == "error"]
    fixes = fix_list(scores)
    passed = not fixes and not auto_errors
    n = len(rec["rounds"]) + 1
    if passed:
        nxt = "done: the video passes the review"
    elif n >= max_rounds:
        nxt = f"stop: {n} rounds without a pass; ask the owner which problems matter before another round"
    else:
        nxt = "fix the items in fix_list and auto_errors, rebuild only the stages they touch, then review again"
    rec["rounds"].append({"round": n, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "reviewer": reviewer,
                          "scores": scores, "auto_errors": auto_errors, "fix_list": fixes,
                          "passed": passed, "next": nxt})
    rec["passed"] = passed
    rec["next"] = nxt
    Path(record).parent.mkdir(parents=True, exist_ok=True)
    Path(record).write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    return rec["rounds"][-1]


def task_text(sheet_files: list[str], auto: dict) -> str:
    """The instructions a reviewer model gets with the pictures (written to TASK.md in the round folder)."""
    lines = ["# Review this video", "",
             "Look at the pictures listed below, then score each criterion from 1 to 10.",
             f"Anything under {PASS_SCORE} needs a reason that names the tile or the second. Be strict: an 8 means",
             "a viewer would not notice a problem. Do not score what you cannot see; say so in the reason.", "",
             "## Pictures", *[f"- {f}" for f in sheet_files], "",
             "## Automatic checks (already measured; do not argue with them)"]
    iss = auto.get("issues", [])
    lines += [f"- {i['severity']}: {i['check']} at {i['at_s']} s: {i['what']}" if i.get("at_s") is not None
              else f"- {i['severity']}: {i['check']}: {i['what']}" for i in iss] or ["- none"]
    lines += ["", "## Criteria"]
    for c in CRITERIA:
        lines.append(f"- **{c['id']}**: {c['question']} Look at: {c['look_at']}. An 8 looks like: {c['eight']}.")
    lines += ["", "## Answer with JSON only", "",
              "```json", json.dumps({c: {"score": 0, "why": ""} for c in IDS}, indent=1), "```"]
    return "\n".join(lines) + "\n"
