"""Topic -> plan.json (lessons) -> script.<lang>.json, each script validated, fact-checked and revised."""

from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path

from core import config
from . import facts, glossary, guidelines, prompts, schemas, similarity, topic_guides, validate, variation
from visuals import beats, house_rules, preflight, styles, visual_gate
from core import wordline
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
    # a profile without target_s ("length": "story", YouTube Shorts) has no preferred length: the others
    # decide, and if none has one the plan's hint is 60 s inside the window
    ts = [p["target_s"] for p in profs.values() if p.get("target_s")]
    target = min(max(int(sum(ts) / len(ts)) if ts else 60, lo), hi)
    return lo, target, hi


def follows_story(cfg: dict, names: list[str] | None) -> bool:
    """True when no chosen platform asks for a set length (only "length": "story" profiles, e.g. YouTube Shorts)."""
    profs = config.profiles(cfg, names)
    return bool(profs) and not any(p.get("target_s") for p in profs.values())


def profiles_orientation(cfg: dict, names: list[str] | None) -> str:
    """"horizontal" when every chosen platform profile is 16:9 (the default youtube_mid), else "vertical"."""
    defs = _profile_defs(cfg)
    orients = {defs[n].get("orientation", "vertical") for n in (names or []) if n in defs}
    return "horizontal" if orients == {"horizontal"} else "vertical"


def _profile_defs(cfg: dict) -> dict[str, dict]:
    pp = cfg.get("formats", {}).get("platform_profiles", {})
    return {k: v for k, v in pp.items() if isinstance(v, dict) and not k.startswith("_")}


def resolve_length(cfg: dict, preset_id: str, profiles: list[str] | None, lessons: int | None = None) -> dict:
    """Lesson length, platforms and orientation for a GUI length preset.

    Before, the preset's seconds were clamped into the window every selected platform accepts, so with the
    default Shorts/Reels/TikTok the 4-minute and 12-minute presets silently became 90 s. Now the preset
    wins: platforms that can't take that length are dropped, and if none is left the defined platforms
    that can take it (in the preset's orientation) are used instead. Every change is listed in "notes".

    A preset with chapter_max_s is a topic compilation: each lesson becomes one chapter of at most
    chapter_max_s seconds, the topic gets long_form (so `vc compile` can join them horizontally), and the
    preset's target is the length of the whole compilation.
    """
    presets = {p["id"]: p for p in cfg.get("formats", {}).get("gui_duration_presets", []) if p.get("id")}
    if preset_id not in presets:
        raise ValueError(f"unknown length preset '{preset_id}'; known: {', '.join(presets) or 'none'}")
    p = presets[preset_id]
    defs = _profile_defs(cfg)
    chosen = [n for n in (profiles or cfg["formats"]["platform_profiles"].get("selected", [])) if n in defs]
    orient = p.get("orientation") or ["vertical", "horizontal"]
    notes, long_form = [], bool(p.get("chapter_max_s"))
    if long_form:
        n = lessons or cfg.get("planning", {}).get("lessons_per_topic", {}).get("min", 3)
        cap = int(p["chapter_max_s"])
        target = max(60, min(cap, round(p["target_s"] / max(1, n))))
        lo, hi = max(30, round(target * 0.75)), cap
        notes.append(f"compilation: {n} lessons of ~{target}s (chapters up to {cap}s) for ~{p['target_s']}s in all")
    else:
        lo, target, hi = int(p.get("min_s", 0)), int(p["target_s"]), int(p.get("max_s", p["target_s"]))

    def takes(name):
        d = defs[name]
        return d.get("min_s", 0) <= target <= d.get("max_s", 10 ** 6)

    keep = [n for n in chosen if takes(n)]
    dropped = [n for n in chosen if n not in keep]
    if dropped:
        notes.append(f"left out {', '.join(dropped)}: {target}s is outside what they accept")
    if not keep:
        keep = [n for n, d in defs.items() if takes(n) and d.get("orientation", "vertical") in orient]
        if keep:
            notes.append(f"using {', '.join(keep)} instead, the platforms that take {target}s")
    if not keep:                                   # nothing takes it: keep platforms whose hard cap allows it
        keep = [n for n in (chosen or defs) if target <= defs[n].get("max_s", 10 ** 6)
                and defs[n].get("orientation", "vertical") in orient] or chosen
        notes.append(f"no platform's usual window takes {target}s; kept {', '.join(keep) or 'none'}, "
                     "and the delivery check will warn about length")
    orients = {defs[n].get("orientation", "vertical") for n in keep}
    orientation = "horizontal" if orients == {"horizontal"} else "vertical"
    return {"profiles": keep, "lo": lo, "target": target, "hi": hi, "long_form": long_form,
            "orientation": orientation, "notes": notes}


