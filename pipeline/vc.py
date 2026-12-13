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

Exit codes: 0 ok · 1 a lesson failed · 2 usage.
"""

from __future__ import annotations

import argparse
import json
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
    cfg = config.load()
    d = cfg["engines"]["voice"]["drama3"]
    anchor = build._anchor(build.Ctx(cfg, Path("."), {}, [a.lang]), a.lang)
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


def cmd_plan(a) -> int:
    from brain import writer
    tdir = writer.plan_topic(config.load(), a.topic, slug=a.slug, lessons=a.lessons, audience=a.audience,
                             profiles=a.profile, note=a.note, guide=a.guide)
    print(f"\nnext: vc write {tdir.relative_to(config.ROOT)}")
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


def cmd_compile(a) -> int:
    """Join a topic's lessons into one long-form video with YouTube chapters."""
    from core import compile as comp
    r = comp.compile_topic(Path(a.topic), a.lang, a.orientation)
    print(f"{r['file']} ({r['seconds'] / 60:.1f} min, joined by {r['joined']})\nchapters for the description:")
    print("\n".join("  " + c for c in r["chapters"]))
    for p in r["problems"]:
        print(f"note: {p}")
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
    if not a.topic:
        print("give a topic, or --next")
        return 2
    slug = a.slug or writer.slugify(a.topic)
    tdir = config.ROOT / "topics" / slug
    if not (tdir / "plan.json").exists():
        writer.plan_topic(cfg, a.topic, slug=slug, lessons=a.lessons, note=a.note or None,
                          profiles=a.profile, languages=a.lang, target_s=a.target_s,
                          preset=getattr(a, "preset", None),
                          series=pick["pillar"] if pick else getattr(a, "series", None),
                          search_question=pick["question"] if pick else getattr(a, "search_question", None),
                          guide=getattr(a, "guide", None))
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
    return cmd_build(argparse.Namespace(topic=str(tdir), lang=None, lesson=None, stage=None, force=False, dry_run=False))


def cmd_retake(a) -> int:
    """Voice some lines again (GUI: Details > Script and voice > Redo), then rebuild that lesson's video."""
    from core import build
    build.retake_lines(Path(a.topic), a.lesson, a.lang, a.line)
    if a.no_build:
        return 0
    return cmd_build(argparse.Namespace(topic=a.topic, lang=[a.lang], lesson=[a.lesson], stage=None, force=False, dry_run=False))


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


def cmd_backlog(a) -> int:
    from brain import backlog
    rows = backlog.build(pillar=a.pillar, refresh=a.refresh, limit=a.n)
    for i, r in enumerate(rows, 1):
        print(f"{i:2d}. {r['score']:.2f}  [{r['pillar']}]  {r['question']}")
    print(f"\n-> data/backlog.json   (vc new --next plans #1)")
    return 0


def cmd_library(a) -> int:
    from sound import sfxlib
    if a.action == "index":
        sfxlib.build()
        return 0
    hits = sfxlib.find(a.tag or "", kind=a.kind, max_s=None)
    for r in hits[:20]:
        print(f"{r['path']}  [{', '.join(r['tags'][:6])}]  {r.get('seconds')}s  {r['licence']}")
    print(f"{len(hits)} match(es) for '{a.tag}'")
    return 0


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
    return postiz.main((["--integrations"] if a.integrations else []) + (["--dry-run"] if a.dry_run else []))


