"""Baseline v1 runner (evals/baseline-v1/run-plan.md). Not part of the pipeline; left uncommitted.

    python evals/baseline-v1/run.py write --model lmstudio [--brief ID]   # plan + write each brief, one model only
    python evals/baseline-v1/run.py write --model claude-cli
    python evals/baseline-v1/run.py score                                  # level 1 + 2 -> results/grid.csv
    python evals/baseline-v1/run.py judge                                  # level 3 (Claude, blind, both orders)
    python evals/baseline-v1/run.py summary                                # results/summary.md

"lmstudio" is LM Studio's server with the owner's Bionic model (brain.models.lmstudio in pipeline.local.json).
Topics go to topics/bl1-<model>-<brief> (so level 4 can `vc build` two of them); copies land in results/.
Both models get the same variation pick per brief (seeded by the brief id, history not touched).
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import random
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from brain import facts, llm, variation, writer  # noqa: E402
from core import config  # noqa: E402

RES = HERE / "results"
MODELS = ("lmstudio", "claude-cli")
PRESET = {"short": "short", "lesson": "micro"}
OFF_FIELD = re.compile(r"\b(music|musical|song|melod\w*|chord\w*|octave\w*|orchestra\w*|guitar\w*|piano\w*|drum\w*|"
                       r"rhythm\w*|tempo|symphon\w*|band|playlist|sound wave\w*|frequenc\w*|harmon\w*|"
                       r"música|musical|canción|melodía|acorde\w*|orquesta|guitarra|piano|tambor\w*|ritmo|"
                       r"sinfon\w*|banda|frecuencia\w*|armon\w*)\b", re.I)
MUSIC_CATS = {"music", "audio engineering"}


def briefs() -> list[dict]:
    """briefs.yaml is a plain list of flat mappings; read without PyYAML."""
    out, cur = [], None
    for line in (HERE / "briefs.yaml").read_text(encoding="utf-8").splitlines():
        s = line.split(" #")[0].rstrip() if not line.strip().startswith("hard_case") else line.rstrip()
        m = re.match(r"\s*-\s+id:\s*(.+)", s)
        if m:
            cur = {"id": m.group(1).strip()}
            out.append(cur)
            continue
        m = re.match(r"\s+(\w+):\s*(.+)", s)
        if cur is not None and m:
            k, v = m.group(1), m.group(2).strip()
            cur[k] = [x.strip() for x in v.strip("[]").split(",")] if v.startswith("[") else v
    return out


def cfg_for(model: str, lm_model: str | None = None) -> dict:
    cfg = copy.deepcopy(config.load())
    b = cfg.setdefault("brain", {})
    b["chain"] = [model]
    if lm_model:                                   # another LM Studio model than the one in pipeline.local.json
        b.setdefault("models", {})["lmstudio"] = lm_model
    for r in b.setdefault("roles", {}).values():
        if isinstance(r, dict):
            r["chain"] = [model]
    return cfg


STATS = {"calls": 0, "chars_in": 0, "chars_out": 0}
_orig_ask = llm.Brain.ask_json


def _counted(self, prompt, system, schema=None):
    STATS["calls"] += 1
    STATS["chars_in"] += len(prompt) + len(system or "")
    out = _orig_ask(self, prompt, system, schema)
    STATS["chars_out"] += len(json.dumps(out, ensure_ascii=False))
    return out


llm.Brain.ask_json = _counted


def same_variation(brief_id: str):
    def pick(cfg, history_path, n, seed=None, save=True):
        s = int(hashlib.sha1(brief_id.encode()).hexdigest()[:8], 16)
        return variation.__dict__["_pick"](cfg, history_path, n, seed=s, save=False)
    return pick


variation._pick = variation.pick


def label(model: str, lm_model: str | None = None) -> str:
    """Results folder name: "lmstudio" for the configured model, "lmstudio@<model>" for another one."""
    return f"{model}@{lm_model}" if lm_model else model


def write(model: str, only: str | None, lm_model: str | None = None, langs_only: list[str] | None = None) -> None:
    cfg = cfg_for(model, lm_model)
    name = label(model, lm_model)
    for br in briefs():
        if only and br["id"] != only:
            continue
        slug = f"bl1-{re.sub(r'[^a-z0-9]+', '-', name.replace('-cli', '').lower()).strip('-')}-{br['id']}"
        tdir = ROOT / "topics" / slug
        dst = RES / name / br["id"]
        if (dst / "run.json").exists():
            print(f"{slug}: done already")
            continue
        if tdir.exists():
            shutil.rmtree(tdir)                    # a half run from before (only bl1- topics this runner made)
        dst.mkdir(parents=True, exist_ok=True)
        langs = br["langs"] if isinstance(br["langs"], list) else [br["langs"]]
        if langs_only:
            langs = [x for x in langs if x in langs_only] or langs_only
        STATS.update(calls=0, chars_in=0, chars_out=0, plan_lessons=0)
        writer.variation.pick = same_variation(br["id"])
        lines = []

        def log(m, _lines=lines):
            _lines.append(str(m))
            print(f"  [{slug}] {m}", flush=True)
        t0, err, quota = time.time(), None, False
        try:
            writer.plan_topic(cfg, br["topic"], slug=slug, lessons=1, audience=br.get("audience"),
                              languages=langs, preset=PRESET[br["format"]], log=log)
            planned = json.loads((tdir / "plan.json").read_text(encoding="utf-8"))["lessons"]
            STATS["plan_lessons"] = len(planned)          # asked for exactly 1; more is a planner miss
            rep = writer.write_topic(cfg, tdir, lessons=[planned[0]["id"]], langs=langs, log=log)
            quota = bool(rep.get("stopped_on_quota"))
            errs = [x.get("error") for x in rep.get("lessons", []) if x.get("error")]
            err = errs[0] if errs else None
        except llm.QuotaError as e:
            err, quota = str(e), True
        except Exception as e:                     # noqa: BLE001 - one failed attempt is recorded, not retried
            err = f"{type(e).__name__}: {e}"
        run = {"model": name, "langs": langs, "brief": br["id"], "seconds": round(time.time() - t0, 1), "error": err,
               "quota": quota, **STATS}
        for f in ("topic.json", "plan.json"):
            if (tdir / f).exists():
                shutil.copy2(tdir / f, dst / f)
        for ld in (tdir / "lessons").glob("*") if (tdir / "lessons").exists() else []:
            for f in ld.glob("*.json"):
                lang = f.stem.split(".")[-1]
                if f.stem.startswith(("script.", "review.")):
                    (dst / lang).mkdir(exist_ok=True)
                    shutil.copy2(f, dst / lang / f"{f.stem.split('.')[0]}.json")
        (dst / "log.txt").write_text("\n".join(lines), encoding="utf-8")
        (dst / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
        print(f"{slug}: {'FAILED ' + err if err else 'ok'} in {run['seconds']} s, {STATS['calls']} calls", flush=True)
        if quota:
            print("Claude usage limit reached: stopping (run the same command again after the reset)")
            return


# ----------------------------------------------------------------------------- level 1 + 2
def _syll(w: str, es: bool) -> int:
    w = w.lower()
    groups = re.findall(r"[aeiouyáéíóúü]+" if es else r"[aeiouy]+", w)
    n = len(groups)
    if not es and w.endswith("e") and n > 1:
        n -= 1
    return max(1, n)


def readability(text: str, lang: str) -> float:
    sents = [s for s in re.split(r"[.!?¿¡]+", text) if s.strip()]
    words = re.findall(r"[\wáéíóúñü']+", text)
    if not sents or not words:
        return 0.0
    syl = sum(_syll(w, lang == "es") for w in words)
    if lang == "es":                               # Fernández-Huerta
        return round(206.84 - 60 * syl / len(words) - 1.02 * len(words) / len(sents), 1)
    return round(206.835 - 1.015 * len(words) / len(sents) - 84.6 * syl / len(words), 1)


def metrics(br: dict, model: str, lang: str) -> dict:
    d = RES / model / br["id"]
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    row = {"brief": br["id"], "category": br["category"], "format": br["format"], "lang": lang, "model": model,
           "error": run["error"] or "", "seconds": run["seconds"], "calls": run["calls"],
           "plan_lessons": run.get("plan_lessons", ""),
           "chars_in": run["chars_in"], "chars_out": run["chars_out"]}
    sf = d / lang / "script.json"
    if not sf.exists():
        return {**row, "gate_all": False}
    sc = json.loads(sf.read_text(encoding="utf-8"))
    log = (d / "log.txt").read_text(encoding="utf-8")
    cfg = config.load()
    rules = writer._rules()[0]
    wps = float(rules.get("narration_rate_wps", {}).get(lang, 2.5))
    segs = sc.get("segments", [])
    narr = " ".join(s.get("narration", "") for s in segs)
    words = re.findall(r"[\wáéíóúñü'-]+", narr)
    sents = [s for s in re.split(r"(?<=[.!?])\s+", narr) if s.strip()]
    sw = [len(re.findall(r"[\wáéíóúñü'-]+", s)) for s in sents] or [0]
    est = round(len(words) / wps + 2.5, 1)
    topic = json.loads((d / "topic.json").read_text(encoding="utf-8"))
    lo, target, hi = writer.length_window(cfg, topic.get("profiles"))
    if br["format"] == "lesson":
        lo, target, hi = 180, 240, 360
    elif br["format"] == "short":
        lo, target, hi = 40, 60, 90
    types = [(s.get("visual") or {}).get("type") for s in segs]
    tri = re.findall(r"[\wáéíóúñü']+", narr.lower())
    grams = [" ".join(tri[i:i + 3]) for i in range(len(tri) - 2)]
    rep = sum(c - 1 for c in {g: grams.count(g) for g in set(grams)}.values() if c > 1)
    math_err = facts.check(sc)[0]
    ch = sc.get("checks", {})
    off = [] if br["category"] in MUSIC_CATS else sorted(set(m.lower() for m in OFF_FIELD.findall(narr)))
    hook = segs[0].get("narration", "") if segs else ""
    row.update({
        "json_first_try": "retry" not in log.lower() and "did not fit" not in log.lower(),
        "gate_validator": bool(ch.get("ok")), "validator_errors": len(ch.get("errors", [])),
        "gate_factcheck": ch.get("review_flags", 99) == 0, "flags_first": ch.get("review_flags_first", ""),
        "flags_left": ch.get("review_flags", ""),
        "gate_duration": lo <= est <= hi, "est_s": est, "target_s": target,
        "gate_math": not math_err, "gate_analogy": not off, "off_field_words": " ".join(off),
        "revisions": len(re.findall(r"revision \d", log)) + log.count("reviewer flagged"),
        "sent_words_mean": round(sum(sw) / len(sw), 1), "sent_words_max": max(sw), "hook_words": len(hook.split()),
        "beat_types": len(set(t for t in types if t)), "statement_share": round(types.count("statement") / max(1, len(types)), 2),
        "repeated_3grams": rep, "readability": readability(narr, lang), "warnings": len(ch.get("warnings", [])),
        "written_by": sc.get("written_by", ""),
    })
    row["gate_all"] = all(row[k] for k in ("gate_validator", "gate_factcheck", "gate_duration", "gate_math",
                                           "gate_analogy")) and not row["error"]
    return row


def score() -> list[dict]:
    rows = []
    for br in briefs():
        for md in sorted(d for d in RES.iterdir() if d.is_dir()):   # lmstudio, claude-cli, lmstudio@<model>
            model = md.name
            run_f = md / br["id"] / "run.json"
            if not run_f.exists():
                continue
            langs = json.loads(run_f.read_text(encoding="utf-8")).get("langs") or br["langs"]
            for lang in (langs if isinstance(langs, list) else [langs]):
                rows.append(metrics(br, model, lang))
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(RES / "grid.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {RES / 'grid.csv'}")
    return rows


# ----------------------------------------------------------------------------- level 3
QUESTIONS = [
    "Which would a first-time viewer understand more easily?",
    "Which hook makes a viewer keep watching?",
    "Which keeps to exactly one idea and ends on a takeaway?",
    "Which uses analogies and visuals that fit this topic (none from unrelated fields)?",
    "Which visual beats match what the narration says at that moment?",
]
JUDGE_SCHEMA = {"type": "object", "required": ["answers"], "properties": {"answers": {
    "type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "object", "required": ["pick", "reason"],
                                                              "properties": {"pick": {"enum": ["A", "B", "tie"]},
                                                                             "reason": {"type": "string"}}}}}}


def _view(sc: dict) -> str:
    return "\n".join(f"[{s.get('id')}] visual={json.dumps(s.get('visual'), ensure_ascii=False)[:300]}\n"
                     f"  narration: {s.get('narration', '')}" for s in sc.get("segments", []))


def judge(local: str = "lmstudio") -> None:
    models = (local, "claude-cli")
    cfg = cfg_for("claude-cli")
    brain = llm.Brain(cfg, "reviewer")
    out = RES / ("pairs.csv" if local == "lmstudio" else f"pairs-{local.replace('@', '-')}.csv")
    done = set()
    rows = []
    if out.exists():
        rows = list(csv.DictReader(open(out, encoding="utf-8")))
        done = {(r["brief"], r["lang"]) for r in rows}
    for br in briefs():
        for lang in (br["langs"] if isinstance(br["langs"], list) else [br["langs"]]):
            if (br["id"], lang) in done:
                continue
            f = {m: RES / m / br["id"] / lang / "script.json" for m in models}
            if not all(p.exists() for p in f.values()):
                continue
            sc = {m: json.loads(p.read_text(encoding="utf-8")) for m, p in f.items()}
            rnd = random.Random(br["id"] + lang)
            first = rnd.choice([list(models), list(models)[::-1]])
            verdicts = []
            for order in (first, first[::-1]):
                prompt = (f"Two scripts for a short narrated, animated video. Topic: {br['topic']}. Audience: "
                          f"{br['audience']}. Category: {br['category']}.\n"
                          + (f"Judge note: {br['hard_case']}\n" if br.get("hard_case") else "")
                          + f"\n=== Script A ===\n{_view(sc[order[0]])}\n\n=== Script B ===\n{_view(sc[order[1]])}\n\n"
                          "Answer each question with A, B or tie and one sentence of reason, in this order:\n"
                          + "\n".join(f"{i + 1}. {q}" for i, q in enumerate(QUESTIONS)))
                try:
                    ans = brain.ask_json(prompt, "You are a strict, fair judge of educational video scripts. "
                                                 "Judge only what is written. Reply in JSON.", JUDGE_SCHEMA)["answers"]
                except llm.QuotaError as e:
                    print(f"stopped: {e}")
                    return _write_pairs(out, rows)
                verdicts.append([(order[0] if a["pick"] == "A" else order[1] if a["pick"] == "B" else "tie",
                                  a["reason"]) for a in ans])
            for i, q in enumerate(QUESTIONS):
                a, b = verdicts[0][i][0], verdicts[1][i][0]
                res = a if a == b else "tie"
                rows.append({"brief": br["id"], "lang": lang, "question": i + 1, "order1": a, "order2": b,
                             "result": res, "reason1": verdicts[0][i][1], "reason2": verdicts[1][i][1]})
            print(f"judged {br['id']} {lang}")
            _write_pairs(out, rows)
    _write_pairs(out, rows)


def _write_pairs(out, rows):
    if rows:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["write", "score", "judge"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--brief")
    ap.add_argument("--lm-model", help="LM Studio model key for --model lmstudio (results go to lmstudio@<key>)")
    ap.add_argument("--langs", help="comma list, e.g. es: only these languages of the brief")
    a = ap.parse_args()
    RES.mkdir(exist_ok=True)
    if a.cmd == "write":
        write(a.model, a.brief, a.lm_model, a.langs.split(",") if a.langs else None)
    elif a.cmd == "score":
        score()
    else:
        judge(label("lmstudio", a.lm_model))


if __name__ == "__main__":
    main()
