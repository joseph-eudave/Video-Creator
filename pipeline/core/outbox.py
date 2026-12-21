"""output/: every final video lands here, one folder per topic, whatever made it.

The one rule: a finished video is copied into output/<topic>/ by `place()` in this module. Every writer of a final
video calls it (or one of the helpers below that call it):

    build, deliver stage      out/<lesson>-<lang>.mp4 and -h.mp4 as soon as they are written (core/build.py Deliver)
    build, end                thumbnails, QA flags and the publish package status, after all stages (build())
    Editor tab / vc edit      re-exports run vc build, so the deliver stage above copies them
    vc compile                the long video out/long/<topic>-<lang>.mp4 (core/compile.py)
    vc shorts                 Shorts cut from a topic's video (core/shorts.py)
    hand-run scripts, tests   `vc output <topic> --file <video.mp4> [--lesson L --lang xx] [--test]`
                              or, from Python, `outbox.place_file(cfg, topic_dir, src, ...)`
    anything else             `vc output [topic]` copies every delivered video of a topic (all topics without one)

What lands there:

    output/<topic>/<lesson>-<lang>.mp4          the vertical video as delivered (out/<lesson>-<lang>.mp4, brand kit on)
    output/<topic>/<lesson>-<lang>-h.mp4        the 16:9 copy, when the topic makes one
    output/<topic>/<lesson>-<lang>-thumb.png    the first thumbnail (else the cover frame, -thumb.jpg)
    output/<topic>/making-of/<lesson>-<lang>/   proof of process: scripts, sources, reviews, owner input, takes,
                                                logs (core/makingof.py), kept after topics/ is cleaned
    output/<topic>/long-<lang>.mp4              vc compile's long video (+ long-<lang>.chapters.txt)
    output/<topic>/shorts/<file>.mp4            vc shorts clips
    output/<topic>/<name>.mp4                   a one-off render placed with --file
    output/<topic>/READY.md                     every file with its checks, QA flags, spot-check status, test mark
    output/<topic>/ready.json                   the same, for code (who made each file, when, from what)

Nothing is held back: a video whose checks failed (platform length, unfinished build, no publish package) is still
copied, and READY.md says "do not upload yet" with the reason. QA flags show as "look closely (flagged)". A test
topic (topic.json "test": true, or a name starting with one of output.test_prefixes, default "test-" and "bl1-"),
or a file placed with test=True, is marked "TEST render, not for upload".

The working files stay where they are (topics/<topic>/out/ and out/publish/<lesson>-<lang>/), so Postiz, the GUI
and everything else that reads them keeps working; output/ is a copy for the owner to pick up and upload. 720p
review copies for phones (out/phone/) are not final exports and stay where they are.

Config (config/pipeline.json, override per PC in pipeline.local.json):
    "output": {"enabled": true, "folder": "output", "test_prefixes": ["test-", "bl1-"]}
folder is relative to the project, or "{projects}/..." or an absolute path (core.config.local).
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import config, owner_input

DEFAULT_FOLDER = "output"
DEFAULT_TEST_PREFIXES = ("test-", "bl1-")
LEDGER = "ready.json"
INDEX = "READY.md"
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm")


def settings(cfg: dict) -> dict:
    o = cfg.get("output") or {}
    return {"enabled": o.get("enabled", True) is not False, "folder": o.get("folder") or DEFAULT_FOLDER}


def folder(cfg: dict) -> Path:
    """The output folder on this PC."""
    return config.local(settings(cfg)["folder"])


def topic_folder(cfg: dict, topic_dir: Path) -> Path:
    return folder(cfg) / Path(topic_dir).resolve().name


def _read(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def _same(a: Path, b: Path) -> bool:
    if not b.exists():
        return False
    sa, sb = a.stat(), b.stat()
    return sa.st_size == sb.st_size and int(sa.st_mtime) <= int(sb.st_mtime)


def _copy(src: Path, dst: Path) -> bool:
    """Copy when the destination is missing or older; through a temp name so a half copy is never left as final."""
    if Path(src).resolve() == Path(dst).resolve() or _same(src, dst):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    shutil.copy2(src, tmp)
    tmp.replace(dst)
    return True


def is_test(cfg: dict, topic_dir: Path) -> bool:
    """A test or experiment topic: topic.json "test": true, or its folder name starts with a test prefix."""
    topic_dir = Path(topic_dir)
    t = _read(topic_dir / "topic.json")
    if "test" in t:
        return bool(t["test"])
    prefixes = (cfg.get("output") or {}).get("test_prefixes") or DEFAULT_TEST_PREFIXES
    return topic_dir.resolve().name.lower().startswith(tuple(p.lower() for p in prefixes))


def topic_of(path: Path) -> Path | None:
    """The topic folder (topics/<topic>/) a file sits in, else None."""
    p = Path(path).resolve()
    for d in p.parents:
        if d.parent.name == "topics" and (d / "topic.json").exists():
            return d
    return None


# ----------------------------------------------------------------------------- the one shared function
def place(cfg: dict, topic_dir: Path, src: Path, name: str, *, kind: str = "video", lesson: str | None = None,
          lang: str | None = None, source: str = "script", test: bool | None = None, checks: str | None = None,
          note: str | None = None, index: bool = True, log=print) -> Path | None:
    """Copy one final file into output/<topic>/<name>, record it in ready.json and rewrite READY.md.

    kind: video | horizontal | thumbnail | long | short | chapters. source: what made it (build, compile,
    shorts, script, ...). test: None = decided by the topic (is_test). checks: None when every check passed,
    else why it should not be uploaded yet. Returns the copied file, or None when output is turned off."""
    if not settings(cfg)["enabled"]:
        return None
    topic_dir, src = Path(topic_dir).resolve(), Path(src).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"output: no such file: {src}")
    if "/" in name.replace("\\", "/").strip("/") and not name.startswith("shorts/"):
        raise ValueError(f"output: file name must not contain a folder: {name}")
    dest = topic_folder(cfg, topic_dir)
    dst = dest / name
    copied = _copy(src, dst)
    if copied:
        log(f"output: {name} -> {dest}")
    led = _read(dest / LEDGER)
    files = led.setdefault("files", {})
    old = files.get(name) or {}
    files[name] = {k: v for k, v in {
        "kind": kind, "lesson": lesson, "lang": lang, "source": source,
        "test": is_test(cfg, topic_dir) if test is None else bool(test),
        "checks": checks, "note": note, "from": _rel(src),
        "placed": time.strftime("%Y-%m-%d %H:%M") if copied or not old.get("placed") else old["placed"],
    }.items() if v is not None or k == "checks"}
    led["topic"] = topic_dir.name
    _write_json(dest / LEDGER, led)
    if index:
        write_index(cfg, topic_dir)
    return dst


def place_file(cfg: dict, topic_dir: Path, src: Path, *, lesson: str | None = None, lang: str | None = None,
               name: str | None = None, test: bool | None = None, note: str | None = None,
               source: str = "script", log=print) -> Path | None:
    """For hand-run render scripts and one-off renders: put a finished video into output/<topic>/.

    With lesson and lang the file is that lesson's vertical video (<lesson>-<lang>.mp4); a name ending in -h is
    the 16:9 copy. Without them the file keeps its own name (or name)."""
    src = Path(src)
    if lesson and lang and not name:
        name = f"{lesson}-{lang}.mp4"
    name = name or src.name
    if Path(name).suffix.lower() not in VIDEO_EXT + (".png", ".jpg", ".jpeg", ".txt", ".srt", ".vtt"):
        name += src.suffix
    kind = "horizontal" if Path(name).stem.endswith("-h") else (
        "thumbnail" if Path(name).suffix.lower() in (".png", ".jpg", ".jpeg") else "video")
    checks = why_not_ready(Path(topic_dir), lesson, lang) if lesson and lang else "hand-run render: no pipeline checks"
    return place(cfg, topic_dir, src, name, kind=kind, lesson=lesson, lang=lang, source=source, test=test,
                 checks=checks, note=note, log=log)


# ----------------------------------------------------------------------------- lessons (build, editor, vc output)
def why_not_ready(topic_dir: Path, lesson: str, lang: str, entry: dict | None = None) -> str | None:
    """None when this lesson and language passed its checks, else the reason. entry: its report.json entry
    (lessons/<id>/<lang>); when there is none the build outputs alone decide."""
    topic_dir = Path(topic_dir)
    if entry is not None and not entry.get("ok"):
        return entry.get("waiting") or "the build did not finish"
    dj = topic_dir / "lessons" / lesson / "build" / lang / "deliver.json"
    d = _read(dj)
    if not d:
        return "not delivered yet"
    bad = [f"{p}: {'; '.join(c.get('problems', []))}" for p, c in (d.get("profiles") or {}).items() if not c.get("ok")]
    if bad:
        return "platform checks: " + ", ".join(bad)
    pkg_dir = topic_dir / "out" / "publish" / f"{lesson}-{lang}"
    pkg = _read(pkg_dir / "package.json")
    if not pkg:
        return "no publish package yet"
    if not (pkg_dir / (pkg.get("video") or f"{lesson}-{lang}.mp4")).exists():
        return "the package has no video"
    return None


def _sources(topic_dir: Path, lesson: str, lang: str) -> tuple[Path | None, Path | None, dict]:
    """The delivered vertical and 16:9 files (brand kit on), else the package copies, and the package."""
    stem = f"{lesson}-{lang}"
    pkg_dir = topic_dir / "out" / "publish" / stem
    pkg = _read(pkg_dir / "package.json")
    dl = _read(topic_dir / "lessons" / lesson / "build" / lang / "deliver.json")
    v = next((p for p in (Path(dl["file"]) if dl.get("file") else None, topic_dir / "out" / f"{stem}.mp4",
                          pkg_dir / (pkg.get("video") or f"{stem}.mp4")) if p and p.exists()), None)
    h = next((p for p in (Path(dl["file_horizontal"]) if dl.get("file_horizontal") else None,
                          pkg_dir / pkg["video_horizontal"] if pkg.get("video_horizontal") else None)
              if p and p.exists()), None)
    if h is None and not dl and (topic_dir / "out" / f"{stem}-h.mp4").exists():    # rendered by hand, no deliver.json
        h = topic_dir / "out" / f"{stem}-h.mp4"
    return v, h, pkg


def export(cfg: dict, topic_dir: Path, lesson: str, lang: str, entry: dict | None = None, source: str = "build",
           log=print, index: bool = True) -> dict | None:
    """Copy one lesson's final video (and its 16:9 copy and thumbnail) into output/<topic>/. Returns what is there,
    or None when output is off or there is no final video yet."""
    if not settings(cfg)["enabled"]:
        return None
    topic_dir = Path(topic_dir).resolve()
    v, h, pkg = _sources(topic_dir, lesson, lang)
    if v is None:
        return None
    stem = f"{lesson}-{lang}"
    checks = why_not_ready(topic_dir, lesson, lang, entry)
    common = {"lesson": lesson, "lang": lang, "source": source, "checks": checks, "index": False, "log": log}
    files = {"video": place(cfg, topic_dir, v, f"{stem}.mp4", kind="video", **common).name}
    if h is not None:
        files["video_horizontal"] = place(cfg, topic_dir, h, f"{stem}-h.mp4", kind="horizontal", **common).name
    pkg_dir = topic_dir / "out" / "publish" / stem
    thumbs = [pkg_dir / t for t in pkg.get("thumbnails") or [] if (pkg_dir / t).exists()]
    thumb = thumbs[0] if thumbs else (pkg_dir / (pkg.get("cover") or "cover.jpg"))
    dest = topic_folder(cfg, topic_dir)
    if thumb.exists():
        name = f"{stem}-thumb{thumb.suffix.lower()}"
        for old in dest.glob(f"{stem}-thumb.*"):                 # the cover frame gives way to a real thumbnail
            if old.name != name and old.suffix != ".part":
                old.unlink()
                _forget(dest, old.name)
        files["thumbnail"] = place(cfg, topic_dir, thumb, name, kind="thumbnail", **common).name
    try:                                                         # proof of process, kept after topics/ is cleaned
        from . import makingof
        rec = makingof.write(topic_dir, lesson, lang, dest, log)
        if rec:
            files["making_of"] = rec.relative_to(dest).as_posix()
    except OSError as e:                                         # never stops the video itself
        log(f"making-of: {stem}: {e}")
    if index:
        write_index(cfg, topic_dir)
    return {"folder": str(dest), "files": files, "checks": checks, "needs_attention": bool(pkg.get("needs_attention")),
            "status": pkg.get("status"), "title": pkg.get("title"), "test": is_test(cfg, topic_dir)}


def export_topic(cfg: dict, topic_dir: Path, report: dict | None = None, source: str = "build", log=print) -> dict:
    """Copy every final video of a topic. report: a build report (only its lessons and languages are looked at);
    None takes every lesson and language that has a delivered video. Nothing is held back: "flagged" lists the
    videos copied with a reason not to upload them yet (READY.md shows it)."""
    topic_dir = Path(topic_dir).resolve()
    if not settings(cfg)["enabled"]:
        return {"enabled": False, "exported": [], "skipped": {}, "flagged": {}}
    from .build import load_topic
    topic, lessons = load_topic(topic_dir)
    rep = report if report is not None else _read(topic_dir / "out" / "report.json")
    langs = rep.get("languages") or topic.get("languages") or ["en"]
    if report is None:
        langs = sorted(set(langs) | set(topic.get("languages") or []))
    done, skipped, flagged = [], {}, {}
    for L in lessons:
        for lang in langs:
            entry = (rep.get("lessons") or {}).get(L.id, {}).get(lang)
            if report is not None and entry is None:
                continue                                         # not part of this build
            r = export(cfg, topic_dir, L.id, lang, entry, source, log, index=False)
            if not r:
                skipped[f"{L.id}-{lang}"] = entry.get("waiting") if entry and entry.get("waiting") else "no final video yet"
                continue
            done.append({"lesson": L.id, "lang": lang, **r})
            if r["checks"]:
                flagged[f"{L.id}-{lang}"] = r["checks"]
    write_index(cfg, topic_dir)
    return {"enabled": True, "folder": str(topic_folder(cfg, topic_dir)), "exported": done, "skipped": skipped,
            "flagged": flagged, "test": is_test(cfg, topic_dir)}


def refresh_package(cfg: dict, pkg_file: Path, log=print) -> bool:
    """After thumbnails are made: update the thumbnail of a video already in output/ (never adds a new video)."""
    pkg_file = Path(pkg_file).resolve()
    pkg = _read(pkg_file)
    lesson, lang = pkg.get("lesson"), pkg.get("language")
    if not (settings(cfg)["enabled"] and lesson and lang) or pkg_file.parent.parent.name != "publish":
        return False
    topic_dir = pkg_file.parents[3]
    if not (topic_folder(cfg, topic_dir) / f"{lesson}-{lang}.mp4").exists():
        return False
    export(cfg, topic_dir, lesson, lang, source="thumbs", log=log)
    return True


def ready_file(cfg: dict, topic_dir: Path, lesson: str, lang: str) -> Path | None:
    f = topic_folder(cfg, topic_dir) / f"{lesson}-{lang}.mp4"
    return f if f.exists() else None


def ready_note(cfg: dict, topic_dir: Path, lesson: str, lang: str) -> str:
    """One line for the GUI: what READY.md says about this lesson's video in output/ ("" when it is not there)."""
    f = ready_file(cfg, topic_dir, lesson, lang)
    if f is None:
        return ""
    m = (_read(f.parent / LEDGER).get("files") or {}).get(f.name) or {}
    if m.get("test", is_test(cfg, topic_dir)):
        return "in output/ (TEST render, not for upload)"
    return f"in output/, do not upload yet: {m['checks']}" if m.get("checks") else "in output/, ready to upload"


