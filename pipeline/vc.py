#!/usr/bin/env python3
"""vc: the roadmap-v2 pipeline (M1 core).

    python pipeline/vc.py plan "How noise-cancelling headphones work" --lessons 5
    python pipeline/vc.py write topics/how-noise-cancelling-headphones-work
    python pipeline/vc.py check topics/fourier                    script rules only
    python pipeline/vc.py compile topics/fourier --lang en        long-form video with chapters (horizontal)
    python pipeline/vc.py eval --lang en                          golden-set eval of the brain (uses Claude)
    python pipeline/vc.py build topics/fourier                    every lesson x language
    python pipeline/vc.py build topics/fourier --lang es           one language
    python pipeline/vc.py build topics/fourier --stage visuals     one stage (and nothing else)
    python pipeline/vc.py build topics/fourier --force             ignore the cache
    python pipeline/vc.py build topics/fourier --dry-run           show what would run
    python pipeline/vc.py narrator --lang es --candidates 5        native narrator takes to pick from
    python pipeline/vc.py narrator --lang es --pick 3              make take 3 the channel narrator
    python pipeline/vc.py narrator --lang es --import take.wav --name joseph --use joseph   your own voice
    python pipeline/vc.py narrator --samples                       10 s es/en sample of every voice (GUI Settings)
    python pipeline/vc.py sfx whoosh --takes 4                    try the sound-effect generator on one tag

Exit codes: 0 ok · 1 a lesson failed · 2 usage.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import build, config  # noqa: E402

config.refresh_windows_path()


def cmd_build(a) -> int:
    rep = build.build(Path(a.topic), langs=a.lang, lessons=a.lesson, stages=a.stage,
                      force=a.force, dry_run=a.dry_run)
    print()
    if a.dry_run:
        return 0
    for lid, langs in rep["lessons"].items():
        for lang, e in langs.items():
            mark = "OK  " if e.get("ok") else "FAIL"
            print(f"{mark} {lid} {lang}: {e.get('output', '')}")
            for w in e.get("warnings", []):
                print(f"       note: {w}")
            for sname, st in e.get("stages", {}).items():
                if st.get("status") == "failed":
                    err = [l for l in str(st.get("error", "")).splitlines() if l.strip()]
                    key = err[0] if err else ""
                    print(f"       {sname} failed: {key.strip()[:200]}\n       log: {st.get('log', '')}")
    print(f"\n{'DONE' if rep['ok'] else 'FAILED'} in {rep['minutes']} min"
          + ("" if a.dry_run else f" - report: {Path(a.topic) / 'out' / 'report.json'}"))
    return 0 if rep["ok"] else 1


def cmd_narrator(a) -> int:
    from core import narrators
    cfg = config.load()
    d = cfg["engines"]["voice"]["drama3"]
    if a.samples:
        if not config.IS_WINDOWS:
            print("narrator samples need the Windows PC (Drama 3 on the GPU)")
            return 2
        made = narrators.make_samples(cfg, force=a.force)
        left = narrators.samples_todo(cfg)
        print(f"{len(made)} sample(s) made in {narrators.samples_dir(cfg)}" + (f"; {len(left)} still missing" if left else ""))
        return 1 if left else 0
    if a.approve or a.revoke:
        return _narrator_owner(a, cfg, narrators)
    if not a.lang and not (a.use and not a.import_take):
        print("--lang is needed (except with --use, --samples, --approve and --revoke)")
        return 2
    if a.list or a.use or a.import_take:
        a.lang = a.lang or "en"
        return _narrator_named(a, cfg, narrators)
    anchor = narrators.channel_anchor(cfg, a.lang)      # --candidates/--pick only ever make the channel anchor
    cand = anchor.parent / "candidates"
    if a.pick is not None:
        takes = sorted(cand.glob("*.wav"))
        if not 1 <= a.pick <= len(takes):
            print(f"--pick must be 1..{len(takes)}: " + ", ".join(t.name for t in takes))
            return 2
        shutil.copy2(takes[a.pick - 1], anchor)
        shutil.copy2(cand / "text.txt", anchor.with_suffix(".txt"))
        print(f"narrator for {a.lang}: {takes[a.pick - 1].name} -> {anchor}\n"
              "Lines made with the old narrator will be regenerated on the next build.")
        return 0
    if not config.IS_WINDOWS:
        print("narrator candidates need the Windows PC (Drama 3 on the GPU)")
        return 2
    text = a.text or {"en": "Every signal, even a messy one like this, is secretly a sum of simple sine waves.",
                      "es": "Toda señal, incluso una tan desordenada como esta, es en secreto una suma de ondas senoidales simples."
                      }.get(a.lang, "")
    tmp = config.ROOT / ".zwork" / f"narrator-{a.lang}.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps({"segments": [{"id": "s01", "narration": text}]}, ensure_ascii=False), encoding="utf-8")
    status = config.ROOT / ".zwork" / f"narrator-{a.lang}-status.json"
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(config.ROOT / "pipeline" / "engines" / "drama3_voice.ps1"),
                        "-ScriptFile", str(tmp), "-OutDir", str(config.ROOT / ".zwork" / "narrator-out"),
                        "-Anchor", str(anchor), "-StatusFile", str(status),
                        "-Exe", str(config.local(d["runtime"])), "-Model", str(config.local(d["model"])),
                        "-Candidates", str(a.candidates), "-SeedText", text])
    if r.returncode or not json.loads(status.read_text(encoding="utf-8-sig")).get("ok"):
        print(f"FAILED, see {status}")
        return 1
    print(f"\nListen to the takes in {cand}\nthen: python pipeline/vc.py narrator --lang {a.lang} --pick <n>")
    return 0


def _narrator_owner(a, cfg, narrators) -> int:
    """--approve NAME: the owner heard the clone test and says yes; --revoke: back to the channel anchor."""
    langs = a.langs or ([a.lang] if a.lang else narrators.languages(cfg))
    if a.revoke:
        done = narrators.revoke(langs if (a.langs or a.lang) else None)
        print(f"back to the channel anchor for {', '.join(done)}; the next build voices those videos again")
        return 0
    try:
        picks = narrators.approve(a.approve, langs, cfg)
    except ValueError as e:
        print(f"FAILED: {e}")
        return 1
    for lang, v in picks.items():
        print(f"{lang}: narrator {v}")
    print("Approved. Every new build in these languages is read by the clone; videos it reads tick YouTube's "
          "AI-use box (READY.md says so). Already-built videos are voiced again on their next build. "
          "Undo: vc narrator --revoke")
    return 0


def _narrator_named(a, cfg, narrators) -> int:
    """--list, --use NAME, --import TAKE --name NAME (core/narrators.py, NARRATOR_GUIDE.md)."""
    if a.import_take:
        if not a.name:
            print("--import needs --name, e.g. --name joseph")
            return 2
        try:
            r = narrators.import_take(cfg, a.lang, a.name, Path(a.import_take), text=a.text)
        except (ValueError, RuntimeError, FileNotFoundError) as e:
            print(f"FAILED: {e}")
            return 1
        for f in r["set_aside"]:
            print(f"old take set aside: {f}")
        print(f"narrator '{a.name}' for {a.lang}: {r['wav']} ({r['seconds']} s)\ntranscript ({r['txt'].name}), "
              f"check names and numbers are written as spoken:\n  {r['text']}")
        for w in r["warnings"]:
            print(f"warning: {w}")
        if not a.use:
            print(f"use it for every video, in every language: python pipeline/vc.py narrator --lang {a.lang} --use {a.name}")
        cfg = config.load()
    if a.use:
        try:
            p = narrators.set_selected(a.use, a.lang, cfg)
        except ValueError as e:
            print(f"FAILED: {e}")
            return 1
        print(f"narrator for every language: {a.use} (saved in {p.name}). Lessons voiced with another narrator are "
              "voiced again on their next build.")
        cfg = config.load()
    if a.list or not (a.use or a.import_take):
        cur = narrators.selected(cfg, a.lang)
        for n in narrators.choices(cfg, a.lang):
            print(("* " if n == cur else "  ") + n)
        if cur not in narrators.choices(cfg, a.lang):
            print(f"* {cur} (chosen, but its files are missing)")
    return 0


def _web_source(question: str):
    """`--research`: search the web and read the top pages (brain/websearch.py); None after printing why not."""
    from brain import sources, websearch
    print(f"searching the web for: {question}")
    try:
        return websearch.gather(question, config.load())
    except (sources.SourceError, websearch.SearchError) as e:
        print(f"research: {e}")
        return None


def cmd_research(a) -> int:
    """Search the web, read the top pages and show what the brain would get; --ask: a brain answers and cites."""
    from brain import llm, websearch
    src = _web_source(a.query)
    if not src:
        return 1
    print(f"\n{len(src['pages'])} pages, {len(src['text'])} characters for the brain"
          + (" (shortened)" if src["truncated"] else ""))
    if not a.ask:
        print(src["text"] if a.full else src["text"][:1500] + ("\n..." if len(src["text"]) > 1500 else ""))
        return 0
    cfg = config.load()
    if a.brain:
        cfg.setdefault("brain", {})["chain"] = [a.brain]
        for r in cfg["brain"].setdefault("roles", {}).values():
            if isinstance(r, dict):
                r["chain"] = [a.brain]
    if a.model:
        cfg["brain"].setdefault("models", {})[a.brain or "lmstudio"] = a.model
    brain = llm.Brain(cfg, "reviewer")
    res = websearch.ask(brain, a.ask, src)
    print(f"\nanswer ({brain.used}): {res['answer']}\n")
    for c in res["citations"]:
        print(f"  [{c['source']}] {'ok ' if c['found'] else 'NOT ON THE PAGE'}  {c.get('url')}\n      \"{c['quote']}\"")
    print("\ngrounded: every quote is on the page it names" if res["grounded"] else
          "\nnot grounded: at least one quote is not on the page it names")
    if a.json:
        Path(a.json).write_text(json.dumps({"query": a.query, "question": a.ask, "pages": src["pages"], **res,
                                            "brain": brain.used}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if res["grounded"] else 3


def cmd_plan(a) -> int:
    from brain import sources, writer
    source = None
    if getattr(a, "source", None):
        try:
            source = sources.load(a.source)
        except sources.SourceError as e:
            print(f"source: {e}")
            return 1
    elif getattr(a, "research", False) and a.topic:
        source = _web_source(a.topic)
        if not source:
            return 1
    if not (a.topic or source):
        print("give a topic, or --from <url|pdf>")
        return 2
    tdir = writer.plan_topic(config.load(), a.topic or "", slug=a.slug, lessons=a.lessons, audience=a.audience,
                             profiles=a.profile, note=a.note, guide=a.guide, source=source,
                             style=getattr(a, "style", None))
    print(f"\nnext: vc write {tdir.relative_to(config.ROOT)}")
    return 0


def cmd_blender(a) -> int:
    """Render a scene beat (JSON) with Blender and make a preview: the way to try a spec by hand or from any agent."""
    import subprocess
    from engines import blender_spec
    beat = json.loads(Path(a.spec).read_text(encoding="utf-8-sig"))
    if beat.get("type") not in (None, "scene"):
        print(f"{a.spec}: not a scene beat (type {beat.get('type')!r})")
        return 2
    problems = blender_spec.check(beat)
    if problems:
        print("problems:\n  " + "\n  ".join(problems))
        return 2
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = config.load()
    clip = blender_spec.render(cfg, beat, a.seconds, w, h, config.ROOT / "library", log=print)
    if not clip:
        print("not rendered (no Blender found, or the render failed: see the log above)")
        return 1
    out = Path(a.out) if a.out else Path(clip["frames"]).parent
    out.mkdir(parents=True, exist_ok=True)
    ff = config.find_tool("ffmpeg") or "ffmpeg"
    mp4, sheet = out / "preview.mp4", out / "sheet.png"
    bg = f"color=c=0x0F1726:s={w}x{h}:r={clip['fps']}"
    subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", bg, "-framerate", str(clip["fps"]),
                    "-start_number", "1", "-i", clip["frames"], "-filter_complex", "[0][1]overlay=shortest=1,format=yuv420p",
                    "-c:v", "libx264", "-crf", "20", str(mp4)], check=False)
    step = max(0.25, a.seconds / 12)
    subprocess.run([ff, "-v", "error", "-y", "-i", str(mp4), "-vf", f"fps=1/{step},scale=240:-1,tile=6x2", "-frames:v", "1",
                    str(sheet)], check=False)
    print(f"frames:  {clip['frames']}\npreview: {mp4}\nsheet:   {sheet}")
    return 0


def cmd_trellis(a) -> int:
    """Image -> GLB with TRELLIS.2 on the local ComfyUI (engines/trellis2.py); prints time and peak VRAM."""
    from engines import comfyui, trellis2
    cfg = config.load()
    base = a.url or cfg.get("engines", {}).get("thumbnails", {}).get("comfyui_url") or "http://127.0.0.1:8188"
    if a.dry_run:
        print(json.dumps(trellis2.workflow("input.png", a.res, a.texture, a.seed), indent=1))
        return 0
    try:
        from core.gpulock import gpu_lock
        with gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=print):     # waits for a build's GPU stage
            run = trellis2.generate(base, Path(a.image), config.ROOT / "library", a.res, a.texture, a.seed, log=print)
    except comfyui.ComfyError as e:
        print(f"trellis2: {e}")
        return 1
    print(json.dumps(run, indent=1))
    return 0


def cmd_code2image(a) -> int:
    """Illustrations drawn in code by an agent with Code2Image (engines/code2image.py)."""
    from engines import code2image
    cfg = config.load()
    lib = config.ROOT / "library"
    if a.action == "status":
        ok, why = code2image.skill_ready(cfg)
        print(f"code2image: {'ready' if ok else 'not ready'} ({why}); source = {code2image.settings(cfg)['source']}")
        return 0 if ok else 1
    topic = Path(a.topic).resolve()
    from core.build import load_topic
    _, lessons = load_topic(topic)
    langs = a.lang or ["en", "es"]
    jobs_dir = config.ROOT / ".zwork" / "code2image" / topic.name
    if a.action == "todo":
        scripts = [L.script(lg) for L in lessons for lg in langs if L.script_file(lg).exists()]
        todo = code2image.write_jobs(cfg, lib, scripts, jobs_dir)
        print(f"code2image: {len(todo)} drawing(s) to make; jobs in {jobs_dir / 'JOBS.md'}")
        return 0
    jobs = json.loads((jobs_dir / "jobs.json").read_text(encoding="utf-8"))
    job = next((j for j in jobs if j["key"] == a.job), None)
    if job is None:
        print(f"code2image: no job {a.job!r}; run vc code2image todo {a.topic} first")
        return 1
    got = code2image.add(cfg, lib, job["prompt"], Path(a.png), Path(a.source) if a.source else None)
    print(f"code2image: stored {got['path']}; the next build uses it")
    return 0


def cmd_image(a) -> int:
    """A picture of an idea through the local ComfyUI (engines/comfy_images.py), saved in library/images/generated."""
    from engines import comfy_images, comfyui
    cfg = config.load()
    if a.engine:
        cfg.setdefault("engines", {}).setdefault("images", {})["engine"] = a.engine
    s = comfy_images.settings(cfg)
    if a.dry_run:
        print(json.dumps({"engine": s["engine"], "url": s["comfyui_url"], "workflow": str(comfy_images.workflow_file(s)),
                          "licence": comfyui.licence_info(s["engine"], s),
                          "values": comfy_images.values(s, comfy_images.clean(a.prompt))}, indent=1))
        return 0
    try:
        from core.gpulock import gpu_lock
        got = comfy_images.generate(cfg, a.prompt, config.ROOT / "library",
                                    lambda: gpu_lock(config.ROOT / ".zwork" / "gpu.lock", log=print), log=print)
    except comfyui.ComfyError as e:
        print(f"images: {e}")
        return 1
    if not got:
        return 1
    print(got["path"])
    return 0


def cmd_guides(a) -> int:
    """List the topic guides, show one, or say which one a topic would get."""
    from brain import topic_guides
    if a.show:
        print(topic_guides.load(a.show) if topic_guides.path(a.show).exists() else f"no guide '{a.show}'")
        return 0
    if a.pick:
        print(topic_guides.pick(a.pick))
        return 0
    for g in topic_guides.list_guides():
        print(f"{g['id']:20} {g['name']}" + (f"  (audience: {g['audience']})" if g.get("audience") else ""))
    print(f"\nedit them in config/topic-guides/ or in the GUI (Topic guides); new topics pick one by their words")
    return 0


def cmd_write(a) -> int:
    from brain import writer
    rep = writer.write_topic(config.load(), Path(a.topic).resolve(), lessons=a.lesson, langs=a.lang, force=a.force)
    bad = 0
    for l in rep["lessons"]:
        if "error" in l:
            bad += 1
            print(f"FAIL {l['lesson']}: {l['error']}")
            continue
        for lang, r in l["languages"].items():
            bad += not r["ok"]
            print(f"{'OK  ' if r['ok'] else 'FAIL'} {l['lesson']} {lang}: ~{r['stats'].get('estimated_s')}s"
                  + "".join(f"\n       {e}" for e in r["errors"]))
    return 1 if bad else 0


def cmd_check(a) -> int:
    from brain import writer
    rows = writer.check_topic(config.load(), Path(a.topic).resolve())
    for r in rows:
        print(f"{'OK  ' if r['ok'] else 'FAIL'} {r['lesson']} {r['lang']}: {r['stats']['words']} words, "
              f"~{r['stats']['estimated_s']}s")
        for e in r["errors"]:
            print(f"       error: {e}")
        for w in r["warnings"]:
            print(f"       note:  {w}")
    return 0 if all(r["ok"] for r in rows) else 1


def cmd_output(a) -> int:
    """Put final videos into output/<topic>/ (core/outbox.py): a topic's delivered videos, every topic's, or one
    file from a hand-run render script (--file)."""
    from core import outbox
    cfg = config.load()
    if not outbox.settings(cfg)["enabled"]:
        print("output: turned off (output.enabled is false in the config)")
        return 0
    if a.file:
        if not a.topic:
            print("output --file needs the topic folder too: vc output topics\\<topic> --file <video.mp4>")
            return 1
        if bool(a.lesson) != bool(a.lang):
            print("output --file: give --lesson and --lang together (or neither)")
            return 1
        f = outbox.place_file(cfg, Path(a.topic), Path(a.file), lesson=a.lesson, lang=a.lang, name=a.name,
                              test=True if a.test else None, note=a.note)
        print(f"output: {f}" if f else "output: turned off")
        return 0
    tops = [Path(a.topic)] if a.topic else sorted(
        p.parents[4] for p in (config.ROOT / "topics").glob("*/lessons/*/build/*/deliver.json"))
    for t in dict.fromkeys(tops):
        r = outbox.export_topic(cfg, t, source="vc output")
        print(f"{t.name}: {len(r['exported'])} video(s) in {r['folder']}" + (" (test topic)" if r.get("test") else ""))
        for k, why in r["flagged"].items():
            print(f"  copied, do not upload yet: {k}: {why}")
        for k, why in r["skipped"].items():
            print(f"  no final video: {k}: {why}")
    return 0


def cmd_compile(a) -> int:
    """Join a topic's lessons into one long-form video with YouTube chapters."""
    from core import compile as comp
    r = comp.compile_topic(Path(a.topic), a.lang, a.orientation)
    print(f"{r['file']} ({r['seconds'] / 60:.1f} min, joined by {r['joined']})\nchapters for the description:")
    print("\n".join("  " + c for c in r["chapters"]))
    for p in r["problems"]:
        print(f"note: {p}")
    return 0


