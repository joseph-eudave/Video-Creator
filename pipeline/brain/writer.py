"""Topic -> plan.json (lessons) -> script.<lang>.json, each script validated, fact-checked and revised."""

from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path

from core import config
from . import facts, glossary, guidelines, prompts, schemas, validate, variation
from visuals import beats, preflight
from .llm import Brain
from . import llm as brain_llm

MAX_REVISIONS = 3


def slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:48] or "topic"


def length_window(cfg: dict, names: list[str] | None) -> tuple[int, int, int]:
    """The length every selected platform accepts: (min, target, max) seconds."""
    profs = config.profiles(cfg, names)
    if not profs:
        return 40, 60, 90
    lo = max(p.get("min_s", 0) for p in profs.values())
    hi = min(p.get("max_s", 10 ** 6) for p in profs.values())
    if lo > hi:                                  # incompatible selection: honour the first profile
        p = next(iter(profs.values()))
        lo, hi = p.get("min_s", 0), p.get("max_s", 180)
    target = min(max(int(sum(p.get("target_s", 60) for p in profs.values()) / len(profs)), lo), hi)
    return lo, target, hi


def _rules():
    path = config.ROOT / "config" / "scripting-guidelines.md"
    return guidelines.load(path), path.read_text(encoding="utf-8-sig")


