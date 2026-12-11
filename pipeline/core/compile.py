"""Long-form compilation: a topic's finished lessons joined into one horizontal video with YouTube chapters.

    vc compile topics/<slug> --lang en

Uses each lesson's horizontal master (build/<lang>/master-h.mp4, made by the landscape stage) or, with
--orientation vertical, the vertical master (saved with a -vertical suffix). The parts are joined without re-encoding when they match and
re-encoded otherwise. Loudness is already normalised per lesson, so the sound needs no second pass.
"""

from __future__ import annotations

import json
import shutil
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


def _probe(ffmpeg: str, f: Path) -> dict:
    """What decides whether two mp4 files can be joined without re-encoding."""
    exe = Path(ffmpeg).with_name("ffprobe" + Path(ffmpeg).suffix)
    exe = str(exe) if exe.exists() else (shutil.which("ffprobe") or "ffprobe")
    try:
        out = subprocess.run([exe, "-v", "error", "-show_entries",
                              "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels",
                              "-of", "json", str(f)], capture_output=True, text=True, timeout=60).stdout
        streams = json.loads(out)["streams"]
    except Exception:                                                     # noqa: BLE001 - unknown: re-encode
        return {}
    v = next((x for x in streams if x.get("codec_type") == "video"), {})
    a = next((x for x in streams if x.get("codec_type") == "audio"), {})
    n, _, d = (v.get("r_frame_rate") or "0/1").partition("/")
    fps = float(n) / float(d or 1) if float(d or 1) else 0.0
    return {"vcodec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"), "fps": round(fps, 3),
            "pix_fmt": v.get("pix_fmt"), "acodec": a.get("codec_name"), "rate": a.get("sample_rate"),
            "channels": a.get("channels")}


def _concat_line(f: Path) -> str:
    """One line of an ffmpeg concat list; a quote in the path is closed, escaped and reopened."""
    return "file '" + f.resolve().as_posix().replace("'", "'\\''") + "'\n"


def join(ffmpeg: str, files: list[Path], out: Path, probe=None) -> str:
    """Concatenate mp4 files; returns "copy" or "re-encode". Stream copy only when every part has the same
    size, frame rate, pixel format and sound format, since a copy-join of different parts plays at the wrong
    speed or not at all. Otherwise every part is scaled to the first one's frame and the highest frame rate."""
    out.parent.mkdir(parents=True, exist_ok=True)
    info = [(probe or (lambda f: _probe(ffmpeg, f)))(f) for f in files]
    same = bool(info[0]) and all(i == info[0] for i in info[1:])
    if same:
        lst = out.with_suffix(".txt")
        lst.write_text("".join(_concat_line(f) for f in files), encoding="utf-8")
        try:
            subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                            "-movflags", "+faststart", str(out)], check=True)
            return "copy"
        except subprocess.CalledProcessError:
            pass
        finally:
            lst.unlink(missing_ok=True)
    n = len(files)
    w = info[0].get("width") or 1920
    h = info[0].get("height") or 1080
    fps = max((i.get("fps") or 0 for i in info), default=0) or 30
    inputs = [a for f in files for a in ("-i", str(f))]
    graph = "".join(f"[{i}:v:0]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
                    f"setsar=1,fps={fps:g},format=yuv420p[v{i}];"
                    f"[{i}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}];" for i in range(n))
    graph += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    subprocess.run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(out)], check=True)
    return "re-encode"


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
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if orientation == "horizontal" else f"-{orientation}"        # a vertical compile keeps the other
    out = out_dir / f"{topic_dir.resolve().name}-{lang}{suffix}.mp4"
    how = join(config.ffmpeg(cfg), files, out)
    (out_dir / f"{out.stem}.chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    info = {"file": str(out), "seconds": round(total, 1), "joined": how, "chapters": lines, "problems": problems,
            "left_out": missing, "topic": topic.get("topic")}
    (out_dir / f"{out.stem}.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    return info