def cmd_shorts(a) -> int:
    """Cut a long video (a file, or a topic's compiled long video / one lesson's video) into vertical Shorts."""
    from core import shorts
    src = Path(a.source)
    if getattr(a, "all_lessons", False):
        if not src.is_dir():
            print("--all-lessons needs a topic folder")
            return 1
        ids = shorts.lessons_to_cut(src.resolve(), a.lang)
        if not ids:
            print("no lesson of this topic is packaged as long-form with Shorts to cut")
            return 0
        rc = 0
        for lid in ids:
            print(f"lesson {lid}:")
            rc |= cmd_shorts(argparse.Namespace(**{**vars(a), "all_lessons": False, "lesson": lid}))
        return rc
    if src.is_dir():
        media = shorts.source_of(src.resolve(), a.lang, a.lesson)
        out_dir = src.resolve() / "out" / "shorts" / (a.lesson or "long") / a.lang
    else:
        if not src.is_file():
            print(f"no such video: {src}")
            return 1
        media, out_dir = src.resolve(), src.resolve().parent / "shorts" / src.stem
    if a.out:
        out_dir = Path(a.out).resolve()
    r = shorts.make(config.load(), media, out_dir, lang=a.lang if a.lang != "auto" else None, count=a.count,
                    mode=a.mode, dry_run=a.dry_run, captions=a.captions)
    print(f"{len(r['clips'])} Short(s) from {media.name}, picked by {r['picked_by']}"
          + (" (dry run: nothing rendered)" if a.dry_run else f" -> {out_dir}"))
    for c in r["clips"]:
        print(f"  {c['start']:7.1f}-{c['end']:7.1f}s  {c['seconds']:4.0f}s  {c['score']:3d}  {c['title']}"
              + ("" if a.dry_run else f"\n      {c['file']}"))
    return 0


