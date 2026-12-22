"""Scene-by-scene visuals: one clip per segment, joined into render.mp4.

A redo (a changed line, a new beat, a re-read take whose length changed) then re-renders only the segments it
touched; every other clip is reused. Each clip has a key: the hash of what decides its picture (the segment's
JSON, its timed length and demo timing, its caption words, its place in the lesson and the anchor around it, the
stage's parameters and the code that draws it). Keys live in build/<lang>/clips/<sid>.json next to <sid>.mp4.

Lessons with their own scene.py still render whole (their scene may carry state across segments).
Off switch: engines.visuals.per_segment false.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import cache


def enabled(cfg: dict) -> bool:
    return bool(((cfg.get("engines") or {}).get("visuals") or {}).get("per_segment", True))


def anchor_ids(script: dict) -> set[str]:
    """Segment ids that show the lesson's anchor object (visuals/beats.anchor_range, the scene's own rule)."""
    from visuals import beats
    return beats.anchor_range(script)[1]


def keys(script: dict, timing: dict | None, words: dict | None, params: dict, code: list[Path],
         demo_wavs: dict[str, list[Path]] | None = None) -> dict[str, str]:
    """{segment id: key}. Changing one segment's line, beat or length changes only its own key (and, for the
    anchor, the neighbours whose held/entering anchor depends on it)."""
    segs = script.get("segments", [])
    tim = {t["id"]: t for t in (timing or {}).get("segments", [])}
    held = anchor_ids(script)
    title = (script.get("ui") or {}).get("title") or script.get("title", "")
    code_key = cache.key("visuals-code", {}, code)
    out = {}
    for n, s in enumerate(segs):
        sid = s["id"]
        prev = segs[n - 1]["id"] if n else None
        t = tim.get(sid, {})
        p = {"seg": s, "fit_s": t.get("fit_s", s.get("fit_s", s.get("duration_s"))),
             "demo": [t.get("demo_start_s"), t.get("demo_s")], "words": (words or {}).get(sid),
             "n": n + 1, "total": len(segs), "title": title, "anchor": script.get("anchor") if sid in held else None,
             "anchor_held": bool(prev in held and sid in held), "params": params, "code": code_key}
        out[sid] = cache.key("visuals-seg", p, (demo_wavs or {}).get(sid, []))
    return out


def stale(clips: Path, want: dict[str, str]) -> list[str]:
    """Segments whose clip is missing or was made with another key, in script order."""
    out = []
    for sid, k in want.items():
        rec = _read(clips / f"{sid}.json")
        mp4 = clips / f"{sid}.mp4"
        if rec.get("key") != k or not mp4.exists() or rec.get("mp4") != cache.file_hash(mp4):
            out.append(sid)
    return out


def record(clips: Path, sid: str, k: str, fallbacks: list[dict]) -> None:
    mp4 = clips / f"{sid}.mp4"
    (clips / f"{sid}.json").write_text(json.dumps({"key": k, "mp4": cache.file_hash(mp4), "fallbacks": fallbacks},
                                                  indent=1, ensure_ascii=False), encoding="utf-8")


def fallbacks(clips: Path, ids: list[str]) -> list[dict]:
    """What fell back to text in each clip, kept with the clip so a reused clip still counts."""
    out = []
    for sid in ids:
        out += _read(clips / f"{sid}.json").get("fallbacks") or []
    return out


def prune(clips: Path, ids: list[str]) -> list[str]:
    """Remove clips of segments the script no longer has (made by this stage, never hand-edited)."""
    gone = []
    keep = set(ids)
    for f in clips.glob("*.json"):
        if f.stem not in keep and f.stem != "joined":             # joined.json: the record of the last join
            for x in (f, f.with_suffix(".mp4")):
                x.unlink(missing_ok=True)
            gone.append(f.stem)
    return sorted(gone)


def concat_list(clips: Path, ids: list[str]) -> str:
    """The FFmpeg concat demuxer's list: one `file` line per clip, in order, quotes escaped."""
    lines = []
    for sid in ids:
        p = (clips / f"{sid}.mp4").resolve().as_posix().replace("'", r"'\''")
        lines.append(f"file '{p}'")
    return "\n".join(lines) + "\n"


def check_length(sid: str, got: float, want: float | None) -> None:
    """A scene shorter than its narration pulls every later picture ahead of the voice: stop, don't join it."""
    if want and got and got < want - 0.5:
        raise RuntimeError(f"{sid}: the rendered scene lasts {got:.2f} s, its narration needs {want:.2f} s")


def join(ffmpeg: str, clips: Path, ids: list[str], out: Path, reencode: list[str] | None = None, log=print) -> Path:
    """Clips -> one video. Stream copy when every clip came straight from Manim (same codec and settings);
    `reencode` (encoder args) when some clips were re-encoded with overlays, so the joins stay clean."""
    lst = clips / "concat.txt"
    lst.write_text(concat_list(clips, ids), encoding="utf-8")
    tmp = out.with_name(out.stem + ".joining.mp4")
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
    cmd += (["-an", *reencode] if reencode else ["-an", "-c", "copy"]) + [str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"joining {len(ids)} clips failed: {(r.stderr or '').strip()[-400:]}")
    tmp.replace(out)
    (clips / "joined.json").write_text(json.dumps({"ids": ids, "render": cache.file_hash(out)}), encoding="utf-8")
    log(f"joined {len(ids)} segment clips -> {out.name}")
    return out


def joined(b: Path, ids: list[str]) -> bool:
    """render.mp4 in build dir `b` is the join of these clips (made scene by scene, not since rendered whole)."""
    rec = _read(b / "clips" / "joined.json")
    return rec.get("ids") == ids and rec.get("render") == cache.file_hash(b / "render.mp4") and \
        all((b / "clips" / f"{sid}.mp4").exists() for sid in ids)


def _read(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
