"""Music beat grid for sound effects: a cue that falls close to a beat of the music bed moves onto the beat.

    grid(music.wav)          beat and downbeat times: Beat This! (MIT) when installed, else librosa (ISC),
                             else None (no snapping; the build goes on and says so)
    snap(occurrences, beats) moves each effect start to the nearest beat when it is within window_s (default
                             0.12 s), never earlier than its segment start, never onto speech it was not on before.
                             Cues tied to a spoken word (on_word) stay on the word: the voice wins over the music.

Config (config/pipeline.json -> audio.sfx.beat_snap): {"enabled": true, "window_s": 0.12, "transitions": "downbeat"}
transitions: "downbeat" snaps transition whooshes to bar starts, "beat" to any beat, "off" leaves them.
The grid is cached next to the bed as music.beats.json (remade when music.wav changes).
"""

from __future__ import annotations

import json
from bisect import bisect_left
from pathlib import Path


def _beat_this(wav: Path):
    from beat_this.inference import File2Beats                         # type: ignore
    f2b = File2Beats(checkpoint_path="final0", device="cpu", dbn=False)
    b, d = f2b(str(wav))
    return [round(float(t), 3) for t in b], [round(float(t), 3) for t in d], "beat_this"


def _librosa(wav: Path):
    import librosa                                                      # type: ignore
    y, sr = librosa.load(str(wav), sr=None, mono=True)
    _, frames = librosa.beat.beat_track(y=y, sr=sr, units="frames", hop_length=512)
    b = [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr, hop_length=512)]
    return b, b[::4], "librosa"


def grid(wav: Path, cache: bool = True) -> dict | None:
    wav = Path(wav)
    if not wav.exists():
        return None
    side = wav.with_suffix(".beats.json")
    stamp = [wav.stat().st_size, round(wav.stat().st_mtime, 3)]
    if cache and side.exists():
        old = json.loads(side.read_text(encoding="utf-8"))
        if old.get("stamp") == stamp:
            return old
    for fn in (_beat_this, _librosa):
        try:
            beats, down, engine = fn(wav)
        except Exception:                                               # noqa: BLE001 - try the next engine
            continue
        if len(beats) >= 4:
            res = {"engine": engine, "beats": beats, "downbeats": down, "stamp": stamp}
            if cache:
                side.write_text(json.dumps(res), encoding="utf-8")
            return res
    return None


def nearest(t: float, beats: list[float]) -> float | None:
    if not beats:
        return None
    i = bisect_left(beats, t)
    cands = [beats[j] for j in (i - 1, i) if 0 <= j < len(beats)]
    return min(cands, key=lambda b: abs(b - t))


def snap(occ: list[dict], g: dict | None, window_s: float = 0.12, transitions: str = "downbeat",
         floors: dict | None = None) -> tuple[list[dict], int]:
    """Moves effect starts onto beats in place. floors: why -> earliest allowed time (segment start).
    Returns (occurrences, how many moved)."""
    if not g or not g.get("beats"):
        return occ, 0
    moved = 0
    for o in occ:
        if o.get("on_word"):
            continue
        is_tr = o.get("why") == "transition"
        if is_tr and transitions == "off":
            continue
        grid_t = g.get("downbeats") if is_tr and transitions == "downbeat" and g.get("downbeats") else g["beats"]
        b = nearest(float(o["at_s"]), grid_t)
        if b is None or abs(b - o["at_s"]) > window_s or abs(b - o["at_s"]) < 0.005:
            continue
        floor = (floors or {}).get(o.get("why"), 0.0)
        if b < floor:
            continue
        o["beat_from_s"] = o["at_s"]
        o["at_s"] = round(b, 3)
        moved += 1
    return occ, moved