def cmd_thumbs(a) -> int:
    from publish import thumbs
    return thumbs.run(a.topic, a.force, a.engine)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vc", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build a topic")
    b.add_argument("topic")
    b.add_argument("--lang", nargs="+")
    b.add_argument("--lesson", nargs="+")
    b.add_argument("--stage", nargs="+", choices=build.STAGES)
    b.add_argument("--force", action="store_true")
    b.add_argument("--dry-run", action="store_true")
    n = sub.add_parser("narrator", help="choose the channel narrator for a language")
    n.add_argument("--lang", required=True)
    n.add_argument("--candidates", type=int, default=5)
    n.add_argument("--text")
    n.add_argument("--pick", type=int)
    p = sub.add_parser("plan", help="split a topic into lessons (brain)")
    p.add_argument("topic", help='the topic in words, e.g. "How vaccines train the immune system"')
    p.add_argument("--slug")
    p.add_argument("--lessons", type=int)
    p.add_argument("--audience")
    p.add_argument("--profile", nargs="+", help="platform profiles, default from config")
    p.add_argument("--note", help="your own angle or insight for this topic")
    p.add_argument("--guide", help="topic guide id from config/topic-guides (default: picked from the topic's words)")
    w = sub.add_parser("write", help="write, check and fact-check every lesson script (brain)")
    w.add_argument("topic")
    w.add_argument("--lesson", nargs="+")
    w.add_argument("--lang", nargs="+")
    w.add_argument("--force", action="store_true")
    nw = sub.add_parser("new", help="plan + write + build a topic in one go")
    nw.add_argument("topic", nargs="?", help="topic text; leave out with --next")
    nw.add_argument("--next", action="store_true", help="plan the best candidate from vc backlog")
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
    nw.add_argument("--review-script", action="store_true",
                    help="stop after writing: voice and render a lesson only once you approved its script in the GUI")
    gd = sub.add_parser("guides", help="list the topic guides (config/topic-guides), show one, or pick one for a topic")
    gd.add_argument("--show", metavar="ID")
    gd.add_argument("--pick", metavar="TOPIC")
    rt = sub.add_parser("retake", help="voice some lines of a lesson again with a new seed (old takes kept)")
    rt.add_argument("topic")
    rt.add_argument("--lesson", required=True)
    rt.add_argument("--lang", required=True)
    rt.add_argument("--line", nargs="+", required=True, help="segment ids, e.g. s02")
    rt.add_argument("--no-build", action="store_true", help="only the new takes; skip rebuilding the video")
    sub.add_parser("health", help="check ffmpeg, GPU, Drama 3, the brain, ComfyUI... before a run")
    p = sub.add_parser("install", help="install a missing tool or model (ffmpeg, latex, drama3, whisper, acestep...)")
    p.add_argument("what", nargs="*", help="ids from vc install --list")
    p.add_argument("--missing", action="store_true", help="everything the health check finds missing")
    p.add_argument("--list", action="store_true")
    p.add_argument("--dry-run", action="store_true", help="print the commands, install nothing")
    lb = sub.add_parser("library", help="index or search library/ (sound effects, music, impulse responses)")
    lb.add_argument("action", choices=["index", "find"])
    lb.add_argument("tag", nargs="?")
    lb.add_argument("--kind", default="sfx")
    ib = sub.add_parser("inbox", help="YouTube comments with drafted replies; posts only what you approved (M8)")
    ib.add_argument("action", choices=["fetch", "list", "send"])
    an = sub.add_parser("analytics", help="stats from Postiz/YouTube, weekly report, planner weights (M9)")
    an.add_argument("action", choices=["pull", "report", "show", "auth"])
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
    th = sub.add_parser("thumbs", help="make thumbnails with local ComfyUI (pipeline/publish/thumbs.py)")
    th.add_argument("--topic")
    th.add_argument("--force", action="store_true")
    th.add_argument("--engine", choices=["ming-image-0.2", "minimax-h3-image"])
    co = sub.add_parser("compile", help="join a topic's lessons into one long-form video with chapters")
    co.add_argument("topic")
    co.add_argument("--lang", default="en")
    co.add_argument("--orientation", choices=["horizontal", "vertical"], default="horizontal")
    ev = sub.add_parser("eval", help="write the golden lessons and score them (uses Claude; compare prompt changes)")
    ev.add_argument("--lang", nargs="+")
    ev.add_argument("--lesson", nargs="+", help="golden lesson ids, e.g. g01-octave")
    c = sub.add_parser("check", help="run the script rules on every lesson")
    c.add_argument("topic")
    a = ap.parse_args(argv)
    return {"build": cmd_build, "narrator": cmd_narrator, "plan": cmd_plan,
            "write": cmd_write, "check": cmd_check, "eval": cmd_eval, "compile": cmd_compile, "new": cmd_new, "guides": cmd_guides, "backlog": cmd_backlog, "batch": cmd_batch, "metrics": cmd_metrics, "analytics": cmd_analytics, "inbox": cmd_inbox, "library": cmd_library, "publish": cmd_publish, "thumbs": cmd_thumbs,
            "retake": cmd_retake, "health": cmd_health, "install": cmd_install}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
