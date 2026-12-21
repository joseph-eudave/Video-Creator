"""output/: the videos that are ready to upload, one folder per topic.

When a build finishes, every lesson and language that passed its checks is copied here:

    output/<topic>/<lesson>-<lang>.mp4          the vertical video as delivered (out/<lesson>-<lang>.mp4, brand kit on)
    output/<topic>/<lesson>-<lang>-h.mp4        the 16:9 copy, when the topic makes one (out/<lesson>-<lang>-h.mp4)
    output/<topic>/<lesson>-<lang>-thumb.png    the first thumbnail (else the cover frame, -thumb.jpg)
    output/<topic>/making-of/<lesson>-<lang>/   proof of process: scripts, sources, reviews, owner input, takes,
                                                logs (core/makingof.py), kept after topics/ is cleaned

The working files stay where they are (topics/<topic>/out/ and out/publish/<lesson>-<lang>/), so Postiz, the GUI
and everything else that reads them keeps working; output/ is a copy for the owner to pick up and upload.

"Passed its checks" means: every build stage ran without failing (the script was approved when the topic asks
for that), every platform length check in deliver.json is ok, and the publish package exists. QA flags do not
block it (QA never blocks delivery); they are listed in output/<topic>/READY.md with the spot-check status.

Config (config/pipeline.json, override per PC in pipeline.local.json):
    "output": {"enabled": true, "folder": "output"}
folder is relative to the project, or "{projects}/..." or an absolute path (core.config.local).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import config, owner_input

DEFAULT_FOLDER = "output"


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
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _same(a: Path, b: Path) -> bool:
    if not b.exists():
        return False
    sa, sb = a.stat(), b.stat()
    return sa.st_size == sb.st_size and int(sa.st_mtime) <= int(sb.st_mtime)


def _copy(src: Path, dst: Path) -> bool:
    """Copy when the destination is missing or older; through a temp name so a half copy is never left as final."""
    if _same(src, dst):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    shutil.copy2(src, tmp)
    tmp.replace(dst)
    return True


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


def export(cfg: dict, topic_dir: Path, lesson: str, lang: str, log=print) -> dict | None:
    """Copy one ready video (and its 16:9 copy and thumbnail) into output/<topic>/. Returns what is there."""
    if not settings(cfg)["enabled"]:
        return None
    topic_dir = Path(topic_dir).resolve()
    pkg_dir = topic_dir / "out" / "publish" / f"{lesson}-{lang}"
    pkg = _read(pkg_dir / "package.json")
    dest = topic_folder(cfg, topic_dir)
    stem = f"{lesson}-{lang}"
    files: dict[str, str] = {}
    copied = 0
    # the delivered files carry the brand kit (watermark, intro, outro); the package holds the plain master
    dl = _read(topic_dir / "lessons" / lesson / "build" / lang / "deliver.json")
    src = Path(dl["file"]) if dl.get("file") and Path(dl["file"]).exists() else pkg_dir / (pkg.get("video") or f"{stem}.mp4")
    copied += _copy(src, dest / f"{stem}.mp4")
    files["video"] = f"{stem}.mp4"
    hz = Path(dl["file_horizontal"]) if dl.get("file_horizontal") and Path(dl["file_horizontal"]).exists() else (
        pkg_dir / pkg["video_horizontal"] if pkg.get("video_horizontal") else None)
    if hz and hz.exists():
        copied += _copy(hz, dest / f"{stem}-h.mp4")
        files["video_horizontal"] = f"{stem}-h.mp4"
    thumbs = [pkg_dir / t for t in pkg.get("thumbnails") or [] if (pkg_dir / t).exists()]
    thumb = thumbs[0] if thumbs else (pkg_dir / (pkg.get("cover") or "cover.jpg"))
    if thumb.exists():
        name = f"{stem}-thumb{thumb.suffix.lower()}"
        for old in dest.glob(f"{stem}-thumb.*"):                 # the cover frame gives way to a real thumbnail
            if old.name != name and old.suffix != ".part":
                old.unlink()
        copied += _copy(thumb, dest / name)
        files["thumbnail"] = name
    if copied:
        log(f"output: {stem} -> {dest}")
    try:                                                         # proof of process, kept after topics/ is cleaned
        from . import makingof
        rec = makingof.write(topic_dir, lesson, lang, dest, log)
        if rec:
            files["making_of"] = rec.relative_to(dest).as_posix()
    except OSError as e:                                         # never stops the video itself
        log(f"making-of: {stem}: {e}")
    return {"folder": str(dest), "files": files, "needs_attention": bool(pkg.get("needs_attention")),
            "status": pkg.get("status"), "title": pkg.get("title")}


def write_index(cfg: dict, topic_dir: Path) -> Path | None:
    """output/<topic>/READY.md: every video in the folder with its title and spot-check status."""
    topic_dir = Path(topic_dir).resolve()
    dest = topic_folder(cfg, topic_dir)
    vids = sorted(p for p in dest.glob("*.mp4") if not p.stem.endswith("-h")) if dest.is_dir() else []
    if not vids:
        return None
    lines = [f"# Ready to upload: {topic_dir.name}", "",
             "Copied here when the build finished and the video passed its checks. The working files stay in",
             f"`topics/{topic_dir.name}/out/`. Watch each one before it is scheduled.", "",
             "Owner input: the line, opinion, example or approved rewrite Joseph gave the lesson. A video without",
             "one is not published (`vc owner` records it; see pipeline/core/owner_input.py).",
             "AI-use box: tick YouTube's altered or synthetic content question as shown (YES = a cloned real voice,",
             "a realistic AI insert or AI music as the main focus). Steps: docs/channel/youtube-studio-steps.md.",
             "YouTube: long = a regular upload (16:9, or vertical over 3 minutes), the main product; short = a Short.",
             "Shorts are cut from the long ones (`vc shorts topics/<topic> --lesson <id> --lang <lang>`).", "",
             "| Video | 16:9 | Thumbnail | Title | Spot-check | Owner input | AI-use box | YouTube |",
             "|---|---|---|---|---|---|---|---|"]
    to_cut = []
    for v in vids:
        lesson, _, lang = v.stem.rpartition("-")
        pkg = _read(topic_dir / "out" / "publish" / v.stem / "package.json")
        h = "yes" if (dest / f"{v.stem}-h.mp4").exists() else "no"
        t = next((p.name for p in dest.glob(f"{v.stem}-thumb.*") if p.suffix != ".part"), "none")
        flag = "look closely (flagged)" if pkg.get("needs_attention") else "no flags"
        title = (pkg.get("title") or "").replace("|", "/")
        own = owner_input.status(topic_dir / "lessons" / lesson)
        own_s = f"yes: {', '.join(own['kinds'])}" if own["ok"] else "MISSING"
        ai = pkg.get("ai_use") or {}
        ai_s = ("YES: " + "; ".join(ai.get("reasons", [])).replace("|", "/")) if ai.get("tick") else \
            ("no" if ai else "? (rebuild the package)")
        kind = pkg.get("youtube_format") or "?"
        if pkg.get("shorts_from_long"):
            to_cut.append(f"vc shorts topics\\{topic_dir.name} --lesson {lesson} --lang {lang}")
        lines.append(f"| `{v.name}` | {h} | {t} | {title} | {pkg.get('status') or '?'}; {flag} | {own_s} | {ai_s} | {kind} |")
    if to_cut:
        lines += ["", "## Shorts to cut from the long videos", "", "```"] + to_cut + ["```"]
    f = dest / "READY.md"
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return f


def export_topic(cfg: dict, topic_dir: Path, report: dict | None = None, log=print) -> dict:
    """Copy every ready video of a topic. report: a build report (only its lessons and languages are looked at);
    None reads out/report.json and also takes lessons it does not mention when their outputs pass the checks."""
    topic_dir = Path(topic_dir).resolve()
    if not settings(cfg)["enabled"]:
        return {"enabled": False, "exported": [], "skipped": {}}
    from .build import load_topic
    topic, lessons = load_topic(topic_dir)
    rep = report if report is not None else _read(topic_dir / "out" / "report.json")
    if report is not None and "package" not in (report.get("stages") or []):
        return {"enabled": True, "folder": str(topic_folder(cfg, topic_dir)), "exported": [],
                "skipped": {}, "note": "the package stage was not part of this build"}
    langs = rep.get("languages") or topic.get("languages") or ["en"]
    done, skipped = [], {}
    for L in lessons:
        for lang in langs:
            entry = (rep.get("lessons") or {}).get(L.id, {}).get(lang)
            if report is not None and entry is None:
                continue                                         # not part of this build
            why = why_not_ready(topic_dir, L.id, lang, entry)
            if why:
                skipped[f"{L.id}-{lang}"] = why
                continue
            r = export(cfg, topic_dir, L.id, lang, log)
            if r:
                done.append({"lesson": L.id, "lang": lang, **r})
    if done:
        write_index(cfg, topic_dir)
    return {"enabled": True, "folder": str(topic_folder(cfg, topic_dir)), "exported": done, "skipped": skipped}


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
    export(cfg, topic_dir, lesson, lang, log)
    write_index(cfg, topic_dir)
    return True


def ready_file(cfg: dict, topic_dir: Path, lesson: str, lang: str) -> Path | None:
    f = topic_folder(cfg, topic_dir) / f"{lesson}-{lang}.mp4"
    return f if f.exists() else None