def cmd_eval(a) -> int:
    """Write the golden lessons (evals/golden.json) and score them, to compare prompt or model changes."""
    from brain import evalset
    r = evalset.run(config.load(), langs=a.lang, only=a.lesson)
    for row in r["rows"]:
        if "error" in row:
            print(f"FAIL {row['lesson']} {row['lang']}: {row['error']}")
            continue
        why = [f"{row['errors']} rule errors"] * (not row["rules_ok"]) + [f"{row['flags_open']} open fact flags"] * bool(row["flags_open"]) \
            + [f"missing {m}" for m in row["missing"]] + [f"says '{w}'" for w in row["wrong"]]
        print(f"{'OK  ' if row['pass'] else 'FAIL'} {row['lesson']} {row['lang']}: {row['words']} words"
              + (f" ({'; '.join(why)})" if why else ""))
    s = r["summary"]
    print(f"\npassed {s['passed']}/{s['scripts']}; fact flags before revision {s['flags_first']}, still open {s['flags_open']}")
    for c in r["changes"]:
        print(f"  vs last run: {c}")
    print(f"run kept in {r['dir']}")
    return 0 if s["passed"] == s["scripts"] else 1


def cmd_new(a) -> int:
    """plan + write + build in one go (what NEW TOPIC.bat runs)."""
    from brain import writer
    cfg = config.load()
    pick = None
    if getattr(a, "next", False):
        from brain import backlog
        pick = backlog.next_topic()
        if not pick:
            print("backlog is empty: add seeds to config/series.json")
            return 1
        a.topic = pick["question"]
        print(f"next from backlog: {pick['question']}  ({pick['pillar_name']}, score {pick['score']})")
    source = None
    if getattr(a, "source", None):
        from brain import sources
        try:
            source = sources.load(a.source)
        except sources.SourceError as e:
            print(f"source: {e}")
            return 1
        print(f"source: {source['kind']} \"{source['title']}\", {source['chars']} characters"
              + (f" (the first {len(source['text'])} are used)" if source["truncated"] else ""))
        a.topic = a.topic or source["title"]
    elif getattr(a, "research", False) and a.topic and \
            not (config.ROOT / "topics" / (a.slug or writer.slugify(a.topic)) / "plan.json").exists():
        source = _web_source(a.topic)
        if not source:
            return 1
    if not a.topic:
        print("give a topic, or --next, or --from <url|pdf>")
        return 2
    slug = a.slug or writer.slugify(a.topic)
    tdir = config.ROOT / "topics" / slug
    if not (tdir / "plan.json").exists():
        writer.plan_topic(cfg, a.topic, slug=slug, lessons=a.lessons, note=a.note or None,
                          profiles=a.profile, languages=a.lang, target_s=a.target_s,
                          preset=getattr(a, "preset", None), style=getattr(a, "style", None),
                          series=pick["pillar"] if pick else getattr(a, "series", None),
                          search_question=pick["question"] if pick else getattr(a, "search_question", None),
                          guide=getattr(a, "guide", None), source=source,
                          scene_style=getattr(a, "scene_style", None))
    if getattr(a, "review_script", False):
        tj = tdir / "topic.json"
        topic = json.loads(tj.read_text(encoding="utf-8-sig"))
        topic["script_review"] = True
        tj.write_text(json.dumps(topic, indent=2, ensure_ascii=False), encoding="utf-8")
    rep = writer.write_topic(cfg, tdir)
    for l in rep["lessons"]:
        for lang, r in l.get("languages", {}).items():
            if not r["ok"]:
                print(f"note {l['lesson']} {lang}: script still breaks {len(r['errors'])} rule(s); flagged for your spot-check")
    print()
    from brain import llm
    llm.release_lmstudio()
    if getattr(a, "scripts_only", False):             # topics scheduler: a batch of scripts, nothing rendered
        failed = [l["lesson"] for l in rep["lessons"] if "error" in l]
        rel = tdir.relative_to(config.ROOT)
        print(f"scripts only: {len(rep['lessons']) - len(failed)} of {len(rep['lessons'])} lesson(s) written in {rel}; "
              f"nothing was voiced or rendered. Build them later with: vc build {rel}")
        for f in failed:
            print(f"FAIL {f}: not written (vc write {rel} --lesson {f} tries it again)")
        return 1 if failed else 0
    return cmd_build(argparse.Namespace(topic=str(tdir), lang=None, lesson=None, stage=None, force=False, dry_run=False))