# ----------------------------------------------------------------------------- long video and Shorts
def export_long(cfg: dict, topic_dir: Path, info: dict, lang: str, log=print) -> Path | None:
    """vc compile's long video (and its chapters) -> output/<topic>/long-<lang>[-vertical].mp4."""
    src = Path(info["file"])
    suffix = src.stem[len(Path(topic_dir).resolve().name) + len(lang) + 2:]   # "" or "-vertical"
    checks = "; ".join(info.get("problems") or []) or None
    if info.get("left_out"):
        checks = "; ".join(x for x in (checks, f"left out (not built): {', '.join(info['left_out'])}") if x)
    dst = place(cfg, topic_dir, src, f"long-{lang}{suffix}.mp4", kind="long", lang=lang, source="compile",
                checks=checks, index=False, log=log)
    ch = src.with_name(f"{src.stem}.chapters.txt")
    if dst and ch.exists():
        place(cfg, topic_dir, ch, f"long-{lang}{suffix}.chapters.txt", kind="chapters", lang=lang,
              source="compile", checks=None, index=False, log=log)
    write_index(cfg, topic_dir)
    return dst


def export_shorts(cfg: dict, res: dict, lang: str | None = None, log=print) -> list[Path]:
    """vc shorts clips -> output/<topic>/shorts/ when the source video belongs to a topic."""
    t = topic_of(Path(res["source"]))
    if t is None or not settings(cfg)["enabled"]:
        return []
    made = []
    for c in res.get("clips") or []:
        f = Path(c["file"])
        if f.exists():
            made.append(place(cfg, t, f, f"shorts/{f.name}", kind="short", lang=lang, source="shorts",
                              checks=None, note=c.get("title"), index=False, log=log))
    if made:
        write_index(cfg, t)
    return [m for m in made if m]


