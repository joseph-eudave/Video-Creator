"""Long-form compilation: a topic's finished lessons joined into one horizontal video with YouTube chapters.

    vc compile topics/<slug> --lang en

Uses each lesson's horizontal master (build/<lang>/master-h.mp4, made by the landscape stage) or, with
--orientation vertical, the vertical master. The parts are joined without re-encoding when they match and
re-encoded otherwise. Loudness is already normalised per lesson, so the sound needs no second pass.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import audio, build, config


def stamp(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def chapters(parts: list[tuple[str, float]]) -> tuple[list[str], list[str]]:
    """(lines, problems) for YouTube chapters: first at 0:00, at least 3, each at least 10 seconds."""
    lines, t, problems = [], 0.0, []
    for title, secs in parts:
        lines.append(f"{stamp(t)} {title}")
        if secs < 10:
            problems.append(f"chapter '{title}' is {secs:.0f}s; YouTube needs at least 10s")
        t += secs
    if len(parts) < 3:
        problems.append(f"{len(parts)} chapters; YouTube shows chapters only with 3 or more")
    return lines, problems


def _title(script: dict, lesson_id: str) -> str:
    return (script.get("ui") or {}).get("title") or script.get("title") or lesson_id


def join(ffmpeg: str, files: list[Path], out: Path) -> str:
    """Concatenate mp4 files; returns "copy" or "re-encode"."""
    out.parent.mkdir(parents=True, exist_ok=True)
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in files), encoding="utf-8")
    try:
        subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        "-movflags", "+faststart", str(out)], check=True)
        how = "copy"
    except subprocess.CalledProcessError:
        n = len(files)
        inputs = [a for f in files for a in ("-i", str(f))]
        graph = "".join(f"[{i}:v:0][{i}:a:0]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
        subprocess.run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(out)], check=True)
        how = "re-encode"
    lst.unlink(missing_ok=True)
    return how


def compile_topic(topic_dir: Path, lang: str, orientation: str = "horizontal", log=print) -> dict:
    cfg = config.load()
    topic, lessons = build.load_topic(topic_dir.resolve())
    name = "master-h.mp4" if orientation == "horizontal" else "master.mp4"
    files, parts, missing = [], [], []
    for L in lessons:
        f = L.build_dir(lang) / name
        if not f.exists():
            missing.append(L.id)
            continue
        files.append(f)
        parts.append((_title(L.script(lang), L.id), audio.probe_seconds(config.ffmpeg(cfg), f)))
    if missing:
        log(f"compile: left out (no {name}; build them first): {', '.join(missing)}")
    if not files:
        raise ValueError(f"no lesson has {name} in {lang}; run vc build first"
                         + (" with a horizontal profile or long_form in topic.json" if orientation == "horizontal" else ""))
    lines, problems = chapters(parts)
    total = sum(s for _, s in parts)
    lf = cfg.get("formats", {}).get("long", {})
    if total > lf.get("max_total_s", 1e9):
        problems.append(f"{total / 60:.1f} min is over the {lf['max_total_s'] / 60:.0f} min maximum for long-form")
    for title, s in parts:
        if s > lf.get("chapter_max_s", 1e9):
            problems.append(f"chapter '{title}' is {s / 60:.1f} min; the plan keeps chapters under "
                            f"{lf['chapter_max_s'] / 60:.0f} min")
    out_dir = topic_dir.resolve() / "out" / "long"
    out = out_dir / f"{topic_dir.resolve().name}-{lang}.mp4"
    how = join(config.ffmpeg(cfg), files, out)
    (out_dir / f"{out.stem}.chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    info = {"file": str(out), "seconds": round(total, 1), "joined": how, "chapters": lines, "problems": problems,
            "left_out": missing, "topic": topic.get("topic")}
    (out_dir / f"{out.stem}.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    return info