def cmd_resume(a) -> int:
    """Carry on a topic that stopped partway: keep the plan, every script and every build stage that is still up
    to date (content-hash stamps in build/<lang>/.stamps), write only the scripts that are missing, then build
    what is left. Nothing is redone unless its inputs changed."""
    from brain import writer
    cfg = config.load()
    tdir = Path(a.topic).resolve()
    if not (tdir / "plan.json").exists():
        print(f"{tdir.name}: no plan yet, nothing to resume; start it again with vc new")
        return 1
    st = writer.resume_state(tdir, lessons=a.lesson, langs=a.lang)
    print(f"resume {tdir.name}: {st['kept']} script(s) kept, {len(st['missing'])} to write"
          + "".join(f"\n  write {m}" for m in st["missing"]))
    bad = 0
    if st["missing"] and getattr(a, "dry_run", False):
        print("(dry run: no script is written)")
    elif st["missing"]:
        rep = writer.write_topic(cfg, tdir, lessons=sorted({m.split()[0] for m in st["missing"]}), langs=a.lang)
        for l in rep["lessons"]:
            if "error" in l:
                bad += 1
                print(f"FAIL {l['lesson']}: {l['error'].splitlines()[0]}")
    print()
    from brain import llm
    llm.release_lmstudio()
    code = cmd_build(argparse.Namespace(topic=str(tdir), lang=a.lang, lesson=a.lesson, stage=None, force=False,
                                        dry_run=getattr(a, "dry_run", False)))
    return code or (1 if bad else 0)


def cmd_source(a) -> int:
    """Show what `vc new --from` would read from an article, web page or PDF (title, size, the start of the text)."""
    from brain import sources
    try:
        src = sources.load(a.ref)
    except sources.SourceError as e:
        print(f"source: {e}")
        return 1
    print(f"{src['kind']}: {src['title']}\n{src['chars']} characters" +
          (f", the first {len(src['text'])} used" if src["truncated"] else "") + f"\ncredit: {sources.credit(src)}\n")
    print(src["text"] if a.full else src["text"][:1200] + ("\n..." if len(src["text"]) > 1200 else ""))
    return 0


def cmd_retake(a) -> int:
    """Voice some lines again (GUI: Details > Script and voice > Redo), then rebuild that lesson's video."""
    from core import build
    build.retake_lines(Path(a.topic), a.lesson, a.lang, a.line)
    if a.no_build:
        return 0
    return cmd_build(argparse.Namespace(topic=a.topic, lang=[a.lang], lesson=[a.lesson], stage=None, force=False, dry_run=False))


def _built_in(ldir: Path, lang: str) -> list[str]:
    """The other languages this lesson was already built in: a new voice is for them too."""
    return sorted(x.stem.split(".", 1)[1] for x in ldir.glob("script.??.json")
                  if x.stem.split(".", 1)[1] != lang and (ldir / "build" / x.stem.split(".", 1)[1]).is_dir())


def cmd_edit(a) -> int:
    """Video editor (core/editor.py): a narrator for the whole video, or redo one scene (and the other language)."""
    from core import editor
    if a.what == "voices":
        for v in editor.voices(a.lang):
            print(f"{v['name']}{'  (channel narrator)' if v['default'] else ''}")
        return 0
    if not (a.topic and a.lesson and a.lang):
        print("edit voice/redo need: topic --lesson --lang")
        return 2
    tdir = Path(a.topic)
    ldir = tdir / "lessons" / a.lesson
    if not ldir.is_dir():
        print(f"no lesson {a.lesson} in {tdir}")
        return 1
    langs = [a.lang]
    if a.what == "ask":                                  # GUI Editor tab, from the shell: a proposal, nothing changed
        tim = json.loads((ldir / "build" / a.lang / "timing.json").read_text(encoding="utf-8"))
        sids = a.segment or editor.scenes_in(tim, a.start, a.end if a.end is not None else a.start)
        try:
            p = editor.propose(config.load(), ldir, a.lang, sids, a.aspects or ["script"], a.prompt or "")
        except ValueError as e:
            print(f"ask: {e}")
            return 1
        print(json.dumps({k: p[k] for k in ("id", "note", "narrator", "scenes")}, ensure_ascii=False))
        for c in p["changes"]:
            print(f"{c['id']}: {json.dumps({k: v for k, v in c['after'].items() if c['before'].get(k) != v}, ensure_ascii=False)}"
                  + (" (re-read)" if c["reread"] else "") + (f" PROBLEMS {c['problems']}" if c["problems"] else ""))
        print(f"apply with: vc edit apply {a.topic} --lesson {a.lesson} --lang {a.lang} --proposal {p['id']}")
        return 0
    if a.what == "apply":
        try:
            r = editor.apply(ldir, a.proposal, anyway=a.anyway)
        except ValueError as e:
            print(f"apply: {e}")
            return 1
        print(f"{a.lang}: changed {', '.join(r['changed']) or 'nothing'}"
              + (f"; re-read {', '.join(r['reread'])}" if r["reread"] else "")
              + (f"; narrator {r['narrator']} for the whole video" if r["narrator"] else ""))
        if r["reread"]:
            from core import build
            build.retake_lines(tdir, a.lesson, a.lang, r["reread"])
        for other in a.also or []:
            if other == a.lang:
                continue
            for sid in r["changed"]:
                try:
                    editor.redo_in(config.load(), ldir, sid, a.lang, other)
                except (ValueError, FileNotFoundError) as e:
                    print(f"redo {other} {sid}: {e}")
                    return 1
            langs.append(other)
        if r["narrator"]:
            langs += [x for x in _built_in(ldir, a.lang) if x not in langs]
        if a.no_build or not (r["changed"] or r["reread"] or r["narrator"]):
            return 0
        return cmd_build(argparse.Namespace(topic=a.topic, lang=langs, lesson=[a.lesson], stage=None, force=False,
                                            dry_run=False))
    if a.what == "voice":
        try:
            r = editor.set_voice(ldir, a.lang, a.voice)
        except ValueError as e:
            print(f"voice: {e}")
            return 1
        print(f"narrator for this video in {', '.join(r['languages'])}: {r['voice']} (every line is voiced again)")
        langs += _built_in(ldir, a.lang)
    else:
        if not a.segment:
            print("redo needs --segment")
            return 2
        for other in a.also or []:
            if other == a.lang:
                continue
            for sid in a.segment:
                try:
                    editor.redo_in(config.load(), ldir, sid, a.lang, other)
                except (ValueError, FileNotFoundError) as e:
                    print(f"redo {other} {sid}: {e}")
                    return 1
            langs.append(other)
    if a.no_build:
        return 0
    return cmd_build(argparse.Namespace(topic=a.topic, lang=langs, lesson=[a.lesson], stage=None, force=False,
                                        dry_run=False))


def cmd_scene(a) -> int:
    """Scene board preview: one segment rendered alone (low quality, with its voice) into build/<lang>/board/."""
    from core import build
    try:
        out = build.preview_segment(Path(a.topic), a.lesson, a.lang, a.segment)
    except ValueError as e:
        print(f"scene: {e}")
        return 1
    print(out)
    return 0


def cmd_health(a) -> int:
    from core import health
    r = health.run()
    for c in r["checks"]:
        mark = "OK  " if c["ok"] else ("--  " if c["ok"] is None else "FAIL")
        print(f"{mark} {c['name']}: {c['detail']}" + (f"\n       fix: {c['fix']}" if c["fix"] and c["ok"] is not True else ""))
    print("\nready to build" if r["ok"] else "\nnot ready: " + ", ".join(r["blocking"]))
    return 0 if r["ok"] else 1


