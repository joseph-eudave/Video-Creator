"""Engine-neutral timeline (M5): what the master is made of, in seconds, so any editor can rebuild it.

    build(...) -> dict written to build/<lang>/timeline.json

{"version": 1, "width", "height", "fps", "duration_s",
 "video":  [{"track": "V1", "path": "render.mp4", "at_s": 0, "dur_s": ...}],
 "audio":  [{"track": "A1-voice", "path": "voice/s01.wav", "at_s", "dur_s", "gain_db"}, ...],
 "stems":  {"voice": "stems/voice.wav", "demos": ..., "sfx": ..., "music": ...},   # pre-mixed, master gain
 "captions": "captions.srt" (burned into the render too), "markers": [{"at_s", "label"}],
 "master": "master.mp4", "loudness": {"lufs", "true_peak_dbfs"}}

Paths are relative to build/<lang>/ (or absolute for library files). Editors get two ways in: the stems
(4 audio tracks, exact levels, easiest to edit by ear) or the individual clips (every line and cue).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import audio


def _rel(p: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(p, base)).as_posix()
    except ValueError:                       # another drive on Windows
        return Path(p).as_posix()


def build(ffmpeg: str, b: Path, timing: dict, voice_dir: Path, demo_dir: Path | None, sfx: list,
          music: Path | None, mix: dict, video_info: dict, true_peak: float, script: dict | None = None,
          name: str | None = None) -> dict:
    segs, total = timing["segments"], timing["total_s"]
    clips = []
    for s in segs:
        w = voice_dir / f"{s['id']}.wav"
        d = min(audio._secs(w), s["speech_s"] + audio.TAIL)
        clips.append({"track": "A1-voice", "path": _rel(w, b), "at_s": round(s["start_s"] + audio.LEAD_IN, 3),
                      "dur_s": round(d, 3), "gain_db": round(mix["gain_db"], 2), "segment": s["id"]})
        if demo_dir and "demo_start_s" in s and (demo_dir / f"{s['id']}.wav").exists():
            clips.append({"track": "A2-demos", "path": _rel(demo_dir / f"{s['id']}.wav", b),
                          "at_s": round(s["start_s"] + s["demo_start_s"], 3), "dur_s": round(s["demo_s"], 3),
                          "segment": s["id"], "note": "level-matched to the voice in the stem"})
    for fx in sfx or []:
        clips.append({"track": "A3-sfx", "path": _rel(Path(fx["path"]), b), "at_s": float(fx["at_s"]),
                      "tag": fx.get("tag"), "rel_db": fx.get("rel_db")})
    if music:
        clips.append({"track": "A4-music", "path": _rel(music, b), "at_s": 0.0, "dur_s": total,
                      "note": "ducked under the voice and silent during demos in the stem"})
    by_id = {s["id"]: s for s in (script or {}).get("segments", [])}
    from . import segclips
    if segclips.joined(b, [s["id"] for s in segs]):        # scene by scene: one clip per scene on V1
        video = [{"track": "V1", "path": f"clips/{s['id']}.mp4", "at_s": round(s["start_s"], 3),
                  "dur_s": round(s["fit_s"], 3), "segment": s["id"]} for s in segs]
    else:
        video = [{"track": "V1", "path": "render.mp4", "at_s": 0.0, "dur_s": total,
                  "note": "Manim render, captions burned in"}]
    caption_lines = [{"start_s": round(s["start_s"] + audio.LEAD_IN, 3),
                      "end_s": round(s["start_s"] + audio.LEAD_IN + s["speech_s"] + 0.1, 3),
                      "text": by_id[s["id"]]["narration"].strip()} for s in segs if s["id"] in by_id]
    return {"version": 1, "name": name, "language": (script or {}).get("language"), "caption_lines": caption_lines,
            "width": video_info.get("width"), "height": video_info.get("height"),
            "fps": video_info.get("fps"), "duration_s": total,
            "video": video,
            "audio": clips,
            "stems": {k: f"stems/{v}" for k, v in (mix.get("stems") or {}).items()},
            "captions": "captions.srt" if (b / "captions.srt").exists() else None,
            "markers": [{"at_s": s["start_s"], "label": s["id"]} for s in segs],
            "master": "master.mp4", "loudness": {"lufs": mix.get("lufs"), "true_peak_dbfs": true_peak}}


def video_info(ffmpeg: str, video: Path) -> dict:
    import subprocess
    probe = (Path(ffmpeg).with_name("ffprobe.exe") if ffmpeg.lower().endswith(".exe") else Path(ffmpeg).with_name("ffprobe"))
    exe = str(probe) if probe.exists() else "ffprobe"
    try:
        out = subprocess.run([exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,r_frame_rate", "-of", "json", str(video)],
                             capture_output=True, text=True, timeout=30).stdout
        st = json.loads(out)["streams"][0]
        n, d = st["r_frame_rate"].split("/")
        return {"width": st["width"], "height": st["height"], "fps": round(float(n) / float(d), 3)}
    except Exception:                                                     # noqa: BLE001
        return {}
