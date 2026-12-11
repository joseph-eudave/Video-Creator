"""timeline.json -> OpenTimelineIO (.otio), so Kdenlive 25.04+ (File > Import > OpenTimelineIO) and other
editors (DaVinci Resolve, Premiere via plugins) can open the edit.

The file is plain OTIO JSON (schemas Timeline.1, Stack.1, Track.1, Clip.2, Gap.1, ExternalReference.1,
Marker.2), written here without the opentimelineio package so the render environment needs nothing new;
tests load it back with opentimelineio when that package is installed (CI installs it).

Two layouts (engines.editor.otio.mode):
  stems (default)  V1 render.mp4 + one audio track per stem (voice, demos, sfx, music) from 0 s, at the
                   master's levels: what you hear in Kdenlive is the master.
  clips            V1 render.mp4 + every voice line, demo, sound effect and the music bed as its own clip,
                   with gaps between. Levels are NOT carried (OTIO has no standard volume); each clip's
                   intended gain is kept in its metadata["sinwave"]. Overlapping clips go to extra tracks.
A marker per segment sits on the timeline. Media are absolute file:// URLs, as OTIO recommends.
"""

from __future__ import annotations

import json
import math
from pathlib import Path


def _rt(seconds: float, rate: float) -> dict:
    return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(rate), "value": float(round(seconds * rate))}


def _range(start: float, dur: float, rate: float) -> dict:
    return {"OTIO_SCHEMA": "TimeRange.1", "duration": _rt(dur, rate), "start_time": _rt(start, rate)}


def file_url(path: Path) -> str:
    """Absolute file:// URL; spaces and other characters are percent-encoded (Path.as_uri)."""
    return Path(path).resolve().as_uri()


def _clip(name: str, path: Path, dur: float, rate: float, meta: dict | None = None) -> dict:
    return {"OTIO_SCHEMA": "Clip.2", "metadata": {"sinwave": meta} if meta else {}, "name": name,
            "source_range": _range(0.0, dur, rate), "effects": [], "markers": [], "enabled": True, "color": None,
            "media_references": {"DEFAULT_MEDIA": {"OTIO_SCHEMA": "ExternalReference.1", "metadata": {}, "name": "",
                                                   "available_range": None, "available_image_bounds": None,
                                                   "target_url": file_url(path)}},
            "active_media_reference_key": "DEFAULT_MEDIA"}


def _gap(dur: float, rate: float) -> dict:
    return {"OTIO_SCHEMA": "Gap.1", "metadata": {}, "name": "", "source_range": _range(0.0, dur, rate),
            "effects": [], "markers": [], "enabled": True, "color": None}


def _track(name: str, kind: str, children: list) -> dict:
    return {"OTIO_SCHEMA": "Track.1", "metadata": {}, "name": name, "source_range": None, "effects": [],
            "markers": [], "enabled": True, "color": None, "children": children, "kind": kind}


def lanes(items: list[dict]) -> list[list[dict]]:
    """Place timed items {at_s, dur_s} on as few non-overlapping lanes as possible, in time order."""
    out: list[list[dict]] = []
    for it in sorted(items, key=lambda x: (x["at_s"], x["dur_s"])):
        for lane in out:
            last = lane[-1]
            if last["at_s"] + last["dur_s"] <= it["at_s"] + 1e-6:
                lane.append(it)
                break
        else:
            out.append([it])
    return out


def _sequence(lane: list[dict], rate: float) -> list:
    """Clips with gaps in between, in frames. A start is rounded up to the next frame, so a clip never starts
    early (a sound before its picture reads as a mistake; up to one frame late is not heard)."""
    children, frame = [], 0
    for it in lane:
        start = math.ceil(it["at_s"] * rate - 1e-6)
        if start > frame:
            children.append(_gap((start - frame) / rate, rate))
            frame = start
        n = max(1, round(it["dur_s"] * rate))
        children.append(_clip(it["name"], it["path"], n / rate, rate, it.get("meta")))
        frame += n
    return children


def build(tl: dict, b: Path, mode: str = "stems", seconds_of=None) -> dict:
    """The OTIO timeline as a dict. b = build/<lang>/ (timeline paths are relative to it).
    seconds_of(path) gives a file's length when timeline.json doesn't (sound effects); default reads WAVs."""
    rate = float(tl.get("fps") or 30)
    total = float(tl["duration_s"])
    b = Path(b)
    tracks = [_track("V1", "Video", [_clip("render", b / tl["video"][0]["path"], total, rate)])]
    if mode == "stems":
        for kind, rel in (tl.get("stems") or {}).items():
            tracks.append(_track(f"A {kind}", "Audio", [_clip(kind, b / rel, total, rate)]))
    elif mode == "clips":
        seconds_of = seconds_of or _wav_seconds
        groups: dict[str, list] = {}
        for c in tl.get("audio", []):
            p = Path(c["path"]) if Path(c["path"]).is_absolute() else b / c["path"]
            dur = c.get("dur_s") or seconds_of(p) or 0.5
            name = c.get("segment") or c.get("tag") or p.stem
            meta = {k: c[k] for k in ("gain_db", "rel_db", "note", "segment", "tag") if c.get(k) is not None}
            groups.setdefault(c["track"], []).append({"at_s": float(c["at_s"]), "dur_s": float(dur), "path": p,
                                                      "name": name, "meta": meta})
        for track in sorted(groups):
            for i, lane in enumerate(lanes(groups[track])):
                tracks.append(_track(track if i == 0 else f"{track} {i + 1}", "Audio", _sequence(lane, rate)))
    else:
        raise ValueError(f"otio mode must be stems or clips, not {mode!r}")
    markers = [{"OTIO_SCHEMA": "Marker.2", "metadata": {}, "name": m["label"], "color": "GREEN",
                "marked_range": _range(float(m["at_s"]), 0.0, rate), "comment": ""} for m in tl.get("markers", [])]
    return {"OTIO_SCHEMA": "Timeline.1", "metadata": {"sinwave": {"language": tl.get("language"),
                                                                    "width": tl.get("width"),
                                                                    "height": tl.get("height"), "mode": mode}},
            "name": tl.get("name") or b.parent.name, "global_start_time": None,
            "tracks": {"OTIO_SCHEMA": "Stack.1", "metadata": {}, "name": "tracks", "source_range": None,
                       "effects": [], "markers": markers, "enabled": True, "color": None, "children": tracks}}


def _wav_seconds(p: Path) -> float | None:
    import wave
    try:
        with wave.open(str(p)) as w:
            return w.getnframes() / w.getframerate()
    except (OSError, wave.Error, EOFError):
        return None


def write(tl: dict, b: Path, out: Path, mode: str = "stems") -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(build(tl, b, mode), indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    return out
