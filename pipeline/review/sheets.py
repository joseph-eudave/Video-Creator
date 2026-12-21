"""Pictures of a finished video for a reviewer (a person, Claude or a small local vision model).

first_frame    frame 0 alone: the sound-off hook test (what a scrolling viewer sees before any sound)
contact_sheet  24 frames spread over the whole video, in a grid, with the time of each tile in sheet.json
phone_sheet    6 frames at the size a viewer sees in a phone feed: text that is hard to read here is too small
action_strip   8 frames, 0.1 s apart, around a moment of fast change: shows a jump, flicker or a cut too early
action_times   the moments of fastest change (FFmpeg scene score), for the strips

FFmpeg only (no drawtext, so no font path to break on Windows). Every picture has a JSON list of its tile times.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def _run(ffmpeg: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-v", "error", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def duration(ffmpeg: str, video: Path) -> float:
    """Length of the video in seconds (from FFmpeg's own header line; no ffprobe needed)."""
    err = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
    if not m:
        raise ValueError(f"cannot read the length of {video}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def spread_times(total_s: float, n: int, margin_s: float = 0.2) -> list[float]:
    """n times spread evenly over the video, the first near the start (the hook) and the last near the end."""
    if n <= 0 or total_s <= 0:
        return []
    if n == 1:
        return [round(min(margin_s, total_s / 2), 3)]
    a, b = min(margin_s, total_s / 4), max(total_s - margin_s, total_s * 3 / 4)
    return [round(a + (b - a) * i / (n - 1), 3) for i in range(n)]


def grid_for(n: int, cols: int) -> tuple[int, int]:
    cols = max(1, min(cols, n))
    return cols, -(-n // cols)


def _tiles(ffmpeg: str, video: Path, times: list[float], width: int, out: Path, cols: int) -> dict:
    """One picture: a frame at each time, scaled to width, joined in a grid. Returns the tile list."""
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="vc-review-"))
    try:
        got = []
        for i, t in enumerate(times):
            f = work / f"f{i:03d}.png"
            r = _run(ffmpeg, ["-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                              "-vf", f"scale={width}:-2", str(f)])
            if r.returncode == 0 and f.exists():
                got.append((t, f))
        if not got:
            raise RuntimeError(f"no frames could be read from {video}")
        for j, (_, f) in enumerate(got):                       # renumber with no gaps for the image2 pattern
            f.rename(work / f"g{j:03d}.png")
        c, r = grid_for(len(got), cols)
        res = _run(ffmpeg, ["-y", "-i", str(work / "g%03d.png"), "-vf", f"tile={c}x{r}:padding=4:margin=4:color=gray",
                            "-frames:v", "1", str(out)])
        if res.returncode != 0 or not out.exists():
            raise RuntimeError(f"ffmpeg tile failed: {res.stderr.strip()[:300]}")
        tiles = [{"tile": k + 1, "row": k // c + 1, "col": k % c + 1, "t": round(t, 3)} for k, (t, _) in enumerate(got)]
        meta = {"picture": out.name, "cols": c, "rows": r, "width": width, "tiles": tiles}
        out.with_suffix(".json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        return meta
    finally:
        shutil.rmtree(work, ignore_errors=True)


def contact_sheet(ffmpeg: str, video: Path, out: Path, n: int = 24, cols: int = 6, width: int = 320) -> dict:
    return _tiles(ffmpeg, video, spread_times(duration(ffmpeg, video), n), width, out, cols)


def first_frame(ffmpeg: str, video: Path, out: Path, width: int = 540) -> Path:
    """Frame 0 alone, the picture a viewer sees before any sound: the sound-off hook test looks at it."""
    out.parent.mkdir(parents=True, exist_ok=True)
    r = _run(ffmpeg, ["-y", "-i", str(video), "-frames:v", "1", "-vf", f"scale={width}:-2", str(out)])
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(f"frame 0 could not be read from {video}")
    return out


def phone_sheet(ffmpeg: str, video: Path, out: Path, n: int = 6, width: int = 240) -> dict:
    """240 px wide is about how big a 9:16 video looks in a phone feed. Text must still be readable here."""
    return _tiles(ffmpeg, video, spread_times(duration(ffmpeg, video), n), width, out, n)


def strip_times(at_s: float, total_s: float, n: int = 8, step_s: float = 0.1) -> list[float]:
    start = max(0.0, min(at_s - step_s * (n // 2), max(0.0, total_s - step_s * n)))
    return [round(start + i * step_s, 3) for i in range(n)]


def action_strip(ffmpeg: str, video: Path, at_s: float, out: Path, n: int = 8, step_s: float = 0.1,
                 width: int = 240) -> dict:
    return _tiles(ffmpeg, video, strip_times(at_s, duration(ffmpeg, video), n, step_s), width, out, n)


def parse_scene_scores(text: str) -> list[tuple[float, float]]:
    """(time, scene score) pairs from FFmpeg's metadata=print output."""
    out, t = [], None
    for line in text.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.scene_score=([\d.]+)", line)
        if m and t is not None:
            out.append((t, float(m.group(1))))
    return out


def pick_peaks(scores: list[tuple[float, float]], k: int = 3, min_gap_s: float = 2.0,
               floor: float = 0.08) -> list[float]:
    """The k biggest changes, at least min_gap_s apart, in time order."""
    chosen: list[tuple[float, float]] = []
    for t, s in sorted(scores, key=lambda x: -x[1]):
        if s < floor or len(chosen) >= k:
            break
        if all(abs(t - c) >= min_gap_s for c, _ in chosen):
            chosen.append((t, s))
    return sorted(round(t, 3) for t, _ in chosen)


def action_times(ffmpeg: str, video: Path, k: int = 3) -> list[float]:
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(video), "-an", "-vf",
                        "scale=160:-2,select='gte(scene,0)',metadata=print:file=-", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return pick_peaks(parse_scene_scores(r.stdout), k)