def _rules():
    path = config.ROOT / "config" / "scripting-guidelines.md"
    return guidelines.load(path), path.read_text(encoding="utf-8-sig")


def plan_topic(cfg: dict, text: str, slug: str | None = None, lessons: int | None = None,
               audience: str | None = None, profiles: list[str] | None = None, note: str | None = None,
               languages: list[str] | None = None, target_s: int | None = None, series: str | None = None,
               search_question: str | None = None, preset: str | None = None, guide: str | None = None,
               source: dict | None = None, scene_style: str | None = None, style: str | None = None,
               log=print) -> Path:
    """source: an article / PDF from brain/sources.load(); kept as source.txt in the topic and taught from.
    style: the animation style id (visuals/styles.py); an unknown one, or one this PC can't render, stops here."""
    style = styles.resolve(cfg, style)["id"]       # unknown or not installable here: stop before any brain call
    text = text or (source or {}).get("title") or ""
    if not text.strip():
        raise ValueError("give a topic, or a source with a title")
    from publish import disclosure                 # hard rule: no synthetic narrator giving sensitive advice
    cat = disclosure.sensitive(f"{text} {search_question or ''}")
    if cat:
        raise ValueError(f"'{text}' reads as {cat} advice; a synthetic narrator never gives finance, health, legal or "
                         "political advice (YouTube does not pay for AI personas on sensitive topics). Reframe it as "
                         "how the sound or the maths works, or leave it out")
    slug = slug or slugify(text)
    tdir = config.ROOT / "topics" / slug
    if (tdir / "plan.json").exists():
        raise FileExistsError(f"{tdir} already has a plan; delete plan.json to re-plan")
    from . import backlog, research
    ser = backlog.load_series()
    pil = next((p for p in ser.get("pillars", []) if p["id"] == series), None)
    gid = guide or topic_guides.pick(text)
    guide_md = topic_guides.load(gid)
    # audience: what the owner typed, else the series' (music pillars), else the topic guide's, never a music default
    aud = audience or (pil and ser.get("audience")) or topic_guides.audience(guide_md) or \
        "curious adults and teens, no prior knowledge"
    topic = {"topic": text, "guide": gid, "audience": aud,
             "series": series, "series_name": pil and pil["name"], "series_angle": pil and pil.get("angle"),
             "search_question": search_question, "channel": ser.get("channel"),
             "languages": languages or ser.get("languages") or cfg.get("languages", ["en"]),
             "profiles": profiles or cfg["formats"]["platform_profiles"].get("selected", []),
             "creator_note": note, "glossary": {}, "animation_style": style}
    fmt0 = variation.series_format(ser, series)
    if fmt0:
        topic["series_format"] = fmt0
    if scene_style:
        topic["scene_style"] = scene_style
    if source:
        from . import sources
        topic["source"] = sources.meta(source)
    log = file_log(tdir / "logs" / "write.log", log)
    orientation = "vertical"
    if preset:                                     # GUI length preset: the preset decides, platforms follow
        r = resolve_length(cfg, preset, profiles, lessons)
        lo, target, hi = r["lo"], r["target"], r["hi"]
        topic["profiles"], topic["length_preset"], orientation = r["profiles"], preset, r["orientation"]
        if r["long_form"]:
            topic["long_form"] = True
        for n in r["notes"]:
            log(f"length preset '{preset}': {n}")
    else:
        lo, target, hi = length_window(cfg, topic["profiles"])
        orientation = profiles_orientation(cfg, topic["profiles"])
        if follows_story(cfg, topic["profiles"]):
            topic["length_follows_story"] = [lo, hi]
        if target_s:                               # older callers: seconds kept inside the platform window
            target = min(max(int(target_s), lo), hi) if lo <= hi else int(target_s)
    topic["orientation"] = orientation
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
    log(f"  topic guide: {gid}")
    if source:
        log(f"  source: {source['kind']} \"{source['title']}\" ({source['chars']} characters"
            f"{', shortened to ' + str(len(source['text'])) if source.get('truncated') else ''})")
    res = brain.ask_json(prompts.plan(topic, md, n_min, n_max, target, searches, guide_md, source), prompts.SYSTEM,
                         schemas.PLAN)
    items = res.get("lessons", [])
    if not items:
        raise ValueError("planner returned no lessons")
    if len(items) > n_max:                         # asked for at most n_max (a local model planned 4 for 1)
        log(f"  planner returned {len(items)} lessons for at most {n_max}; keeping the first {n_max}")
        items = items[:n_max]
    fmt = variation.series_format(ser, series)
    combos = variation.pick(cfg, config.ROOT / "data" / "variation-history.json", len(items))
    seen = set()
    for i, (l, v) in enumerate(zip(items, combos), start=1):
        lid = slugify(l.get("id") or l.get("title") or f"lesson-{i}")
        while lid in seen:
            lid += "-b"
        seen.add(lid)
        l["id"] = f"{i:02d}-{lid}"
        l["variation"] = variation.with_format(v, fmt, cfg.get("variation", {}).get("fixed_by_series", variation.FIXED))
        l["target_s"] = target
        l["visuals"] = {"engine": "manim-beats", "orientation": orientation, "style": style}
    for it in items:
        cat = disclosure.sensitive(f"{it.get('title', '')} {it.get('objective', '')}")
        if cat:
            log(f"  WARNING {it.get('title')}: reads as {cat} advice; a synthetic narrator must not give it")
            it["sensitive"] = cat
    for i, hits in similarity.check_plan(items, similarity.load(config.ROOT)).items():
        items[i]["similar_to"] = hits                 # same substance as a published or earlier lesson
        log(f"  WARNING {items[i]['id']} reads like {hits[0]['topic']}/{hits[0]['lesson']} "
            f"({hits[0]['score']:.2f}): \"{hits[0]['summary']}\"; change the story, not the title")
    tdir.mkdir(parents=True, exist_ok=True)
    if source:
        (tdir / "source.txt").write_text(source["text"], encoding="utf-8")
    (tdir / "topic.json").write_text(json.dumps(topic, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (tdir / "plan.json").write_text(json.dumps({"planned_by": brain.used, "planned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                "lessons": items}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"{len(items)} lessons -> {tdir / 'plan.json'} (by {brain.used})")
    return tdir


def guide_id(topic: dict) -> str:
    """The topic's guide: the one it was planned with, else the best match for its words (older topics)."""
    return topic.get("guide") or topic_guides.pick(topic.get("topic", ""))


def with_guide(md: str, topic: dict) -> str:
    """Scripting guidelines plus the topic guide: every write, revise and native prompt carries both."""
    block = topic_guides.prompt_block(topic_guides.load(guide_id(topic)))
    return md + ("\n\n" + block if block else "")


PRE = {"fn": None}            # set per lesson by write_lesson: layout pre-check (visuals/preflight.py)
TOPIC_DEFAULTS = {"scene_style": None}   # set per lesson by write_lesson from topic.json
STYLE = {"style": None}       # set per lesson by write_lesson: animation style (visuals/styles.py)


def _schema(base: dict) -> dict:
    st = STYLE["style"]
    return schemas.for_style(base, st["allowed"]) if st else base


def _checked(script, lang, rules, profs):
    r = validate.check(script, lang, rules, profs, strict_length=True)
    beat_errors = (beats.check(script.get("segments", [])) + beats.check_anchor(script) + wordline.check_script(script)
                   + visual_gate.check(script, STYLE["style"]))
    r["warnings"] = list(r.get("warnings", [])) + beats.repaired(script.get("segments", []))
    math_errors, _ = facts.check(script)
    look_errors, look_notes = house_rules.check(script)                  # visuals/house_rules.py
    r["errors"] += beat_errors + math_errors + look_errors
    r["warnings"] = r.get("warnings", []) + look_notes
    r["ok"] = r["ok"] and not beat_errors and not math_errors and not look_errors
    if r["ok"] and PRE["fn"]:    # only scripts that pass everything else pay for the Manim build
        lay = PRE["fn"](script)
        if lay:
            r["errors"] += [f"layout {p}" for p in lay]
            r["ok"] = False
    return r


def scene_style_default(segments: list, style: str | None) -> list[str]:
    """topic.json "scene_style" (vc new --scene-style 3d): a scene beat that names no style gets the topic's,
    instead of Blender's "2d" default. A local model asked for 3D wrote eight scene beats and no style
    (2026-12-15, local3d-dynamic-mic), so every one rendered flat. A style the writer chose is kept."""
    if style not in ("2d", "2.5d", "3d"):
        return []
    notes = []
    for x in segments:
        b = x.get("visual") if isinstance(x, dict) else None
        if isinstance(b, dict) and b.get("type") == "scene" and not b.get("style"):
            b["style"] = style
            notes.append(f"{x.get('id')}: scene style set to the topic's {style}")
    return notes


def _repair(script: dict, lang: str, log, lossy: bool = False) -> None:
    for note in scene_style_default(script.get("segments", []), TOPIC_DEFAULTS["scene_style"]):
        log(f"  {lang}: {note}")
    st = STYLE["style"]
    scene_ok = not st or "scene" in st.get("allowed", [])
    for note in beats.repair(script.get("segments", []), lossy=lossy, scene_ok=scene_ok):
        log(f"  {lang}: {note}")
    if lossy:
        for note in visual_gate.promote(script, st):
            log(f"  {lang}: {note}")


def _words(script: dict) -> int:
    return sum(len(str(x.get("narration", "")).split()) for x in script.get("segments", []) if isinstance(x, dict))


_CUT = re.compile(r"over the \d+s maximum|over the maximum|too long|cut|shorten|remov", re.I)


def keep_unasked_cuts(old: dict, new: dict, problems: list[str], log=None) -> dict:
    """A revision that comes back much shorter although no problem asked for a shorter script is a partial reply
    (a local model returned only the segments it changed): the segments it left out are put back, in their
    order. Baseline v1 2026-12-14: with Bionic every revision round shrank the script, ending at 6-40 s."""
    if not isinstance(new, dict) or not new.get("segments"):
        return old
    if any(_CUT.search(str(p)) for p in problems) or _words(new) >= 0.8 * _words(old):
        return new
    by_id = {x.get("id"): x for x in new["segments"] if isinstance(x, dict)}
    old_ids = [x.get("id") for x in old.get("segments", [])]
    if set(old_ids) <= set(by_id):                   # every segment is there, only shorter: a real edit
        return new
    merged = [by_id.get(x.get("id"), x) for x in old.get("segments", [])]
    merged += [x for x in new["segments"] if isinstance(x, dict) and x.get("id") not in old_ids]
    if log:
        log(f"  revision returned {_words(new)} of {_words(old)} words without being asked to cut; "
            f"kept the {len(old_ids) - len(set(by_id) & set(old_ids))} segment(s) it left out")
    return {**old, **new, "segments": merged}


def _revise(brain: Brain, script: dict, problems: list[str], md: str, log=None) -> dict:
    new = brain.ask_json(prompts.revise(script, problems, md, STYLE["style"]), prompts.SYSTEM,
                         _schema(schemas.REVISE)).get("script", script)
    return keep_unasked_cuts(script, new, problems, log)


def _fix_loop(brain: Brain, script: dict, lang: str, rules: dict, md: str, profs: dict, log) -> tuple[dict, dict]:
    """Rule checks and up to MAX_REVISIONS rewrites. Beats are fixed here first where that loses nothing
    (comparison -> compare); a beat the writer still can't get right ends as a statement, never as no picture."""
    _repair(script, lang, log)
    for note in visual_gate.repair(script, STYLE["style"]):
        log(f"  {lang}: {note}")
    result = _checked(script, lang, rules, profs)
    for n in range(MAX_REVISIONS):
        if result["ok"]:
            break
        log(f"  {lang}: {len(result['errors'])} problems, revision {n + 1}")
        script = _revise(brain, script, result["errors"], md, log)
        _repair(script, lang, log)
        visual_gate.repair(script, STYLE["style"])
        result = _checked(script, lang, rules, profs)
    if not result["ok"] and (beats.check(script.get("segments", [])) or beats.check_anchor(script)
                             or visual_gate.check(script, STYLE["style"])):
        _repair(script, lang, log, lossy=True)
        if beats.check_anchor(script):
            log(f"  {lang}: anchor dropped ({'; '.join(beats.check_anchor(script))})")
            script.pop("anchor", None)
        result = _checked(script, lang, rules, profs)
    return script, result


def flagged(rv: dict) -> list[dict]:
    return [c for c in rv.get("claims", []) if c.get("verdict") != "correct"]


def review_fixes(rv: dict) -> list[str]:
    """The reviewer's findings as revision instructions: claims not marked correct, tone, removable words, promise."""
    return ([f"{c.get('segment')}: '{c.get('claim')}' is {c.get('verdict')}; fix: {c.get('fix') or 'remove it'}"
             for c in flagged(rv)] + [f"tone: {t}" for t in rv.get("tone", [])] +
            [f"remove: {r}" for r in rv.get("removable", [])] + [f"promise: {p}" for p in rv.get("promise", [])])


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
        script = _revise(writer, script, fixes, md, log)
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


def topic_source(tdir: Path, topic: dict) -> dict | None:
    """The topic's article / PDF (planned with --from): its record in topic.json plus the text in source.txt."""
    src, f = topic.get("source"), tdir / "source.txt"
    if not src or not f.is_file():
        return None
    return {**src, "text": f.read_text(encoding="utf-8")}


def resume_state(tdir: Path, lessons=None, langs=None) -> dict:
    """Which scripts a resume keeps and which it writes: {"kept": n, "missing": ["<lesson> <lang>", ...]}.
    English is written first for every lesson (the other languages are written from it)."""
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig"))
    plan = json.loads((tdir / "plan.json").read_text(encoding="utf-8-sig"))
    want = langs or topic.get("languages") or ["en"]
    kept, missing = 0, []
    for l in plan.get("lessons", []):
        if lessons and l["id"] not in lessons:
            continue
        for lang in dict.fromkeys(["en", *want]):
            if (tdir / "lessons" / l["id"] / f"script.{lang}.json").exists():
                kept += 1
            else:
                missing.append(f"{l['id']} {lang}")
    return {"kept": kept, "missing": missing}


def write_lesson(cfg: dict, tdir: Path, lesson: dict, langs: list[str], force: bool = False, log=print) -> dict:
    topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig"))
    source = topic_source(tdir, topic)
    ldir = tdir / "lessons" / lesson["id"]
    ldir.mkdir(parents=True, exist_ok=True)
    rules, md = _rules()
    md = with_guide(md, topic)
    profs = config.profiles(cfg, topic.get("profiles"))
    lo, target, hi = length_window(cfg, topic.get("profiles"))
    target = lesson.get("target_s", target)
    writer, reviewer = Brain(cfg, "writer", log), Brain(cfg, "reviewer", log)
    vis = lesson.get("visuals", {})
    PRE["fn"] = None
    TOPIC_DEFAULTS["scene_style"] = topic.get("scene_style")
    # animation style: the lesson's own, else the topic's; older plans have none and keep the old menu.
    # An unknown style, or one this PC cannot render, stops here with the reason (styles.StyleError).
    style_id = vis.get("style") or topic.get("animation_style")
    STYLE["style"] = styles.resolve(cfg, style_id) if style_id and not (ldir / "scene.py").exists() else None
    if STYLE["style"]:
        log(f"{lesson['id']}: animation style {STYLE['style']['label']} (main beats: {', '.join(STYLE['style']['main'])})")
    if cfg.get("engines", {}).get("visuals", {}).get("preflight", True) and not (ldir / "scene.py").exists():
        PRE["fn"] = lambda sc: preflight.run(sc, vis.get("orientation", "vertical"), lesson.get("variation"),
                                             python=config.render_python(cfg))
    report = {"lesson": lesson["id"], "languages": {}}

    en_file = ldir / "script.en.json"
    if force or not en_file.exists():
        wps = float(rules.get("narration_rate_wps", {}).get("en", 2.6))
        budget = int((target - 2.5) * wps)
        log(f"{lesson['id']} en: writing (~{budget} words)")
        brief = {**lesson, "owner_note": topic["creator_note"]} if topic.get("creator_note") else dict(lesson)
        if topic.get("series_format"):             # the series' recognisable opening and structure
            brief["series_format"] = topic["series_format"]
        from core import owner_input
        mine = owner_input.for_writer(ldir)
        if mine:                                   # the owner's own line, opinion or example, in his words
            brief["owner_input"] = mine
            log(f"{lesson['id']} en: {len(mine)} owner input(s) go into the script")
        res = writer.ask_json(prompts.write_en(brief, md, budget, wps, f"target {target}s, window {lo}-{hi}s",
                                               lesson.get("variation", {}), source, STYLE["style"]), prompts.SYSTEM,
                              _schema(schemas.WRITE_EN))
        script = res.get("script", res)
        script, result = _fix_loop(writer, script, "en", rules, md, profs, log)
        # owner rule 2026-12-07: every topic is fact-checked; there is no switch
        script, result, rv = _fact_check(writer, reviewer, script, result, lambda sc: prompts.review(sc, lesson, source),
                                         "en", rules, md, profs, log)
        if True:
            if source:                                     # the owner's article is always credited first
                from . import sources as src_mod
                own = src_mod.credits(source)
                script["sources"] = own + [x for x in script.get("sources", []) if x not in own]
            if rv.get("sources"):
                keep = max(5, len(src_mod.credits(source)) if source else 0)
                script["sources"] = list(dict.fromkeys(script.get("sources", []) + rv["sources"]))[:keep]
            # on-screen citation for specific facts (numbers, dates) the checker confirmed
            if cfg.get("accuracy", {}).get("on_screen_citations", True):
                segs = {x["id"]: x for x in script.get("segments", [])}
                for c in rv.get("claims", []):
                    sg = segs.get(c.get("segment"))
                    if sg and c.get("verdict") == "correct" and c.get("cite") and any(ch.isdigit() for ch in str(c.get("claim"))):
                        if _good_cite(c.get("cite")):
                            sg.setdefault("cite", _good_cite(c.get("cite")))
        if STYLE["style"]:
            script["animation_style"] = STYLE["style"]["id"]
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
        res = writer.ask_json(prompts.write_native(en, lang, md, budget, terms), prompts.SYSTEM, _schema(schemas.WRITE_NATIVE))
        script = res.get("script", res)
        script, result = _fix_loop(writer, script, lang, rules, md, profs, log)
        g_warn = glossary.check(script, en, lang, topic)
        if g_warn:                                   # one targeted revision, then keep as warnings
            script = _revise(writer, script, g_warn, md, log)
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
        if STYLE["style"]:
            script["animation_style"] = STYLE["style"]["id"]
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
        m_err, mf = facts.check(sc)
        look_err, look_notes = house_rules.check(sc)
        cue_err = wordline.check_script(sc)
        r["errors"] += m_err + look_err + cue_err
        r["warnings"] = r.get("warnings", []) + look_notes
        r["ok"] = r["ok"] and not m_err and not look_err and not cue_err
        gate = (cfg.get("review") or {}).get("facts_gate", "warn")         # brain/factlist.py
        if gate != "off":
            from . import factlist
            fl = factlist.load(f.parent)
            f_err, _ = factlist.check(sc, fl, mf, lang)
            if gate == "block":
                r["errors"] += [f"facts: {e}" for e in f_err]
                r["ok"] = r["ok"] and not f_err
            else:
                r["warnings"] += [f"facts: {e}" for e in f_err]
        en_f = f.parent / "script.en.json"
        if lang != "en" and en_f.exists():
            r["warnings"] = r.get("warnings", []) + glossary.check(sc, json.loads(en_f.read_text(encoding="utf-8-sig")), lang, topic)
        rows.append({"lesson": f.parent.name, "lang": lang, **r})
    return rows
