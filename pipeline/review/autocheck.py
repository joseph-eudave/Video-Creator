"""Automatic checks on a finished video. Each issue says the second it happens and what to do about it.

    flicker      brightness jumps up and down within a few frames (strobing text, a frame of a wrong colour)
    black        black picture for 0.6 s or more
    still        nothing on screen changes for too long (more than review.max_still_s, default 6 s)
    hook         nothing changes in the first 3 seconds (viewers decide in the first 3 s)
    first_frame  frame 0 is nearly empty (only background, a title or a caption): with the sound off a viewer
                 cannot tell what is happening. Share of frame 0 that differs from its background colour, under
                 hooks.first_frame_min_content (default 0.05)
    layout       text cut off or overlapping, as reported by the scene renderer in logs/visuals.log

FFmpeg only. One pass reads brightness for every frame (signalstats); freezedetect finds still stretches.
"""

from __future__ import annotations

import re
import subprocess
from collections import Counter
from pathlib import Path

FIRST_FRAME_MIN = 0.05          # Topic 1 lesson 01 review copy: 0.024 at frame 0 (title + caption), 0.089 at 1.5 s
FRAME_SIDE = 96                 # frame 0 is read as a 96 x 96 grey picture


def _stderr(ffmpeg: str, args: list[str]) -> str:
    return subprocess.run([ffmpeg, "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr


def _stdout(ffmpeg: str, args: list[str]) -> str:
    return subprocess.run([ffmpeg, "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def parse_yavg(text: str) -> list[tuple[float, float]]:
    out, t = [], None
    for line in text.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.signalstats\.YAVG=([\d.]+)", line)
        if m and t is not None:
            out.append((t, float(m.group(1))))
    return out


def flicker_events(series: list[tuple[float, float]], jump: float = 10.0, merge_s: float = 0.5) -> list[dict]:
    """A frame much brighter or darker than both its neighbours, in opposite directions, is a flicker.
    Fades and cuts move one way and do not count. Events closer than merge_s are joined."""
    hits = []
    for i in range(1, len(series) - 1):
        d1 = series[i][1] - series[i - 1][1]
        d2 = series[i + 1][1] - series[i][1]
        if abs(d1) >= jump and abs(d2) >= jump and (d1 > 0) != (d2 > 0):
            hits.append(series[i][0])
    events: list[dict] = []
    for t in hits:
        if events and t - events[-1]["until_s"] <= merge_s:
            events[-1]["until_s"] = round(t, 3)
            events[-1]["frames"] += 1
        else:
            events.append({"at_s": round(t, 3), "until_s": round(t, 3), "frames": 1})
    return events


def parse_freezes(text: str) -> list[tuple[float, float]]:
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", text)]
    return [(a, ends[i] if i < len(ends) else None) for i, a in enumerate(starts)]


def parse_black(text: str) -> list[tuple[float, float]]:
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", text)]


def content_share(gray: bytes, tolerance: int = 12) -> float:
    """Share of the pixels (8-bit grey) that differ from the most common value, the background, by more than
    `tolerance`. An empty navy stage with a title and a caption line is about 0.02; a picture is far more."""
    if not gray:
        return 0.0
    bg = Counter(gray).most_common(1)[0][0]
    return sum(1 for v in gray if abs(v - bg) > tolerance) / len(gray)


def first_frame_share(ffmpeg: str, video: Path) -> float | None:
    """content_share of frame 0, or None when ffmpeg can't read it."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={FRAME_SIDE}:{FRAME_SIDE}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                       capture_output=True)
    return content_share(r.stdout) if r.returncode == 0 and r.stdout else None


def layout_issues(visuals_log: Path | None) -> list[str]:
    if not visuals_log or not Path(visuals_log).exists():
        return []
    lines = Path(visuals_log).read_text(encoding="utf-8", errors="replace").splitlines()
    return sorted({l.split("] ", 1)[-1].strip() for l in lines
                   if "[lesson_scene]" in l and any(k in l for k in ("layout", "overlap", "outside", "cut off", "failed"))})


def issues_from(yavg: list[tuple[float, float]], freezes: list[tuple[float, float | None]],
                blacks: list[tuple[float, float]], total_s: float, layout: list[str],
                max_still_s: float = 6.0, hook_s: float = 3.0, flicker_jump: float = 10.0,
                first_frame: float | None = None, first_frame_min: float = FIRST_FRAME_MIN) -> list[dict]:
    out = []
    if first_frame is not None and first_frame < first_frame_min:
        out.append({"check": "first_frame", "severity": "error", "at_s": 0.0, "until_s": 0.0,
                    "what": f"frame 0 is nearly empty ({first_frame:.0%} of it differs from the background, "
                            f"under {first_frame_min:.0%}): with the sound off nothing says what is happening",
                    "fix": "open on the lesson's most striking picture, already on screen at frame 0 (hooks.cold_open, "
                           "the plan's cold_open); explain it afterwards"})
    for e in flicker_events(yavg, flicker_jump):
        out.append({"check": "flicker", "severity": "error", "at_s": e["at_s"], "until_s": e["until_s"],
                    "what": f"brightness jumps up and down ({e['frames']} frame(s))",
                    "fix": "look at the action strip for this second; remove the stray frame or the strobing effect"})
    for a, b in blacks:
        out.append({"check": "black", "severity": "error", "at_s": round(a, 3), "until_s": round(b, 3),
                    "what": "black picture", "fix": "a scene failed to render or a cut is in the wrong place"})
    for a, b in freezes:
        end = total_s if b is None else b
        if a < 0.5 and end >= hook_s:
            out.append({"check": "hook", "severity": "error", "at_s": round(a, 3), "until_s": round(end, 3),
                        "what": f"nothing moves in the first {hook_s:g} seconds",
                        "fix": "start on the key picture already moving: a number landing, a wave drawing, a part opening"})
        elif end - a > max_still_s:
            out.append({"check": "still", "severity": "warning", "at_s": round(a, 3), "until_s": round(end, 3),
                        "what": f"nothing changes for {end - a:.1f} s",
                        "fix": "add a change every 2-4 s: a highlight, a label, a zoom, the next step of the picture"})
    for msg in layout:
        m = re.search(r"\b(s\d{2,3})\b", msg)
        out.append({"check": "layout", "severity": "error", "at_s": None, "segment": m.group(1) if m else None,
                    "what": msg, "fix": "shorten the text or move the label; text must sit inside the safe area"})
    return sorted(out, key=lambda x: (x["at_s"] is None, x["at_s"] or 0))


def run(ffmpeg: str, video: Path, visuals_log: Path | None = None, max_still_s: float = 6.0,
        hook_s: float = 3.0, flicker_jump: float = 10.0, first_frame_min: float = FIRST_FRAME_MIN) -> dict:
    from .sheets import duration
    total = duration(ffmpeg, video)
    yavg = parse_yavg(_stdout(ffmpeg, ["-i", str(video), "-an", "-vf", "scale=160:-2,signalstats,metadata=print:file=-",
                                       "-f", "null", "-"]))
    frz = parse_freezes(_stderr(ffmpeg, ["-i", str(video), "-an", "-vf",
                                         f"freezedetect=n=0.0005:d={min(hook_s, max_still_s) * 0.9:.2f}",
                                         "-f", "null", "-"]))
    blk = parse_black(_stderr(ffmpeg, ["-i", str(video), "-an", "-vf", "blackdetect=d=0.6:pix_th=0.04:pic_th=0.98",
                                       "-f", "null", "-"]))
    ff = first_frame_share(ffmpeg, video)
    issues = issues_from(yavg, frz, blk, total, layout_issues(visuals_log), max_still_s, hook_s, flicker_jump,
                         ff, first_frame_min)
    return {"video": str(video), "duration_s": round(total, 3), "frames_read": len(yavg),
            "first_frame_content": None if ff is None else round(ff, 4),
            "ok": not any(i["severity"] == "error" for i in issues), "issues": issues}