def plan_topic(cfg: dict, text: str, slug: str | None = None, lessons: int | None = None,
               audience: str | None = None, profiles: list[str] | None = None, note: str | None = None,
               languages: list[str] | None = None, target_s: int | None = None, series: str | None = None,
               search_question: str | None = None, log=print) -> Path:
    slug = slug or slugify(text)
    tdir = config.ROOT / "topics" / slug
    if (tdir / "plan.json").exists():
        raise FileExistsError(f"{tdir} already has a plan; delete plan.json to re-plan")
    from . import backlog, research
    ser = backlog.load_series()
    pil = next((p for p in ser.get("pillars", []) if p["id"] == series), None)
    topic = {"topic": text, "audience": audience or ser.get("audience") or "curious adults and teens, no prior knowledge",
             "series": series, "series_name": pil and pil["name"], "series_angle": pil and pil.get("angle"),
             "search_question": search_question, "channel": ser.get("channel"),
             "languages": languages or ser.get("languages") or cfg.get("languages", ["en"]),
             "profiles": profiles or cfg["formats"]["platform_profiles"].get("selected", []),
             "creator_note": note, "glossary": {}}
    log = file_log(tdir / "logs" / "write.log", log)
    lo, target, hi = length_window(cfg, topic["profiles"])
    if target_s:                                   # GUI length preset, kept inside the platform window
        target = min(max(int(target_s), lo), hi) if lo <= hi else int(target_s)
    lp = cfg.get("planning", {}).get("lessons_per_topic", {})
    n_min, n_max = (lessons, lessons) if lessons else (lp.get("min", 3), lp.get("max", 12))
    _, md = _rules()
    brain = Brain(cfg, "planner", log)
    log(f"planning '{text}' ({n_min}-{n_max} lessons, ~{target}s each)")
    searches = [r["q"] for r in research.expand(search_question or text, "en")
                if not (backlog._key_words(r["q"]) & backlog.OFF_TOPIC)][:15]
    if searches:
        log(f"  search demand: {len(searches)} related questions")
    topic["searches"] = searches
    res = brain.ask_json(prompts.plan(topic, md, n_min, n_max, target, searches), prompts.SYSTEM, schemas.PLAN)
    items = res.get("lessons", [])
    if not items:
        raise ValueError("planner returned no lessons")
    combos = variation.pick(cfg, config.ROOT / "data" / "variation-history.json", len(items))
    seen = set()
    for i, (l, v) in enumerate(zip(items, combos), start=1):
        lid = slugify(l.get("id") or l.get("title") or f"lesson-{i}")
        while lid in seen:
            lid += "-b"
        seen.add(lid)
        l["id"] = f"{i:02d}-{lid}"
        l["variation"] = v
        l["target_s"] = target
        l["visuals"] = {"engine": "manim-beats", "orientation": "vertical"}
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / "topic.json").write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (tdir / "plan.json").write_text(json.dumps({"planned_by": brain.used, "planned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                "lessons": items}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"{len(items)} lessons -> {tdir / 'plan.json'} (by {brain.used})")
    return tdir


PRE = {"fn": None}            # set per lesson by write_lesson: layout pre-check (visuals/preflight.py)


def _checked(script, lang, rules, profs):
    r = validate.check(script, lang, rules, profs, strict_length=True)
    beat_errors = beats.check(script.get("segments", []))
    math_errors, _ = facts.check(script)
    r["errors"] += beat_errors + math_errors
    r["ok"] = r["ok"] and not beat_errors and not math_errors
    if r["ok"] and PRE["fn"]:    # only scripts that pass everything else pay for the Manim build
        lay = PRE["fn"](script)
        if lay:
            r["errors"] += [f"layout {p}" for p in lay]
            r["ok"] = False
    return r


def _fix_loop(brain: Brain, script: dict, lang: str, rules: dict, md: str, profs: dict, log) -> tuple[dict, dict]:
    result = _checked(script, lang, rules, profs)
    for n in range(MAX_REVISIONS):
        if result["ok"]:
            break
        log(f"  {lang}: {len(result['errors'])} problems, revision {n + 1}")
        script = brain.ask_json(prompts.revise(script, result["errors"], md), prompts.SYSTEM, schemas.REVISE).get("script", script)
        result = _checked(script, lang, rules, profs)
    return script, result


def flagged(rv: dict) -> list[dict]:
    return [c for c in rv.get("claims", []) if c.get("verdict") != "correct"]


def review_fixes(rv: dict) -> list[str]:
    """The reviewer's findings as revision instructions: claims not marked correct, tone, removable words."""
    return ([f"{c.get('segment')}: '{c.get('claim')}' is {c.get('verdict')}; fix: {c.get('fix') or 'remove it'}"
             for c in flagged(rv)] + [f"tone: {t}" for t in rv.get("tone", [])] +
            [f"remove: {r}" for r in rv.get("removable", [])])


def _fact_check(writer: Brain, reviewer: Brain, script: dict, result: dict, ask, lang: str, rules: dict, md: str,
                profs: dict, log) -> tuple[dict, dict, dict]:
    """Review gate: the reviewer checks the script; if it flags anything, the writer revises once and the
    reviewer checks the revised script again. The returned review is the last one, so review_flags (which marks
    the package for attention before publishing) counts only what is still open."""
    rv = reviewer.ask_json(ask(script), prompts.SYSTEM, schemas.REVIEW)
    first = len(flagged(rv))
    fixes = review_fixes(rv)
    if fixes:
        log(f"  {lang}: reviewer flagged {len(fixes)} items")
        script = writer.ask_json(prompts.revise(script, fixes, md), prompts.SYSTEM, schemas.REVISE).get("script", script)
        script, result = _fix_loop(writer, script, lang, rules, md, profs, log)
        if first:                                    # wrong or uncertain facts: check the revision itself
            sources = rv.get("sources", [])
            rv = reviewer.ask_json(ask(script), prompts.SYSTEM, schemas.REVIEW)
            rv["sources"] = list(dict.fromkeys(sources + rv.get("sources", [])))
            if flagged(rv):
                log(f"  {lang}: {len(flagged(rv))} claims still flagged after revision; marked for your spot-check")
    rv["flags_first"] = first
    return script, result, rv


_BAD_CITE = re.compile(r"check|comput|calculat|verif|derived|manim|code|script|segment|=|≈|\bwhich is\b|"
                       r"comprobad|calculad|verificad|código", re.I)


def _good_cite(cite) -> str | None:
    """Same rule as visuals/lesson_scene.good_cite: a publication or organisation, never a checking note."""
    c = str(cite or "").strip().strip(".")
    return None if (not c or len(c) > 48 or _BAD_CITE.search(c)) else c


def write_lesson(cfg: dict, tdir: Path, lesson: dict, langs: list[str], force: bool = False, log=print) -> dict:
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig"))
    ldir = tdir / "lessons" / lesson["id"]
    ldir.mkdir(parents=True, exist_ok=True)
    rules, md = _rules()
    profs = config.profiles(cfg, topic.get("profiles"))
    lo, target, hi = length_window(cfg, topic.get("profiles"))
    target = lesson.get("target_s", target)
    writer, reviewer = Brain(cfg, "writer", log), Brain(cfg, "reviewer", log)
    vis = lesson.get("visuals", {})
    PRE["fn"] = None
    if cfg.get("engines", {}).get("visuals", {}).get("preflight", True) and not (ldir / "scene.py").exists():
        PRE["fn"] = lambda sc: preflight.run(sc, vis.get("orientation", "vertical"), lesson.get("variation"),
                                             python=config.render_python(cfg))
    report = {"lesson": lesson["id"], "languages": {}}

    en_file = ldir / "script.en.json"
    if force or not en_file.exists():
        wps = float(rules.get("narration_rate_wps", {}).get("en", 2.6))
        budget = int((target - 2.5) * wps)
        log(f"{lesson['id']} en: writing (~{budget} words)")
        res = writer.ask_json(prompts.write_en(lesson, md, budget, wps, f"target {target}s, window {lo}-{hi}s",
                                               lesson.get("variation", {})), prompts.SYSTEM, schemas.WRITE_EN)
        script = res.get("script", res)
        script, result = _fix_loop(writer, script, "en", rules, md, profs, log)
        # owner rule 2026-12-07: every topic is fact-checked; there is no switch
        script, result, rv = _fact_check(writer, reviewer, script, result, lambda sc: prompts.review(sc, lesson),
                                         "en", rules, md, profs, log)
        if True:
            if rv.get("sources"):
                script["sources"] = list(dict.fromkeys(script.get("sources", []) + rv["sources"]))[:5]
            # on-screen citation for specific facts (numbers, dates) the checker confirmed
            if cfg.get("accuracy", {}).get("on_screen_citations", True):
                segs = {x["id"]: x for x in script.get("segments", [])}
                for c in rv.get("claims", []):
                    sg = segs.get(c.get("segment"))
                    if sg and c.get("verdict") == "correct" and c.get("cite") and any(ch.isdigit() for ch in str(c.get("claim"))):
                        if _good_cite(c.get("cite")):
                            sg.setdefault("cite", _good_cite(c.get("cite")))
        script.update(language="en", hooks=res.get("hooks"), written_by=writer.used, reviewed_by=reviewer.used,
                      checks={"ok": result["ok"], "errors": result["errors"], "warnings": result["warnings"],
                              "review_flags": len(flagged(rv)), "review_flags_first": rv.get("flags_first", 0)})
        en_file.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        _, fx = facts.check(script)
        (ldir / "facts.json").write_text(json.dumps(fx, indent=2, ensure_ascii=False), encoding="utf-8")
        (ldir / "review.en.json").write_text(json.dumps(rv, indent=2, ensure_ascii=False), encoding="utf-8")
        report["languages"]["en"] = result
    en = json.loads(en_file.read_text(encoding="utf-8"))

    for lang in [l for l in langs if l != "en"]:
        f = ldir / f"script.{lang}.json"
        if f.exists() and not force:
            continue
        wps = float(rules.get("narration_rate_wps", {}).get(lang, 2.5))
        budget = int((target - 2.5) * wps)
        log(f"{lesson['id']} {lang}: writing natively (~{budget} words)")
        terms = glossary.for_script(lang, topic, en)
        res = writer.ask_json(prompts.write_native(en, lang, md, budget, terms), prompts.SYSTEM, schemas.WRITE_NATIVE)
        script = res.get("script", res)
        script, result = _fix_loop(writer, script, lang, rules, md, profs, log)
        g_warn = glossary.check(script, en, lang, topic)
        if g_warn:                                   # one targeted revision, then keep as warnings
            script = writer.ask_json(prompts.revise(script, g_warn, md), prompts.SYSTEM, schemas.REVISE).get("script", script)
            script, result = _fix_loop(writer, script, lang, rules, md, profs, log)
        prop = {k: v for k, v in (res.get("glossary_proposed") or {}).items()
                if isinstance(v, str) and k not in glossary.entries(lang, topic)}
        if prop:                                     # owner promotes good ones into config/glossary.json
            tf = tdir / "topic.json"
            t = json.loads(tf.read_text(encoding="utf-8-sig"))
            t.setdefault("glossary_proposed", {}).setdefault(lang, {}).update(prop)
            tf.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        # fact-check this language too: numbers, units and terms must match the checked English version
        script, result, rv = _fact_check(writer, reviewer, script, result,
                                         lambda sc, lang=lang: prompts.review_native(sc, en, lang, lesson),
                                         lang, rules, md, profs, log)
        # glossary warnings last: the fact-check revision makes a fresh result, so earlier ones would be lost
        result["warnings"] = list(dict.fromkeys(result.get("warnings", []) + glossary.check(script, en, lang, topic)))
        (ldir / f"review.{lang}.json").write_text(json.dumps(rv, indent=2, ensure_ascii=False), encoding="utf-8")
        script.update(language=lang, written_by=writer.used, reviewed_by=reviewer.used,
                      checks={"ok": result["ok"], "errors": result["errors"], "warnings": result["warnings"],
                              "review_flags": len(flagged(rv)), "review_flags_first": rv.get("flags_first", 0)})
        f.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report["languages"][lang] = result
    return report


def file_log(path: Path, log=print):
    """log() that also appends a timestamped line to a file, so a run started from a .bat can be followed."""
    path.parent.mkdir(parents=True, exist_ok=True)

    def _log(msg, *a, **k):
        log(msg)
        with path.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + str(msg) + "\n")
    return _log


def write_topic(cfg: dict, tdir: Path, lessons: list[str] | None = None, langs: list[str] | None = None,
                force: bool = False, log=print) -> dict:
    log = file_log(tdir / "logs" / "write.log", log)
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig"))
    plan = json.loads((tdir / "plan.json").read_text(encoding="utf-8-sig"))
    langs = langs or topic.get("languages") or ["en"]
    out = {"topic": topic["topic"], "lessons": []}
    for l in plan["lessons"]:
        if lessons and l["id"] not in lessons:
            continue
        try:
            out["lessons"].append(write_lesson(cfg, tdir, l, langs, force, log))
        except brain_llm.QuotaError as e:            # no point trying the next lessons now
            log(f"{l['id']}: stopped, {str(e).splitlines()[0]}")
            log("Claude usage limit reached: the remaining lessons stay unwritten. Run the same command again "
                "after the limit resets; finished lessons are kept.")
            out["lessons"].append({"lesson": l["id"], "error": str(e), "quota": True})
            out["stopped_on_quota"] = True
            break
        except Exception as e:                       # one lesson failing never stops the topic
            log(f"{l['id']}: FAILED {e}")
            out["lessons"].append({"lesson": l["id"], "error": str(e)})
    return out


def check_topic(cfg: dict, tdir: Path) -> list[dict]:
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig"))
    rules, _ = _rules()
    profs = config.profiles(cfg, topic.get("profiles"))
    rows = []
    for f in sorted((tdir / "lessons").glob("*/script.*.json")):
        lang = f.name.split(".")[1]
        sc = json.loads(f.read_text(encoding="utf-8-sig"))
        r = validate.check(sc, lang, rules, profs)
        m_err, _ = facts.check(sc)
        r["errors"] += m_err
        r["ok"] = r["ok"] and not m_err
        en_f = f.parent / "script.en.json"
        if lang != "en" and en_f.exists():
            r["warnings"] = r.get("warnings", []) + glossary.check(sc, json.loads(en_f.read_text(encoding="utf-8-sig")), lang, topic)
        rows.append({"lesson": f.parent.name, "lang": lang, **r})
    return rows