def cmd_install(a) -> int:
    from core import health, installers
    if a.list:
        for i in installers.listing():
            print(f"{i['id']:10} {i['name']} ({i['size']})")
        return 0
    ids = list(a.what or [])
    if a.missing:
        optional = {i["id"] for i in installers.listing() if not i["default"]}       # e.g. Ollama: only when named
        ids += [r["install"] for r in health.run()["checks"]
                if r.get("install") and r["install"] not in ids and r["install"] not in optional]
    if not ids:
        print("nothing to install (vc install --list shows what can be)")
        return 0
    r = installers.run(ids, dry_run=a.dry_run, log=lambda m: print(m, flush=True))
    return 1 if r["failed"] else 0
def cmd_styles(a) -> int:
    """Animation styles this PC can render, and the default (visuals/STYLE_GUIDE.md)."""
    from visuals import styles
    for c in styles.choices(config.load()):
        state = "ready" if c["ready"] else f"not ready: {c['why']}"
        print(f"{c['id']:<8}{' (default)' if c['default'] else '':<11}{c['label']}: {c['description']}\n          {state}"
              + (f"; beats not installed here: {', '.join(c['missing'])}" if c["ready"] and c["missing"] else ""))
    return 0


def cmd_visuals_report(a) -> int:
    """Per segment: the planned beat, whether it is text only, and whether the render fell back to text."""
    from visuals import visual_report as vr
    tdir = Path(a.topic)
    if not tdir.exists():
        tdir = config.ROOT / "topics" / a.topic
    reps = vr.topic_report(config.load(), tdir.resolve(), a.lesson, a.lang)
    if a.json:
        print(json.dumps(reps, indent=2, ensure_ascii=False))
    else:
        print(vr.render_text(reps) or "no lessons found")
    return 1 if any(r.get("gate") or any(x["fell_back"] for x in r.get("segments", [])) for r in reps) else 0


def cmd_backlog(a) -> int:
    from brain import backlog
    rows = backlog.build(pillar=a.pillar, refresh=a.refresh, limit=a.n)
    for i, r in enumerate(rows, 1):
        print(f"{i:2d}. {r['score']:.2f}  [{r['pillar']}]  {r['question']}")
    print(f"\n-> data/backlog.json   (vc new --next plans #1)")
    return 0


def cmd_library(a) -> int:
    from sound import sfximport, sfxlib
    if a.action == "index":
        sfxlib.build()
        return 0
    if a.action == "sources":
        print(f"sound library: {sfximport.library_root()}")
        for r in sfximport.status():
            state = f"{r['imported']} imported" if r["imported"] else ("downloaded, not imported" if r["downloaded"] else
                                                                      "not downloaded" + (" (by hand)" if r["manual"] else ""))
            print(f"  {r['source']:<26} {r['licence'][:40]:<40} {state}")
        return 0
    if a.action == "import":
        cfg = config.load()
        try:
            ff = config.ffmpeg(cfg)
        except Exception:                                                # noqa: BLE001
            ff = None
        names = list(sfximport.load_sources()["sources"]) if a.tag in (None, "all") else [a.tag]
        for n in names:                                    # one pack at a time, one file at a time (light on the PC)
            sfximport.import_source(n, ffmpeg=ff, force=a.force)
        sfximport.credits()
        sfxlib.build()
        return 0
    if a.action == "credits":
        d = sfximport.credits()
        print(f"{sfximport.library_root() / 'CREDITS.md'}: {len(d['sources'])} source(s), "
              f"{len(d['required_credits'])} needing a credit line")
        return 0
    hits = sfxlib.find(a.tag or "", kind=a.kind, max_s=None)
    for r in hits[:20]:
        print(f"{r['path']}  [{', '.join(r['tags'][:6])}]  {r.get('seconds')}s  {r['licence']}")
    print(f"{len(hits)} match(es) for '{a.tag}'")
    return 0


def cmd_sfx(a) -> int:
    """Make a few takes of one tag with the enabled generator (Stable Audio 3, else the fallback) and print
    where they are: for the quality check on a new PC and for trying new prompts. Same files the build uses."""
    cfg = config.load()
    if a.prompt:
        g = cfg.setdefault("engines", {}).setdefault("fx", {}).setdefault("generate", {})
        for name in [g.get("default"), g.get("fallback")]:
            if isinstance(g.get(name), dict):
                g[name] = {**g[name], "prompts": {**(g[name].get("prompts") or {}), a.tag: [a.prompt]}}
    c = build.Ctx(cfg, Path("."), {}, [])
    if not build.Sfx._generators(c):
        print("no sound-effect generator is enabled (engines.fx.generate); see pipeline/sound/SFX_GUIDE.md")
        return 1
    got = build.Sfx().generate_takes(c, {a.tag: a.takes}, print, salt=a.salt)
    paths = got.get(a.tag, [])
    for p in paths:
        side = json.loads(Path(p + ".licence.json").read_text(encoding="utf-8"))
        print(f"{p}  seed {side.get('seed')}  {side.get('engine')}  \"{side.get('prompt')}\"")
    print(json.dumps({"ok": bool(paths), "tag": a.tag, "takes": paths}))
    return 0 if paths else 1


def cmd_batch(a) -> int:
    from core import batch
    if a.action == "add":
        new = batch.add(a.topic, lessons=a.lessons, nxt=a.next or 0, note=a.note)
        return 0 if new else 1
    if a.action == "list":
        for i, it in enumerate(batch.load(), 1):
            print(f"{i:2d}. {it['status']:8s} {it['topic']}  ({it.get('lessons')} lessons{', ' + str(it['minutes']) + ' min' if it.get('minutes') else ''})")
        return 0
    if a.action == "remove":
        q = batch.load()
        n = int(a.topic) - 1
        if 0 <= n < len(q) and (q[n]["status"] != "running" or not batch.run_active()):
            print("removed:", q.pop(n)["topic"])
            batch.save(q)
            return 0
        print("no such queued item")
        return 1
    try:
        res = batch.run(max_hours=a.max_hours, stop_at=a.stop_at)
    except batch.AlreadyRunning as e:
        print(f"batch: {e}; not starting a second run")
        return 1
    print(json.dumps(res))
    return 0 if not res.get("failed") else 1


def cmd_metrics(a) -> int:
    from core import batch
    print(json.dumps(batch.metrics(a.days), indent=1))
    return 0


def cmd_analytics(a) -> int:
    from core import analytics
    if a.action == "auth":
        from engines import yt_analytics
        yt_analytics.creds(interactive=True)
        print("signed in; YouTube Analytics will be included in `vc analytics pull`")
        return 0
    if a.action == "pull":
        analytics.pull(days=a.days)
        return 0
    if a.action == "snapshot":
        analytics.snapshot()
        return 0
    if a.action == "report":
        r = analytics.report()
        print(json.dumps({k: r[k] for k in ("week", "videos", "pillars")}, indent=1))
        return 0
    r = analytics.latest_report()
    print(json.dumps(r, indent=1, ensure_ascii=False) if r else "no report yet: vc analytics pull, then vc analytics report")
    return 0


def cmd_inbox(a) -> int:
    from publish import inbox
    if a.action == "fetch":
        inbox.fetch()
    elif a.action == "send":
        inbox.send()
    else:
        for it in inbox.load()["items"]:
            if it["status"] in ("drafted", "needs you", "approved"):
                print(f"[{it['status']}] {it['author']} on {it['video_title']}: {it['text'][:80]}\n   -> {it.get('draft') or it.get('why')}")
    return 0


def cmd_publish(a) -> int:
    from publish import postiz
    return postiz.main((["--integrations"] if a.integrations else []) + (["--dry-run"] if a.dry_run else []) +
                       (["--clear-pending"] if a.clear_pending else []))


def cmd_owner(a) -> int:
    """The owner's own part in a lesson (core/owner_input.py): record it, or show what is there."""
    from core import owner_input
    ldir = _lesson_dir(Path(a.topic), a.lesson)
    if ldir is None:
        return 2
    if a.text:
        try:
            e = owner_input.add(ldir, a.kind, a.text, lang=a.lang, segment=a.segment, by="owner (cli)")
        except (ValueError, FileNotFoundError) as ex:
            print(f"FAILED: {ex}")
            return 1
        print(f"recorded {e['kind']} for {ldir.name}: {e['text']}")
        if e["kind"] in owner_input.FOR_WRITER and (ldir / "script.en.json").exists():
            print("the script is already written: rewrite it (vc write ... --force) or work the line in with vc edit ask")
    st = owner_input.status(ldir)
    print(st["summary"])
    return 0 if st["ok"] else 1