# ----------------------------------------------------------------------------- READY.md
def _rel(p: Path) -> str:
    try:
        return Path(p).resolve().relative_to(config.ROOT.resolve()).as_posix()
    except ValueError:
        return Path(p).resolve().as_posix()


def _write_json(p: Path, data: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def _forget(dest: Path, name: str) -> None:
    led = _read(dest / LEDGER)
    if name in (led.get("files") or {}):
        del led["files"][name]
        _write_json(dest / LEDGER, led)


def _cell(s) -> str:
    return str(s or "").replace("|", "/").replace("\n", " ")


def write_index(cfg: dict, topic_dir: Path) -> Path | None:
    """output/<topic>/READY.md: every file in the folder with its checks, QA flags, spot-check status and test mark."""
    topic_dir = Path(topic_dir).resolve()
    dest = topic_folder(cfg, topic_dir)
    if not dest.is_dir():
        return None
    led = (_read(dest / LEDGER).get("files") or {})
    led = {n: m for n, m in led.items() if (dest / n).exists()}      # files removed by hand drop out
    test_topic = is_test(cfg, topic_dir)
    def lesson_video(p: Path) -> bool:                                # a lesson's own video (older copies: no entry)
        m = led.get(p.name)
        return not p.stem.endswith("-h") and (m is None or (m.get("kind") == "video" and bool(m.get("lesson"))))
    lessons = sorted(p for p in dest.glob("*.mp4") if lesson_video(p))
    others = sorted(n for n, m in led.items() if m.get("kind") in ("long", "short", "video") and n not in
                    {p.name for p in lessons} and (dest / n).suffix.lower() in VIDEO_EXT)
    if not lessons and not others:
        return None
    lines = [f"# Ready to upload: {topic_dir.name}", ""]
    if test_topic:
        lines += ["**TEST topic: every video here is a test render, not for upload.**", ""]
    lines += ["Every final video of this topic is copied here when it is made (build, Editor tab re-export, vc compile,",
              "vc shorts, hand-run renders). The working files stay in", f"`topics/{topic_dir.name}/out/`.",
              "Upload only rows whose Checks say \"passed\", and watch each one before it is scheduled.", ""]
    to_cut = []
    if lessons:
        lines += ["Owner input: the line, opinion, example or approved rewrite Joseph gave the lesson. A video without",
                  "one is not published (`vc owner` records it; see pipeline/core/owner_input.py).",
                  "AI-use box: tick YouTube's altered or synthetic content question as shown (YES = a cloned real voice,",
                  "a realistic AI insert or AI music as the main focus). Steps: docs/channel/youtube-studio-steps.md.",
                  "YouTube: long = a regular upload (16:9, or vertical over 3 minutes), the main product; short = a Short.",
                  "Shorts are cut from the long ones (`vc shorts topics/<topic> --lesson <id> --lang <lang>`).", "",
                  "| Video | 16:9 | Thumbnail | Title | Checks | QA | Spot-check | Owner input | AI-use box | YouTube "
                  "| Made by |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for v in lessons:
            m = led.get(v.name) or {}
            pkg = _read(topic_dir / "out" / "publish" / v.stem / "package.json")
            h = "yes" if (dest / f"{v.stem}-h.mp4").exists() else "no"
            t = next((p.name for p in dest.glob(f"{v.stem}-thumb.*") if p.suffix != ".part"), "none")
            qa = "look closely (flagged)" if pkg.get("needs_attention") else ("no flags" if pkg else "?")
            if m.get("test", test_topic):
                checks = "TEST render, not for upload" + (f"; {m['checks']}" if m.get("checks") else "")
            else:
                checks = f"do not upload yet: {m['checks']}" if m.get("checks") else (
                    "passed" if m else "passed (copied before ready.json)")
            made = f"{m.get('source', '?')}, {m.get('placed', '?')}" if m else "?"
            lesson, _, lang = v.stem.rpartition("-")
            own = owner_input.status(topic_dir / "lessons" / lesson)
            own_s = f"yes: {', '.join(own['kinds'])}" if own["ok"] else "MISSING"
            ai = pkg.get("ai_use") or {}
            ai_s = ("YES: " + "; ".join(ai.get("reasons", []))) if ai.get("tick") else \
                ("no" if ai else "? (rebuild the package)")
            if pkg.get("shorts_from_long"):
                to_cut.append(f"vc shorts topics\\{topic_dir.name} --lesson {lesson} --lang {lang}")
            lines.append(f"| `{v.name}` | {h} | {t} | {_cell(pkg.get('title'))} | {_cell(checks)} | {qa} | "
                         f"{_cell(pkg.get('status') or '?')} | {_cell(own_s)} | {_cell(ai_s)} | "
                         f"{pkg.get('youtube_format') or '?'} | {made} |")
    if to_cut:
        lines += ["", "## Shorts to cut from the long videos", "", "```"] + to_cut + ["```"]
    if others:
        lines += ["", "## Other videos", "", "| File | Kind | Checks | Note | Made by |", "|---|---|---|---|---|"]
        for n in others:
            m = led[n]
            checks = ("TEST render, not for upload" + (f"; {m['checks']}" if m.get("checks") else "")) if m.get("test") \
                else (f"do not upload yet: {m['checks']}" if m.get("checks") else "passed")
            lines.append(f"| `{n}` | {m.get('kind')} | {_cell(checks)} | {_cell(m.get('note'))} | "
                         f"{m.get('source', '?')}, {m.get('placed', '?')} |")
    f = dest / INDEX
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f
