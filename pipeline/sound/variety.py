"""Variety for sound effects: no sound file plays twice in one video.

The sfx stage asks for one sound per occurrence of a tag (every transition whoosh, every "pop" cue). This
module turns a small pool of sounds for a tag (a few library files, a few generated takes, or one built-in
sound) into as many DIFFERENT files as the video needs:

    take_seed(lesson, tag, k)    a fresh seed per lesson, tag and take (so two videos never share a take)
    vary(src, out, seed)         a small variation of a sound: pitch +-0.8 semitone, gain +-1.5 dB, a gentle
                                 tone tilt and a little shorter or longer; written with a copy of the
                                 source's licence sidecar (a variation is the same sound, same licence)
    assign(pools, counts, ...)   occurrence -> file, rotating through the pool and adding variations when
                                 the pool runs out; two neighbours never use the same source

Pure numpy, so it runs (and is tested) with no GPU, no network and no model.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

# How far a variation may move a sound. Small on purpose: it should sound like another take of the same
# effect, not a different effect. Tested in tests/test_sfx_variety.py.
PITCH_SEMITONES = 0.8
GAIN_DB = 1.5
TILT_DB = 2.0


def take_seed(salt: str, tag: str, k: int) -> int:
    """A stable seed (0..2**31-1) for take k of a tag in one lesson: the same lesson rebuilds the same takes,
    another lesson gets other ones."""
    return int(hashlib.sha256(f"{salt}|{tag}|{k}".encode()).hexdigest()[:8], 16) & 0x7FFFFFFF


def _read(path: Path, ffmpeg: str | None) -> tuple[np.ndarray, int]:
    """(channels, samples) float64 in -1..1 and the sample rate. WAV directly; other formats through ffmpeg."""
    try:
        with wave.open(str(path)) as w:
            sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
            raw = w.readframes(w.getnframes())
        if sw in (2, 4):
            x = np.frombuffer(raw, dtype={2: "<i2", 4: "<i4"}[sw]).astype(np.float64) / (2 ** (8 * sw - 1))
            return x.reshape(-1, ch).T, sr
        if sw == 3:
            b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
            v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
            v = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / (1 << 23)
            return v.reshape(-1, ch).T, sr
    except (wave.Error, EOFError):
        pass                                     # float WAV, FLAC, MP3...: let ffmpeg decode it
    if not ffmpeg:
        raise RuntimeError(f"cannot read {path.name} without ffmpeg")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "x.wav"
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(path), "-c:a", "pcm_s16le", str(tmp)],
                       check=True, capture_output=True, timeout=60)
        return _read(tmp, None)


def _write(path: Path, x: np.ndarray, sr: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(np.atleast_2d(x), -1, 1) * 32767).astype("<i2").T.copy()
    tmp = path.with_name(path.stem + ".tmp.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    tmp.replace(path)


def _tilt(x: np.ndarray, sr: int, db: float) -> np.ndarray:
    """Gentle tone tilt: +db lifts the highs / -db lifts the lows, by a smooth shelf around 1.5 kHz (FFT)."""
    n = x.shape[-1]
    if abs(db) < 1e-6 or n < 2:
        return x
    f = np.fft.rfftfreq(n, 1 / sr)
    hi = f / (f + 1500.0)                                  # 0 at DC, towards 1 in the highs
    w = 1 + (10 ** (abs(db) / 20) - 1) * (hi if db > 0 else 1 - hi)
    return np.fft.irfft(np.fft.rfft(x, axis=-1) * w, n=n, axis=-1)


def vary_array(x: np.ndarray, sr: int, seed: int) -> np.ndarray:
    """The variation itself, on an array; same peak level as the source plus/minus GAIN_DB."""
    rng = np.random.default_rng(seed)
    semis = float(rng.uniform(-PITCH_SEMITONES, PITCH_SEMITONES))
    gain = float(rng.uniform(-GAIN_DB, GAIN_DB))
    tilt = float(rng.uniform(-TILT_DB, TILT_DB))
    x = np.atleast_2d(np.asarray(x, dtype=np.float64))
    ratio = 2 ** (semis / 12)                              # >1 = higher and shorter (tape-style resample)
    n = x.shape[-1]
    m = max(2, int(round(n / ratio)))
    src = np.linspace(0, n - 1, m)
    y = np.vstack([np.interp(src, np.arange(n), ch) for ch in x])
    y = _tilt(y, sr, tilt)
    peak_in = float(np.max(np.abs(x))) or 1.0
    peak_out = float(np.max(np.abs(y))) or 1.0
    y = y * (peak_in / peak_out) * 10 ** (gain / 20)
    fade = min(y.shape[-1], int(sr * 0.004))               # no click at the end of a shortened take
    if fade > 1:
        y[:, -fade:] *= np.linspace(1, 0, fade)
    return np.clip(y, -1, 1)


def vary(src: Path, out: Path, seed: int, ffmpeg: str | None = None, licence: dict | None = None) -> Path:
    """Write a variation of src to out (16-bit WAV) with a licence sidecar: the source's own sidecar if it
    has one, else `licence` (what the library index says about the source), marked as a variation."""
    src, out = Path(src), Path(out)
    x, sr = _read(src, ffmpeg)
    _write(out, vary_array(x, sr, seed), sr)
    side = src.with_name(src.name + ".licence.json")
    meta = {}
    if side.exists():
        try:
            meta = json.loads(side.read_text(encoding="utf-8-sig"))
        except ValueError:
            meta = {}
    if not meta and licence:
        meta = dict(licence)
    if meta:
        meta = {**meta, "variation_of": str(src), "variation_seed": int(seed),
                "note": "pitch/gain/tone variation of the source made by pipeline/sound/variety.py; same licence"}
        out.with_name(out.name + ".licence.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return out


def copy_with_sidecar(src: Path, out: Path) -> Path:
    shutil.copy2(src, out)
    side = Path(src).with_name(Path(src).name + ".licence.json")
    if side.exists():
        shutil.copy2(side, Path(out).with_name(Path(out).name + ".licence.json"))
    return Path(out)


def plan_occurrences(pool: list[str], count: int, salt: str, tag: str) -> list[tuple[str, int | None]]:
    """For `count` occurrences of a tag: (source path, variation seed or None for the source as is).

    The pool is shuffled per lesson, used once each, then reused only as variations with fresh seeds, so
    every occurrence is a different file. Neighbours never share a source when the pool has 2 or more."""
    if not pool or count <= 0:
        return []
    order = list(dict.fromkeys(pool))
    rng = np.random.default_rng(take_seed(salt, tag, -1))
    rng.shuffle(order)
    plan: list[tuple[str, int | None]] = []
    for i in range(count):
        s = order[i % len(order)]
        plan.append((s, None if i < len(order) else take_seed(salt, tag, 1000 + i)))
    return plan
