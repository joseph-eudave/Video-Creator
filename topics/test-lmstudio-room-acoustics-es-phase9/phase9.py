"""Phase 9 (plan/roadmap-v3.md) applied by hand to one lesson: shot-plan gate and targeted revision.

  tools\\.venv\\Scripts\\python.exe phase9.py check  <lesson dir> --lang es        # 9.1 checks, writes shotcheck.<lang>.json
  tools\\.venv\\Scripts\\python.exe phase9.py revise <lesson dir> --lang es        # brain revises until the plan's checks pass
  vc --local ... style: set VC_LOCAL_ONLY=1 to run the revision on LM Studio instead of Claude.

Checks (deterministic, no model): the script has the plan's segments in order; each segment is within its
max_words and the whole within max_words_total; on_screen has exactly the plan's label count per segment, each
label at most continuity.labels.max_chars characters; after the timing stage, the voiced total is within
max_total_s. The revision sends the failed checks to the pipeline's writer (brain/writer.py helpers), runs the
pipeline's rule checks and then the same fact-check as `vc write`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def problems(ldir: Path, lang: str) -> tuple[list[str], dict]:
    plan = load(ldir / "shotplan.json")
    cont = load(ldir.parents[1] / "continuity.json")
    script = load(ldir / f"script.{lang}.json")
    segs = script.get("segments", [])
    max_chars = int(cont["labels"]["max_chars"])
    out, stats = [], {"words": {}, "labels": {}}
    want = [g["id"] for g in plan["segments"]]
    got = [s.get("id") for s in segs]
    if got != want:
        out.append(f"the script must have exactly the segments {want} in this order (it has {got}); merge or drop the others")
    total = 0
    video_lang = lang == plan.get("language")   # caps and labels are the video's; other languages are reference
    for g in plan["segments"] if video_lang else []:
        s = next((x for x in segs if x.get("id") == g["id"]), None)
        if not s:
            continue
        n = len(str(s.get("narration", "")).split())
        total += n
        stats["words"][g["id"]] = n
        if n > g["max_words"]:
            out.append(f"{g['id']}: narration has {n} words, the shot plan allows at most {g['max_words']}: "
                       f"shorten it to {g['max_words']} words or fewer and keep only its claims")
        labs = [str(x) for x in (s.get("on_screen") or [])]
        stats["labels"][g["id"]] = labs
        if len(labs) != len(g["labels"]):
            out.append(f"{g['id']}: on_screen must be exactly {len(g['labels'])} short labels ({g['label_rules']}); it has {len(labs)}")
        if lang == plan.get("language") and [x.strip().lower() for x in labs] != [x.lower() for x in g["labels"]]:
            out.append(f"{g['id']}: on_screen must be exactly the shot plan's labels {g['labels']} (it has {labs})")
        for x in labs:
            if len(x) > max_chars:
                out.append(f"{g['id']}: on-screen label '{x}' has {len(x)} characters, at most {max_chars}: use a shorter noun")
    stats["words_total"] = total
    try:                                       # the pipeline's own rule checks (hook length and the rest)
        from brain import writer as W
        from core import config
        rules, _ = W._rules()
        topic = load(ldir.parents[1] / "topic.json")
        r = W._checked(script, lang, rules, config.profiles(config.load(), topic.get("profiles")))
        out += [f"pipeline rule: {e}" for e in r["errors"]]
    except Exception as e:                     # noqa: BLE001 - the plan checks still run without the pipeline
        out.append(f"pipeline rule check could not run: {e}")
    if video_lang and total > plan["max_words_total"]:
        out.append(f"the narration has {total} words in all, the shot plan allows at most {plan['max_words_total']} "
                   f"(the video must stay under {plan['target_s']} seconds)")
    t = ldir / "build" / lang / "timing.json"
    if t.exists():
        tt = load(t)
        total_s = tt.get("total_s") or sum(x["fit_s"] for x in tt["segments"])
        stats["voiced_s"] = round(total_s, 2)
        if total_s > plan["max_total_s"]:
            out.append(f"voiced length is {total_s:.1f} s, the plan allows {plan['max_total_s']} s: cut words")
    return out, stats


def cmd_check(ldir: Path, lang: str) -> int:
    p, stats = problems(ldir, lang)
    (ldir / f"shotcheck.{lang}.json").write_text(json.dumps({"ok": not p, "problems": p, **stats}, indent=2,
                                                            ensure_ascii=False), encoding="utf-8")
    for x in p:
        print("problem:", x)
    print(json.dumps(stats, ensure_ascii=False))
    print("OK" if not p else f"{len(p)} problem(s)")
    return 0 if not p else 1


def cmd_revise(ldir: Path, lang: str, rounds: int) -> int:
    from brain import prompts, writer as W
    from brain.llm import Brain
    from core import config
    cfg = config.load()
    tdir = ldir.parents[1]
    topic = load(tdir / "topic.json")
    lesson = next(x for x in load(tdir / "plan.json")["lessons"] if x["id"] == ldir.name)
    rules, md = W._rules()
    md = W.with_guide(md, topic)
    profs = config.profiles(cfg, topic.get("profiles"))
    wr, rv_brain = Brain(cfg, "writer", print), Brain(cfg, "reviewer", print)
    f = ldir / f"script.{lang}.json"
    script = load(f)
    meta = {k: script.get(k) for k in ("written_by", "reviewed_by")}
    en = load(ldir / "script.en.json")
    plan = load(ldir / "shotplan.json")
    caps = ("HARD LIMITS FROM THE SHOT PLAN (they win over any other note): " +
            "; ".join(f"{g['id']} at most {g['max_words']} words and it must say: {g['must_say']}" for g in plan["segments"]) +
            f"; {plan['max_words_total']} words in all. Fix a note by rewording, never by adding words. Keep the sentences natural for a native speaker.")
    ask = (lambda sc: prompts.review(sc, lesson)) if lang == "en" else \
          (lambda sc: prompts.review_native(sc, en, lang, lesson))
    log, rv, result = [], {}, {"ok": True, "errors": [], "warnings": []}
    if lang == plan.get("language"):            # 9.1 exact overlays: the labels come from the shot plan, not the brain
        for g in plan["segments"]:
            for x in script.get("segments", []):
                if x.get("id") == g["id"] and x.get("on_screen") != g["labels"]:
                    x["on_screen"] = list(g["labels"])
                    log.append({"labels_from_plan": g["id"]})
        f.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in range(rounds):
        # 1. the shot plan's gate first; 2. the fact-check reads the script that fits; 3. its real findings
        #    (facts, tone) go back with the plan's limits attached, so a fix can't grow the script again
        p = [x for x in problems(ldir, lang)[0] if not x.startswith("voiced length")]
        if p:
            print(f"phase9 round {r + 1}: {len(p)} plan problem(s)")
            script = W._revise(wr, script, p + [caps], md, print)
            script, result = W._fix_loop(wr, script, lang, rules, md, profs, print)
        rv = rv_brain.ask_json(ask(script), prompts.SYSTEM, W.schemas.REVIEW)
        fixes = [x for x in W.review_fixes(rv) if "duration_s" not in x and "packaging" not in x[:12]]
        log.append({"round": r + 1, "plan_problems": p, "review_fixes": fixes})
        f.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if not fixes and not [x for x in problems(ldir, lang)[0] if not x.startswith("voiced length")]:
            break
        if fixes:
            print(f"phase9 round {r + 1}: reviewer: {len(fixes)} fix(es)")
            script = W._revise(wr, script, fixes + [caps], md, print)
            script, result = W._fix_loop(wr, script, lang, rules, md, profs, print)
            f.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rv = rv_brain.ask_json(ask(script), prompts.SYSTEM, W.schemas.REVIEW)   # the final, saved review
    result = W._checked(script, lang, rules, profs)                         # never save an older result
    script.update(language=lang, written_by=meta["written_by"] or wr.used, reviewed_by=rv_brain.used,
                  checks={"ok": result["ok"], "errors": result["errors"], "warnings": result["warnings"],
                          "review_flags": len([c for c in W.flagged(rv) if "duration_s" not in str(c.get("claim"))]),
                          "review_flags_first": script.get("checks", {}).get("review_flags_first", 0)})
    script.setdefault("phase9", {})["revisions"] = log
    f.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ldir / f"review.{lang}.json").write_text(json.dumps(rv, indent=2, ensure_ascii=False), encoding="utf-8")
    return cmd_check(ldir, lang)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "revise"])
    ap.add_argument("lesson")
    ap.add_argument("--lang", default="es")
    ap.add_argument("--rounds", type=int, default=2)
    a = ap.parse_args()
    ldir = Path(a.lesson).resolve()
    return cmd_check(ldir, a.lang) if a.cmd == "check" else cmd_revise(ldir, a.lang, a.rounds)


if __name__ == "__main__":
    sys.exit(main())
