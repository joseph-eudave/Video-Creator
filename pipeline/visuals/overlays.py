"""Overlay layer: finished clips (EffectCraft titles, Blender turntables) laid over the Manim render.

The scene leaves the beat area empty for a "title" or "object" beat and writes where and when the clip goes
(VC_OVERLAYS: [{"sid", "kind", "t0", "t1", "x", "y", "w", "h"}] in pixels of the render). After the render, the
visuals stage joins those placements with the clips it prepared (assets manifest "overlays": {sid: clip}) and
ffmpeg composites them in one pass: each clip is scaled to fit its box, centred, faded in and out, and looped when
it is a turntable. Without any placement the render is left as it is.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

FADE = 0.3


def jobs(placements: list[dict], clips: dict) -> list[dict]:
    """Placements that have a clip, in time order, each merged with its clip."""
    out = []
    for p in placements:
        c = clips.get(p.get("sid"))
        if c and float(p["t1"]) - float(p["t0"]) > 0.2 and p["w"] > 8 and p["h"] > 8:
            out.append({**c, **p})
    return sorted(out, key=lambda j: j["t0"])


def filter_graph(jobs_: list[dict]) -> str:
    parts, last = [], "0:v"
    for i, j in enumerate(jobs_, start=1):
        dur = float(j["t1"]) - float(j["t0"])
        w, h = int(j["w"]) // 2 * 2, int(j["h"]) // 2 * 2
        hold = "" if j.get("loop") else f"tpad=stop_mode=clone:stop_duration={dur:.3f},"     # never blank early
        fade_out = max(0.0, dur - FADE)
        parts.append(f"[{i}:v]format=rgba,scale={w}:{h}:force_original_aspect_ratio=decrease,"
                     f"{hold}trim=duration={dur:.3f}," + ("" if j.get("cold") else f"fade=t=in:st=0:d={FADE}:alpha=1,") +
                     f"fade=t=out:st={fade_out:.3f}:d={FADE}:alpha=1,setpts=PTS-STARTPTS+{float(j['t0']):.3f}/TB[o{i}]")
        x = f"{int(j['x'])}+({w}-overlay_w)/2"
        y = f"{int(j['y'])}+({h}-overlay_h)/2"
        out = f"v{i}"
        parts.append(f"[{last}][o{i}]overlay=x={x}:y={y}:eof_action=pass:"
                     f"enable='between(t,{float(j['t0']):.3f},{float(j['t1']):.3f})'[{out}]")
        last = out
    return ";".join(parts) + (f";[{last}]null[vout]" if jobs_ else "")


def command(ffmpeg: str, base: Path, jobs_: list[dict], out: Path, video_args: list[str]) -> list[str]:
    cmd = [ffmpeg, "-y", "-v", "error", "-i", str(base)]
    for j in jobs_:
        if j.get("loop"):
            cmd += ["-stream_loop", "-1"]
        cmd += ["-framerate", str(j.get("fps", 30))]
        if j.get("start_number") is not None:
            cmd += ["-start_number", str(j["start_number"])]
        cmd += ["-i", str(j["frames"])]
    cmd += ["-filter_complex", filter_graph(jobs_), "-map", "[vout]", "-map", "0:a?", *video_args,
            "-c:a", "copy", "-movflags", "+faststart", str(out)]
    return cmd


def composite(ffmpeg: str, base: Path, placements_file: Path, clips: dict, out: Path, video_args: list[str],
              log=print) -> Path:
    """The render with its overlays (out), or base unchanged when there is nothing to lay over it."""
    try:
        placements = json.loads(Path(placements_file).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return base
    js = jobs(placements, clips)
    if not js:
        return base
    r = subprocess.run(command(ffmpeg, base, js, out, video_args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode or not out.exists():
        log(f"overlays: compositing failed, keeping the plain render ({(r.stderr or '').strip()[-300:]})")
        return base
    log(f"overlays: {len(js)} clip(s) laid over the render ({', '.join(j['sid'] + ' ' + j['kind'] for j in js)})")
    return out