def cmd_similar(a) -> int:
    """Each lesson's summary in a plan against the last 20 published and the lessons before it (brain/similarity.py)."""
    from brain import similarity
    plan = json.loads((Path(a.topic) / "plan.json").read_text(encoding="utf-8-sig"))
    lessons = plan.get("lessons", [])
    hits = similarity.check_plan(lessons, similarity.load(config.ROOT), a.window, a.threshold)
    for i, lesson in enumerate(lessons):
        mark = "  REPEAT?" if i in hits else ""
        print(f"{lesson.get('id')}: {similarity.summary_of(lesson)}{mark}")
        for h in hits.get(i, []):
            print(f"    {h['score']:.2f} {h['topic']}/{h['lesson']}: {h['summary']}")
    return 1 if hits else 0


def _lesson_dir(topic: Path, lesson: str) -> Path | None:
    """topics/<t>/lessons/<id>, where lesson is the full id or its number prefix ("01")."""
    root = topic / "lessons"
    hits = [d for d in sorted(root.iterdir()) if d.is_dir() and (d.name == lesson or d.name.startswith(f"{lesson}-"))] \
        if root.is_dir() else []
    if len(hits) != 1:
        print(f"no single lesson '{lesson}' in {root}" + (f": {', '.join(h.name for h in hits)}" if hits else ""))
        return None
    return hits[0]


def cmd_thumbs(a) -> int:
    from publish import thumbs
    if a.pick and not a.topic:
        print("thumbnails: --pick needs --topic")
        return 2
    return thumbs.run(a.topic, a.force, a.engine, choose=a.pick)


def cmd_review(a) -> int:
    """Scored review loop (pipeline/review/REVIEW_GUIDE.md)."""
    from review import loop, rubric
    rv = config.load().get("review", {})
    if a.action == "prepare":
        cfg = config.load()
        res = loop.prepare(config.ffmpeg(cfg), Path(a.path), Path(a.out) if a.out else None,
                           Path(a.visuals_log) if a.visuals_log else None,
                           {"first_frame_min_content": cfg.get("hooks", {}).get("first_frame_min_content", 0.05), **rv})
    else:
        if not a.scores:
            print("vc review score <review dir> <scores.json>")
            return 2
        rubric.PASS_SCORE = int(rv.get("pass_score", rubric.PASS_SCORE))
        res = loop.score(Path(a.path), json.loads(Path(a.scores).read_text(encoding="utf-8-sig")), a.reviewer,
                         int(rv.get("max_rounds", rubric.MAX_ROUNDS)))
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if a.action == "prepare" or res.get("passed") else 1


