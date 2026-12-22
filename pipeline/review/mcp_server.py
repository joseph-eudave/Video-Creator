"""MCP server for the review loop and the timing and accuracy steps, so any agent (even a small local model)
runs them the same way: read the step card, run the tool, read the result, fix, repeat.

Run from the repo root (render environment on Windows); it works from any working folder:
    claude mcp add vc-review -- tools\\.venv\\Scripts\\python.exe pipeline\\review\\mcp_server.py

Tools only read and write inside this project folder; they never publish or delete anything.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent
sys.path.insert(0, str(PIPE))
sys.path.insert(0, str(PIPE / "visuals"))

from mcp.server.mcpserver import MCPServer  # noqa: E402

from core import config  # noqa: E402

STEPS = {
    "review_loop": (HERE / "REVIEW_STEP_CARD.md", HERE / "REVIEW_GUIDE.md"),
    "fact_list": (PIPE / "brain" / "FACTLIST_STEP_CARD.md", PIPE / "brain" / "FACTLIST_GUIDE.md"),
    "word_timeline": (PIPE / "core" / "WORD_TIMELINE_STEP_CARD.md", PIPE / "core" / "WORD_TIMELINE_GUIDE.md"),
    "narrator": (PIPE / "core" / "NARRATOR_STEP_CARD.md", PIPE / "core" / "NARRATOR_GUIDE.md"),
    "beat_grid": (PIPE / "sound" / "BEAT_GRID_STEP_CARD.md", PIPE / "sound" / "BEAT_GRID_GUIDE.md"),
    "house_rules": (PIPE / "visuals" / "HOUSE_RULES_STEP_CARD.md", PIPE / "visuals" / "HOUSE_RULES.md"),
    "animation_style": (PIPE / "visuals" / "STYLE_STEP_CARD.md", PIPE / "visuals" / "STYLE_GUIDE.md"),
    "export": (PIPE / "core" / "OUTPUT_STEP_CARD.md", PIPE / "core" / "OUTPUT_GUIDE.md"),
    "code2image": (PIPE / "visuals" / "CODE2IMAGE_STEP_CARD.md", PIPE / "visuals" / "CODE2IMAGE_GUIDE.md"),
    "topic_scheduler": (PIPE / "core" / "TOPIC_SCHEDULER_STEP_CARD.md", PIPE / "core" / "TOPIC_SCHEDULER_GUIDE.md"),
}

server = MCPServer(
    name="vc-review",
    title="Video-Creator review, facts and timing",
    instructions=("Make every video pass the same checks. For a finished video: get_step_card('review_loop') and "
                  "follow it (review_prepare, look at the pictures, review_score, fix the fix list, repeat). For a "
                  "script: style_check (animation style; get_step_card('animation_style')), house_rules_check, facts_check (facts_draft first if there is no fact list), words for cue "
                  "times after voicing. Every final video you render goes to output/<topic>/: get_step_card('export'); "
                  "export_video places one made outside vc build. To write a batch of scripts for a topic: "
                  "get_step_card('topic_scheduler'), topic_list, topic_batch (preview first). Never invent a source; "
                  "never raise a score to make a video pass."),
)


def _safe(path: str) -> Path:
    p = Path(path).expanduser().resolve()
    root = config.ROOT.resolve()                  # topics, builds and review folders all live in this project
    if not (p == root or root in p.parents):
        raise ValueError(f"{p} is outside the Video-Creator folder")
    return p


@server.tool(description="Read this first. step: review_loop, fact_list, word_timeline, beat_grid, house_rules, "
                         "animation_style, export, code2image or topic_scheduler.")
def get_step_card(step: str = "review_loop") -> str:
    if step not in STEPS:
        raise ValueError(f"step must be one of {', '.join(STEPS)}")
    return STEPS[step][0].read_text(encoding="utf-8")


@server.tool(description="The longer guide for a step (why, settings, what good looks like, troubleshooting).")
def get_guide(step: str = "review_loop") -> str:
    if step not in STEPS:
        raise ValueError(f"step must be one of {', '.join(STEPS)}")
    return STEPS[step][1].read_text(encoding="utf-8")


@server.tool(description="Put a finished video into output/<topic>/ and READY.md (the export step card). For a "
                         "video made outside vc build: a hand-run script, a one-off or test render. lesson and lang "
                         "name it <lesson>-<lang>.mp4; test marks it a test render.")
def export_video(topic_dir: str, video: str, lesson: str = "", lang: str = "", test: bool = False) -> dict:
    from core import outbox
    t, v = _safe(topic_dir), _safe(video)
    if (lesson == "") != (lang == ""):
        raise ValueError("give lesson and lang together, or neither")
    f = outbox.place_file(config.load(), t, v, lesson=lesson or None, lang=lang or None, test=test or None,
                          source="mcp export_video", log=lambda *_: None)
    return {"file": str(f) if f else None, "ready_md": str(outbox.topic_folder(config.load(), t) / outbox.INDEX)}


@server.tool(description="Start a review round for a finished video: contact sheet, phone sheet, action strips, "
                         "automatic checks and TASK.md. Returns the round folder and the picture files to look at.")
def review_prepare(video: str, visuals_log: str = "") -> dict:
    from review import loop
    cfg = config.load()
    v = _safe(video)
    return loop.prepare(config.ffmpeg(cfg), v, None, _safe(visuals_log) if visuals_log else None, cfg.get("review", {}))


@server.tool(description="The reviewer's instructions for the newest round (what to look at, criteria, answer format).")
def review_task(review_dir: str) -> str:
    rounds = sorted(_safe(review_dir).glob("round-*"))
    if not rounds:
        raise ValueError("no round yet; call review_prepare first")
    return (rounds[-1] / "TASK.md").read_text(encoding="utf-8")


@server.tool(description="Record the scores for the newest round. scores_json: {\"hook\": {\"score\": 7, \"why\": "
                         "\"tile 1 is a title card\"}, ...} for every criterion. Returns pass/fail, the fix list and "
                         "what to do next.")
def review_score(review_dir: str, scores_json: str, reviewer: str = "") -> dict:
    from review import loop, rubric
    rv = config.load().get("review", {})
    rubric.PASS_SCORE = int(rv.get("pass_score", rubric.PASS_SCORE))
    return loop.score(_safe(review_dir), json.loads(scores_json), reviewer, int(rv.get("max_rounds", rubric.MAX_ROUNDS)))


@server.tool(description="All rounds so far for a video: scores, fix lists, passed or not, what is next.")
def review_status(review_dir: str) -> dict:
    from review import rubric
    return rubric.load(_safe(review_dir) / "review.json")


@server.tool(description="Write a fact list to fill in (factlist.json) with every number the script shows or says. "
                         "Never overwrites an existing one; returns the draft.")
def facts_draft(lesson_dir: str, lang: str = "en") -> dict:
    from brain import factlist
    d = _safe(lesson_dir)
    draft = factlist.draft(json.loads((d / f"script.{lang}.json").read_text(encoding="utf-8-sig")), lang)
    out = d / "factlist.json"
    if not out.exists():
        out.write_text(json.dumps(draft, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"written": str(out), "facts": draft["facts"]}
    return {"written": None, "note": "factlist.json exists; not overwritten", "facts": draft["facts"]}


@server.tool(description="Fact list gate for one lesson: every number on screen or spoken has a sourced fact with a "
                         "quote. Writes sources.<lang>.md. Returns errors to fix.")
def facts_check(lesson_dir: str, lang: str = "en") -> dict:
    from brain import factlist
    return factlist.gate(_safe(lesson_dir), lang)


@server.tool(description="House rules (banned looks and rhythm) for a script file. Returns errors and warnings.")
def house_rules_check(script_file: str) -> dict:
    from visuals import house_rules
    from core import wordline
    sc = json.loads(_safe(script_file).read_text(encoding="utf-8-sig"))
    e, w = house_rules.check(sc)
    return {"errors": e + wordline.check_script(sc), "warnings": w}


@server.tool(description="Animation styles (3d, 2d, manim, plus any in config): which beats each uses, whether this "
                         "PC can render it, and the default.")
def animation_styles() -> list[dict]:
    from visuals import styles
    cfg = config.load()
    out = []
    for c in styles.choices(cfg):
        if c["ready"]:
            s = styles.resolve(cfg, c["id"])
            c.update(main=s["main"], allowed=s["allowed"], min_main=s["min_main"], max_text=s["max_text"],
                     example=s["example"], prompt=styles.prompt_block(s))
        out.append(c)
    return out


@server.tool(description="Check a script's pictures against an animation style (the script's own style, else the one "
                         "given, else the default). Returns errors to fix; fix_hints lists the main beats to use.")
def style_check(script_file: str, style: str = "") -> dict:
    from visuals import styles, visual_gate
    cfg = config.load()
    sc = json.loads(_safe(script_file).read_text(encoding="utf-8-sig"))
    st = styles.resolve(cfg, sc.get("animation_style") or style or None)
    notes = visual_gate.repair(sc, st)
    return {"style": st["id"], "errors": visual_gate.check(sc, st), "type_spellings_fixed": notes,
            "fix_hints": {"main_beats": st["main"], "allowed": st["allowed"], "example": st["example"]}}


@server.tool(description="Why a video shows text instead of animation: per segment the planned beat, whether it is "
                         "text only, and whether the render fell back to text and why. Also who wrote the script.")
def visuals_report(topic_dir: str, lesson: str = "", lang: str = "") -> list[dict]:
    from visuals import visual_report as vr
    return vr.topic_report(config.load(), _safe(topic_dir), lesson or None, [lang] if lang else None)


@server.tool(description="Word timeline of a built lesson (needs the voice, pace and timing stages) and the time of "
                         "every on_word cue. Errors name cues whose word the narrator did not say.")
def words(lesson_dir: str, lang: str = "en", use_asr: bool = True) -> dict:
    from core import wordline
    d = _safe(lesson_dir)
    b = d / "build" / lang
    script = json.loads((d / f"script.{lang}.json").read_text(encoding="utf-8-sig"))
    timing = json.loads((b / "timing.json").read_text(encoding="utf-8"))
    wavs = {s["id"]: b / "voice" / f"{s['id']}.wav" for s in script["segments"]}
    tl = wordline.ensure(b, script, timing, wavs, lang, use_asr)
    errs, placed = wordline.check_built(script, tl)
    return {"engine": tl["engine"], "words": len(tl["words"]), "cues": placed,
            "errors": wordline.check_script(script) + errs, "file": str(b / "words.json")}


@server.tool(description="Beats and downbeats of a music bed (Beat This!, else librosa). None when neither is installed.")
def beat_grid(music_wav: str) -> dict | None:
    from sound import beatgrid
    g = beatgrid.grid(_safe(music_wav))
    return None if g is None else {"engine": g["engine"], "beats": len(g["beats"]), "first_beats": g["beats"][:16],
                                   "downbeats": g["downbeats"][:16]}


@server.tool(description="Illustration beats of a topic that still need a Code2Image drawing (read "
                         "get_step_card('code2image') first). Writes .zwork/code2image/<topic>/jobs.json and JOBS.md.")
def code2image_todo(topic: str, langs: list[str] | None = None) -> list[dict]:
    from core.build import load_topic
    from engines import code2image
    cfg = config.load()
    t = _safe(topic)
    _, lessons = load_topic(t)
    scripts = [L.script(lg) for L in lessons for lg in (langs or ["en", "es"]) if L.script_file(lg).exists()]
    return code2image.write_jobs(cfg, config.ROOT / "library", scripts, config.ROOT / ".zwork" / "code2image" / t.name)


@server.tool(description="Store a finished Code2Image drawing for one job from code2image_todo (PNG at the job's "
                         "size; source = the folder with its drawing code). The next build uses it.")
def code2image_add(topic: str, job: str, png: str, source: str = "") -> dict:
    from engines import code2image
    cfg = config.load()
    t = _safe(topic)
    jobs = json.loads((config.ROOT / ".zwork" / "code2image" / t.name / "jobs.json").read_text(encoding="utf-8"))
    j = next((x for x in jobs if x["key"] == job), None)
    if j is None:
        raise ValueError(f"no job {job!r}; run code2image_todo first")
    return code2image.add(cfg, config.ROOT / "library", j["prompt"], _safe(png), _safe(source) if source else None)


@server.tool(description="Topics scheduler (get_step_card('topic_scheduler') first): the topics that can be queued as "
                         "a batch of scripts, with their group, default scripts per batch, languages, guide, briefs and "
                         "where they came from. find: words to look for; tests: include test topics.")
def topic_list(find: str = "", tests: bool = False) -> list[dict]:
    from core import topic_schedule
    words = find.lower().split()
    keep = ("id", "topic", "group", "lessons", "languages", "guide", "series", "briefs_ok", "instructions", "from",
            "made", "blocked")
    return [{k: t.get(k) for k in keep} for t in topic_schedule.catalog(config.load())["topics"]
            if (tests or not t["test"]) and all(w in (t["topic"] + " " + t["group"]).lower() for w in words)]


@server.tool(description="Queue one batch of scripts for a topic (plan + write + fact-check every script; nothing is "
                         "voiced or rendered) in the GUI job queue. topic_id from topic_list, or topic as text. "
                         "lessons: scripts in the batch (0 = the topic's default). languages: e.g. ['en','es'] (empty "
                         "= the topic's). instructions: your custom instructions (omit = the topic's default ones). "
                         "start_at: HH:MM or YYYY-MM-DDTHH:MM local time, empty = when its turn comes. preview=True "
                         "(the default) only shows the command and the folder; set preview=False to queue it. The GUI "
                         "(GUI.bat) runs the queue; a batch queued while it is closed waits for it.")
def topic_batch(topic_id: str = "", topic: str = "", lessons: int = 0, languages: list[str] | None = None,
                instructions: str | None = None, start_at: str = "", preview: bool = True) -> dict:
    from gui import server as gui
    form = {"id": topic_id, "topic": topic, "start_at": start_at, "preview": preview}
    if lessons:
        form["lessons"] = max(1, min(12, int(lessons)))
    if languages:
        form["languages"] = languages
    if instructions is not None:
        form["instructions"] = instructions
    return gui.topic_batch(form)


@server.tool(description="Batches of scripts waiting in the GUI queue: place in line, start time, topic folder.")
def topic_batches_waiting() -> list[dict]:
    from gui import server as gui
    return gui._batch_jobs()


if __name__ == "__main__":
    server.run("stdio")