def cmd_facts(a) -> int:
    """Fact list gate for one lesson (pipeline/brain/FACTLIST_GUIDE.md)."""
    from brain import factlist
    d = Path(a.lesson)
    if a.draft:
        script = json.loads((d / f"script.{a.lang}.json").read_text(encoding="utf-8-sig"))
        out = d / "factlist.json"
        if out.exists():
            print(f"{out} already exists; not overwritten. Draft printed below.")
            print(json.dumps(factlist.draft(script, a.lang), indent=1, ensure_ascii=False))
            return 0
        out.write_text(json.dumps(factlist.draft(script, a.lang), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out}: fill source, quote and read_on for each fact, then run vc facts {d} --lang {a.lang}")
        return 0
    res = factlist.gate(d, a.lang)
    for e in res["errors"]:
        print(f"error: {e}")
    print(f"{'OK' if res['ok'] else 'FAIL'}: {len(res['used'])} facts used" +
          (f"; sources in {d / f'sources.{a.lang}.md'}" if res["has_factlist"] else "; no factlist.json (vc facts --draft)"))
    return 0 if res["ok"] else 1


def cmd_words(a) -> int:
    """Word timeline of a built lesson and the time of every on_word cue (core/wordline.py)."""
    from core import wordline
    d = Path(a.lesson)
    b = d / "build" / a.lang
    script = json.loads((d / f"script.{a.lang}.json").read_text(encoding="utf-8-sig"))
    errs = wordline.check_script(script)
    timing_f = b / "timing.json"
    if not timing_f.exists():
        for e in errs:
            print(f"error: {e}")
        print("no timing.json yet: build the voice, pace and timing stages first")
        return 1 if errs else 0
    timing = json.loads(timing_f.read_text(encoding="utf-8"))
    wavs = {s["id"]: b / "voice" / f"{s['id']}.wav" for s in script["segments"]}     # the paced takes
    tl = wordline.ensure(b, script, timing, wavs, a.lang, use_asr=not a.no_asr)
    e2, placed = wordline.check_built(script, tl)
    for c in placed:
        print(f"{c['segment']} {c['kind']:6s} '{c['word']}' at {c['at_s']:.2f} s ({'/'.join(c['sources'])})")
    for e in errs + e2:
        print(f"error: {e}")
    print(f"words.json: {len(tl['words'])} words ({tl['engine']}) in {b / 'words.json'}")
    return 0 if not (errs or e2) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vc", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--local", action="store_true",
                    help="only models on this PC: the brain is LM Studio (Bionic) then Ollama, pictures use local "
                         "ComfyUI (sets VC_LOCAL_ONLY=1 for every step)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build a topic")
    b.add_argument("topic")
    b.add_argument("--lang", nargs="+")
    b.add_argument("--lesson", nargs="+")
    b.add_argument("--stage", nargs="+", choices=build.STAGES)
    b.add_argument("--force", action="store_true")
    b.add_argument("--dry-run", action="store_true")
    rs = sub.add_parser("resume", help="carry on a topic that stopped: write missing scripts, build only what is left")
    rs.add_argument("topic")
    rs.add_argument("--lang", nargs="+")
    rs.add_argument("--lesson", nargs="+")
    rs.add_argument("--dry-run", action="store_true")
    sm = sub.add_parser("similar", help="does a lesson repeat one already published? (summary vs the last 20)")
    sm.add_argument("topic")
    sm.add_argument("--window", type=int, default=20)
    sm.add_argument("--threshold", type=float, default=0.6)
    ow = sub.add_parser("owner", help="record your own line, opinion, example or rewrite for a lesson (needed to publish)")
    ow.add_argument("topic")
    ow.add_argument("--lesson", required=True, help="lesson id or its number, e.g. 01")
    ow.add_argument("--kind", default="line", choices=["line", "opinion", "example", "rewrite", "approval"])
    ow.add_argument("--text", help="what you add, in your own words; leave out to see what is recorded")
    ow.add_argument("--lang", help="the language it is written in (en, es)")
    ow.add_argument("--segment", help="the scene it belongs to, e.g. s04")
    n = sub.add_parser("narrator", help="choose the channel narrator for a language")
    n.add_argument("--lang")
    n.add_argument("--candidates", type=int, default=5)
    n.add_argument("--text")
    n.add_argument("--pick", type=int)
    n.add_argument("--list", action="store_true", help="narrators ready for --lang (* = the one in use)")
    n.add_argument("--use", metavar="NAME", help="use this narrator for every video in every language (anchor = the channel voice of --lang)")
    n.add_argument("--import", dest="import_take", metavar="TAKE.wav", help="make a narrator from a recorded take")
    n.add_argument("--name", help="with --import: the narrator's name, e.g. joseph")
    n.add_argument("--samples", action="store_true", help="make the 10 s es/en sample of every voice (GUI Settings plays them)")
    n.add_argument("--force", action="store_true", help="with --samples: make them all again")
    n.add_argument("--approve", metavar="NAME", help="OWNER ONLY, after the listen test: this cloned voice reads every video "
                                                    "in --langs (default: every language)")
    n.add_argument("--revoke", action="store_true", help="back to the generated channel anchor (undo --approve)")
    n.add_argument("--langs", nargs="+", help="with --approve/--revoke: the languages (default: every language)")
    p = sub.add_parser("plan", help="split a topic into lessons (brain)")
    p.add_argument("topic", nargs="?", help='the topic in words, e.g. "How vaccines train the immune system"')
    p.add_argument("--from", dest="source", metavar="URL_OR_FILE", help="plan from an article: web address, PDF, .txt/.md")
    p.add_argument("--research", action="store_true",
                   help="search the web for the topic and plan from the top pages (brain/websearch.py)")
    p.add_argument("--slug")
    p.add_argument("--lessons", type=int)
    p.add_argument("--audience")
    p.add_argument("--profile", nargs="+", help="platform profiles, default from config")
    p.add_argument("--note", help="your own angle or insight for this topic")
    p.add_argument("--guide", help="topic guide id from config/topic-guides (default: picked from the topic's words)")
    p.add_argument("--style", help="animation style: 3d (default), 2d, manim, or one from engines.visuals.styles")
    w = sub.add_parser("write", help="write, check and fact-check every lesson script (brain)")
    w.add_argument("topic")
    w.add_argument("--lesson", nargs="+")
    w.add_argument("--lang", nargs="+")
    w.add_argument("--force", action="store_true")
    nw = sub.add_parser("new", help="plan + write + build a topic in one go")
    nw.add_argument("topic", nargs="?", help="topic text; leave out with --next")
    nw.add_argument("--next", action="store_true", help="plan the best candidate from vc backlog")
    nw.add_argument("--from", dest="source", metavar="URL_OR_FILE",
                    help="make the topic from an article: a web address, a PDF, or a .txt/.md file (topic text optional)")
    nw.add_argument("--research", action="store_true",
                    help="search the web for the topic and teach from the top pages, credited (brain/websearch.py)")
    nw.add_argument("--series", help="pillar id from config/series.json")
    nw.add_argument("--search-question", help="the search question this topic answers")
    nw.add_argument("--slug")
    nw.add_argument("--lessons", type=int, default=3)
    nw.add_argument("--note")
    nw.add_argument("--lang", nargs="+", help="languages for this topic (default: config)")
    nw.add_argument("--profile", nargs="+", help="platform profiles (default: config)")
    nw.add_argument("--target-s", type=int, help="target seconds per lesson, kept inside the platforms' window")
    nw.add_argument("--preset", help="length preset id from formats.gui_duration_presets (short, hook, micro, long); "
                                     "the preset sets the length and drops platforms that can't take it")
    nw.add_argument("--guide", help="topic guide id from config/topic-guides (default: picked from the topic's words)")
    nw.add_argument("--scene-style", choices=["2d", "2.5d", "3d"],
                    help="the look of Blender scene beats that don't name one (default: 2d)")
    nw.add_argument("--scripts-only", action="store_true",
                    help="plan and write the scripts, then stop: nothing is voiced or rendered (topics scheduler)")
    nw.add_argument("--review-script", action="store_true",
                    help="stop after writing: voice and render a lesson only once you approved its script in the GUI")
    bl = sub.add_parser("blender", help="render a scene beat (JSON file) with Blender and make a preview video")
    bl.add_argument("spec", help='a scene beat: {"type":"scene","style":"2d|2.5d|3d","items":[...]}')
    bl.add_argument("--seconds", type=float, default=5.0)
    bl.add_argument("--size", default="1080x1080", help="WxH in pixels (default 1080x1080)")
    bl.add_argument("--out", help="folder for preview.mp4 and sheet.png (default: next to the frames)")
    rq = sub.add_parser("research", help="search the web and read the top pages; --ask: a brain answers and cites them")
    rq.add_argument("query")
    rq.add_argument("--ask", help="a question a brain answers from the pages, with quotes checked against them")
    rq.add_argument("--brain", help="brain backend for --ask (e.g. lmstudio, ollama, claude-cli); default: config chain")
    rq.add_argument("--model", help="model for that backend (e.g. an LM Studio model key)")
    rq.add_argument("--full", action="store_true", help="print all the text the brain would see")
    rq.add_argument("--json", help="write the answer, citations and pages to this file")
    so = sub.add_parser("source", help="show what vc new --from would read from a web page, PDF or text file")
    so.add_argument("ref", help="web address or file")
    so.add_argument("--full", action="store_true", help="print all the text the brain would see")
    scn = sub.add_parser("scene", help="preview one segment of a lesson alone (scene board), quick and low quality")
    scn.add_argument("topic")
    scn.add_argument("--lesson", required=True)
    scn.add_argument("--lang", required=True)
    scn.add_argument("--segment", required=True, help="segment id, e.g. s03")
    im = sub.add_parser("image", help="draw a scene picture of an idea with the local ComfyUI image model")
    im.add_argument("prompt", help="what the picture shows, in plain words")
    im.add_argument("--engine", help="engine from engines.thumbnails.workflows (default: engines.images.engine)")
    im.add_argument("--dry-run", action="store_true", help="show the engine, workflow, licence and values; draw nothing")
    c2 = sub.add_parser("code2image", help="illustrations drawn in code by an agent with Code2Image: status, todo, add")
    c2.add_argument("action", choices=["status", "todo", "add"])
    c2.add_argument("topic", nargs="?", default="")
    c2.add_argument("--lang", nargs="+")
    c2.add_argument("--job", help="add: the job id from jobs.json")
    c2.add_argument("--png", help="add: the finished drawing")
    c2.add_argument("--source", help="add: folder with the drawing code, kept next to the picture")
    tr = sub.add_parser("trellis", help="image -> textured 3D model (GLB) with TRELLIS.2 on the local ComfyUI")
    tr.add_argument("image")
    tr.add_argument("--res", type=int, default=512, choices=[512, 1024, 1536],
                    help="512 = least VRAM (8 GB cards); 1024/1536 add the upsample stage")
    tr.add_argument("--texture", default="vertex", choices=["vertex", "baked"])
    tr.add_argument("--seed", type=int, default=42)
    tr.add_argument("--url", help="ComfyUI address (default: engines.thumbnails.comfyui_url)")
    tr.add_argument("--dry-run", action="store_true", help="print the ComfyUI workflow, run nothing")
    gd = sub.add_parser("guides", help="list the topic guides (config/topic-guides), show one, or pick one for a topic")
    gd.add_argument("--show", metavar="ID")
    gd.add_argument("--pick", metavar="TOPIC")
    rt = sub.add_parser("retake", help="voice some lines of a lesson again with a new seed (old takes kept)")
    rt.add_argument("topic")
    rt.add_argument("--lesson", required=True)
    rt.add_argument("--lang", required=True)
    rt.add_argument("--line", nargs="+", required=True, help="segment ids, e.g. s02")
    rt.add_argument("--no-build", action="store_true", help="only the new takes; skip rebuilding the video")
    ed = sub.add_parser("edit", help="video editor: narrator for the whole video, or redo one scene (core/editor.py)")
    ed.add_argument("what", choices=["voices", "voice", "redo", "ask", "apply"])
    ed.add_argument("topic", nargs="?")
    ed.add_argument("--lesson")
    ed.add_argument("--lang", required=True)
    ed.add_argument("--voice", help="voice: a name from vc edit voices, or anchor for the channel narrator")
    ed.add_argument("--segment", nargs="+", help="redo: the scene id, e.g. s03 (edit its line or beat first); ask: the scenes")
    ed.add_argument("--start", type=float, default=0.0, help="ask: selection start in seconds (instead of --segment)")
    ed.add_argument("--end", type=float, help="ask: selection end in seconds")
    ed.add_argument("--aspects", nargs="+", choices=["script", "voice", "animation", "effects"], help="ask: what may change")
    ed.add_argument("--prompt", help="ask: the change, in words")
    ed.add_argument("--proposal", help="apply: the proposal id from ask (lessons/<l>/edits/<id>.json)")
    ed.add_argument("--anyway", action="store_true", help="apply: even if a new beat would show as text")
    ed.add_argument("--also", nargs="+", help="redo: rewrite the same scene in these languages too, e.g. es")
    ed.add_argument("--no-build", action="store_true", help="change the scripts or voice only; build later")
    sub.add_parser("health", help="check ffmpeg, GPU, Drama 3, the brain, ComfyUI... before a run")
    p = sub.add_parser("install", help="install a missing tool or model (ffmpeg, latex, drama3, whisper, acestep...)")
    p.add_argument("what", nargs="*", help="ids from vc install --list")
    p.add_argument("--missing", action="store_true", help="everything the health check finds missing")
    p.add_argument("--list", action="store_true")
    p.add_argument("--dry-run", action="store_true", help="print the commands, install nothing")
    nw.add_argument("--style", help="animation style: 3d (default), 2d, manim, or one from engines.visuals.styles")
    sub.add_parser("styles", help="list animation styles and which ones this PC can render")
    vrp = sub.add_parser("visuals-report", help="why a video shows text: planned beats, text-only beats, render fallbacks")
    vrp.add_argument("topic", help="topic folder or slug")
    vrp.add_argument("--lesson", help="part of a lesson id")
    vrp.add_argument("--lang", nargs="+")
    vrp.add_argument("--json", action="store_true")
    lb = sub.add_parser("library", help="index or search library/ (sound effects, music, impulse responses)")
    lb.add_argument("action", choices=["index", "find", "sources", "import", "credits"],
                    help="index | find <tag> | sources (free packs and their state) | import <source>|all | credits")
    lb.add_argument("tag", nargs="?", help="find: the tag; import: a source name or all")
    lb.add_argument("--force", action="store_true", help="import: normalise files again even if already there")
    lb.add_argument("--kind", default="sfx")
    sx = sub.add_parser("sfx", help="try the sound-effect generator: a few takes of one tag (pipeline/sound/SFX_GUIDE.md)")
    sx.add_argument("tag", help="whoosh, rise, click, pop, impact, chime or any tag with a prompt")
    sx.add_argument("--takes", type=int, default=4)
    sx.add_argument("--prompt", help="try this prompt instead of the one in config/pipeline.json")
    sx.add_argument("--salt", default="sfx-try", help="another word gives other seeds (each lesson uses its id)")
    ib = sub.add_parser("inbox", help="YouTube comments with drafted replies; posts only what you approved (M8)")
    ib.add_argument("action", choices=["fetch", "list", "send"])
    an = sub.add_parser("analytics", help="stats from Postiz/YouTube, weekly report, planner weights (M9)")
    an.add_argument("action", choices=["pull", "report", "show", "auth", "snapshot"])
    an.add_argument("--days", type=int, default=30)
    ba = sub.add_parser("batch", help="queue topics and run them unattended (M7)")
    ba.add_argument("action", choices=["add", "list", "remove", "run"])
    ba.add_argument("topic", nargs="?", help="topic text (add) or item number (remove)")
    ba.add_argument("--next", type=int, help="add the N best backlog ideas")
    ba.add_argument("--lessons", type=int, default=3)
    ba.add_argument("--note")
    ba.add_argument("--max-hours", type=float, default=8.0)
    ba.add_argument("--stop-at", help="HH:MM local time to stop starting new topics")
    me = sub.add_parser("metrics", help="throughput, stage times and Claude usage (M7)")
    me.add_argument("--days", type=int, default=7)
    bl = sub.add_parser("backlog", help="score topic candidates from config/series.json + search demand")
    bl.add_argument("--pillar")
    bl.add_argument("--refresh", action="store_true")
    bl.add_argument("-n", type=int, default=20)
    pb = sub.add_parser("publish", help="schedule approved videos in Postiz (pipeline/publish/postiz.py)")
    pb.add_argument("--integrations", action="store_true", help="list the channels connected in Postiz")
    pb.add_argument("--dry-run", action="store_true")
    pb.add_argument("--clear-pending", action="store_true",
                    help="after checking the Postiz calendar: let posts with an unknown outcome be sent again")
    th = sub.add_parser("thumbs", help="make thumbnails with local ComfyUI (pipeline/publish/thumbs.py)")
    th.add_argument("--pick", type=int, help="use variant N of --topic (1-3) as the thumbnail; draws nothing")
    th.add_argument("--topic")
    th.add_argument("--force", action="store_true")
    th.add_argument("--engine", choices=["ming-image-0.2", "minimax-h3-image"])
    ou = sub.add_parser("output", help="put final videos into output/<topic>/ (every export lands there)")
    ou.add_argument("topic", nargs="?", help="topic folder (default: every topic with a delivered video)")
    ou.add_argument("--file", help="a video made by a hand-run or one-off render script, to place in the topic's folder")
    ou.add_argument("--lesson", help="with --file: the lesson it is the final video of (named <lesson>-<lang>.mp4)")
    ou.add_argument("--lang", help="with --file and --lesson: its language")
    ou.add_argument("--name", help="with --file: file name in output/<topic>/ (default: its own; -h.mp4 = 16:9 copy)")
    ou.add_argument("--test", action="store_true", help="with --file: mark it a test render in READY.md")
    ou.add_argument("--note", help="with --file: a note for READY.md")
    co = sub.add_parser("compile", help="join a topic's lessons into one long-form video with chapters")
    co.add_argument("topic")
    co.add_argument("--lang", default="en")
    co.add_argument("--orientation", choices=["horizontal", "vertical"], default="horizontal")
    sh = sub.add_parser("shorts", help="cut a long video into vertical Shorts (word captions, brand watermark)")
    sh.add_argument("source", help="a video file, or a topic folder (its compiled long video, or --lesson's video)")
    sh.add_argument("--lang", default="en", help="spoken language (auto = detect)")
    sh.add_argument("--lesson", help="with a topic: cut this lesson's video instead of the long one")
    sh.add_argument("--all-lessons", action="store_true",
                    help="with a topic: cut every lesson packaged as long-form (shorts.from_long)")
    sh.add_argument("--count", type=int, help="how many Shorts (default: shorts.count in the config)")
    sh.add_argument("--mode", choices=["fit", "crop"], help="fit: whole frame over a blurred fill; crop: the centre")
    sh.add_argument("--out", help="folder for the clips (default: next to the video, or the topic's out/shorts)")
    sh.add_argument("--captions", choices=["auto", "on", "off"],
                    help="word captions (auto: only when the source is horizontal; a vertical one has its own)")
    sh.add_argument("--dry-run", action="store_true", help="transcribe and pick only; render nothing")
    ev = sub.add_parser("eval", help="write the golden lessons and score them (uses Claude; compare prompt changes)")
    ev.add_argument("--lang", nargs="+")
    ev.add_argument("--lesson", nargs="+", help="golden lesson ids, e.g. g01-octave")
    c = sub.add_parser("check", help="run the script rules on every lesson")
    c.add_argument("topic")
    rv = sub.add_parser("review", help="scored review loop: sheets + checks, then record scores (review/REVIEW_GUIDE.md)")
    rv.add_argument("action", choices=["prepare", "score"])
    rv.add_argument("path", help="prepare: the video (master.mp4); score: its review folder")
    rv.add_argument("scores", nargs="?", help="score: the reviewer's JSON score card")
    rv.add_argument("--out")
    rv.add_argument("--visuals-log")
    rv.add_argument("--reviewer", default="")
    fc = sub.add_parser("facts", help="fact list gate for one lesson (brain/FACTLIST_GUIDE.md)")
    fc.add_argument("lesson", help="the lesson folder (topics/<topic>/lessons/<id>)")
    fc.add_argument("--lang", default="en")
    fc.add_argument("--draft", action="store_true", help="write factlist.json with every number to source")
    wd = sub.add_parser("words", help="word timeline and on_word cue times of a built lesson")
    wd.add_argument("lesson")
    wd.add_argument("--lang", default="en")
    wd.add_argument("--no-asr", action="store_true", help="place words by line length only")
    a = ap.parse_args(argv)
    if a.local:
        os.environ["VC_LOCAL_ONLY"] = "1"
    return {"build": cmd_build, "narrator": cmd_narrator, "plan": cmd_plan,
            "write": cmd_write, "check": cmd_check, "eval": cmd_eval, "compile": cmd_compile, "output": cmd_output, "shorts": cmd_shorts, "new": cmd_new, "resume": cmd_resume, "guides": cmd_guides, "blender": cmd_blender, "trellis": cmd_trellis, "image": cmd_image, "code2image": cmd_code2image, "scene": cmd_scene, "edit": cmd_edit, "source": cmd_source, "research": cmd_research, "backlog": cmd_backlog, "batch": cmd_batch, "metrics": cmd_metrics, "analytics": cmd_analytics, "inbox": cmd_inbox, "library": cmd_library, "sfx": cmd_sfx, "publish": cmd_publish, "thumbs": cmd_thumbs, "owner": cmd_owner, "similar": cmd_similar,
            "retake": cmd_retake, "health": cmd_health, "install": cmd_install,
            "review": cmd_review, "facts": cmd_facts, "words": cmd_words, "styles": cmd_styles,
            "visuals-report": cmd_visuals_report}[a.cmd](a)


def utf8_out() -> None:
    """Logs go to a file when vc is redirected; Windows then picks cp1252 and a QA note with "→" stopped a build."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    utf8_out()
    sys.exit(main())
