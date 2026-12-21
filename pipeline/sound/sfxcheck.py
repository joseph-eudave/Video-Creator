"""Checks for generated sound effects: ask the generator for a length it was trained on, trim to the length we
want, and refuse a take that came out as full-scale noise.

Why (2026-12-20, BUGS.md "Sound effects sound like harsh noise"): Stable Audio 3 Small-SFX was trained with
whole-second durations (stable_audio_3/data/utils.py: seconds_total = ceil(samples / rate)). Asked for 0.5, 0.6,
0.7, 0.75, 1.1, 1.2, 1.25, 1.3, 1.8 or 2.2 s it returned clipped white noise at about -1.5 dBFS RMS, whatever the
prompt or seed; at 1, 2 and 3 s it returned the sound asked for. Every whoosh (1.2 s) and pop (0.6 s) of Topic 1
was such noise: 416 of the 428 effects in the ten videos.

    model_seconds(want)   the length to ask the generator for: whole seconds, at least 1
    finish(x, sr, want)   trim a take to the wanted length with a short fade-out (no click at the cut)
    broken(x, sr)         why a take is unusable (clipped, or full-scale noise), or None when it is fine
    broken_file(path)     the same for a 16-bit WAV on disk
    harsh(x, sr, tag)     why a clean take still sounds harsh (shrill highs, a piercing ringing tone), or None
    harsh_file(path, tag) the same for a 16-bit WAV on disk
    soften(x, sr)         a gentle zero-phase low-pass that tames the highs of a harsh take

Why harsh (2026-12-20, BUGS.md "Stable Audio chime sounds harsh"): the test chime passed the noise and clipping
checks but sounded harsh. 90 % of its energy was above 8 kHz, and one partial at 12.6 kHz held 48 % on its own;
"a single bright gentle chime" makes such takes on some seeds. Calibrated on 42 takes of every configured prompt
(3 seeds each): no rise, whoosh, click, pop or impact went over 37 % above 8 kHz or 4 % in one high tone.

Pure numpy and the standard library, so it runs in the Stable Audio venv and in the tests with no GPU or model.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

CLIP_LEVEL = 0.99          # a sample at or over this is counted as clipped
CLIP_SHARE = 0.02          # more than 2 % clipped samples: the take is broken (the noise takes had 60-75 %)
NOISE_RMS_DB = -12.0       # louder than this RMS (good takes measured -16 to -43 dBFS) ...
NOISE_FLATNESS = 0.4       # ... with a spectrum this flat (white noise ~0.6-0.75, real effects < 0.25) = noise
FADE_S = 0.08              # fade-out at the trim point
HARSH_FROM_HZ = 8000.0     # "highs": the band where shrill and sibilant energy sits
HARSH_SHARE = 0.45         # more of the energy than this above HARSH_FROM_HZ: harsh (noisy effects reach ~0.37)
HARSH_SHARE_TAG = {"chime": 0.15}   # tonal tags: a chime should ring in the mids (the good prompts: < 0.01)
RING_FROM_HZ = 6000.0      # a single tone above this ...
RING_SHARE = 0.05          # ... holding more of the energy than this (within +-50 Hz): a piercing ringing tone
SOFTEN_HZ = 7000.0         # soften(): corner of the low-pass, 12 dB per octave above it


def model_seconds(want: float) -> float:
    """Whole seconds, at least 1: the durations the model was trained on."""
    return float(max(1, math.ceil(float(want) - 1e-6)))


def _2d(x) -> np.ndarray:
    return np.atleast_2d(np.asarray(x, dtype=np.float64))


def finish(x, sr: int, want: float) -> np.ndarray:
    """(channels, samples) trimmed to `want` seconds, with a fade-out of up to FADE_S (a quarter of the take
    at most) when something was cut off."""
    y = _2d(x).copy()
    n = max(1, int(round(float(want) * sr)))
    if y.shape[-1] > n:
        y = y[:, :n]
        fade = min(int(FADE_S * sr), n // 4)
        if fade > 1:
            y[:, -fade:] *= np.linspace(1.0, 0.0, fade)
    return y


def _flatness(m: np.ndarray) -> float:
    s = np.abs(np.fft.rfft(m * np.hanning(len(m)))) + 1e-12
    return float(np.exp(np.mean(np.log(s))) / np.mean(s))


def broken(x, sr: int = 44100) -> str | None:
    """Why the take cannot be used, or None. Clipped: more than CLIP_SHARE of the samples at full scale.
    Noise: loud (RMS over NOISE_RMS_DB) and spectrally flat (over NOISE_FLATNESS), the failure seen from
    Stable Audio 3 at lengths it was not trained on."""
    y = _2d(x)
    if y.size == 0:
        return "empty"
    clipped = float(np.mean(np.abs(y) >= CLIP_LEVEL))
    if clipped > CLIP_SHARE:
        return f"clipped ({clipped:.0%} of samples at full scale)"
    m = y.mean(axis=0)
    rms_db = 20 * math.log10(float(np.sqrt(np.mean(y ** 2))) + 1e-12)
    if rms_db > NOISE_RMS_DB and len(m) >= 256:
        flat = _flatness(m)
        if flat > NOISE_FLATNESS:
            return f"full-scale noise (RMS {rms_db:.1f} dBFS, flatness {flat:.2f})"
    return None


def _power(m: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    s = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    return s, np.fft.rfftfreq(len(m), 1.0 / sr)


def harsh_metrics(x, sr: int = 44100) -> dict | None:
    """The numbers harsh() judges: share of the energy above HARSH_FROM_HZ (`highs`) and the strongest tone
    above RING_FROM_HZ (`ring` share, `ring_hz`). None for a sound too short or silent to judge. Stored in the
    sound library's sidecars so a library file is judged per tag without reading it again."""
    y = _2d(x)
    m = y.mean(axis=0)
    if len(m) < 256:
        return None
    s, f = _power(m, sr)
    total = float(s.sum())
    if total <= 1e-12:
        return None
    out = {"highs": round(float(s[f > HARSH_FROM_HZ].sum()) / total, 4), "ring": 0.0, "ring_hz": 0.0}
    band = f > RING_FROM_HZ
    if band.any():
        i = int(np.argmax(np.where(band, s, 0.0)))
        out["ring"] = round(float(s[np.abs(f - f[i]) <= 50].sum()) / total, 4)
        out["ring_hz"] = round(float(f[i]), 1)
    return out


def harsh_from(m: dict | None, tag: str | None = None) -> str | None:
    """harsh() on stored harsh_metrics(): the same limits, per tag."""
    if not m:
        return None
    limit = HARSH_SHARE_TAG.get(str(tag or "").lower(), HARSH_SHARE)
    if m.get("highs", 0.0) > limit:
        return f"harsh highs ({m['highs']:.0%} of the energy above {HARSH_FROM_HZ / 1000:.0f} kHz, limit {limit:.0%})"
    if m.get("ring", 0.0) > RING_SHARE:
        return f"piercing ringing tone ({m['ring']:.0%} of the energy at {m['ring_hz'] / 1000:.1f} kHz)"
    return None


def harsh(x, sr: int = 44100, tag: str | None = None) -> str | None:
    """Why a take that is not broken still sounds harsh, or None. Too much energy above HARSH_FROM_HZ
    (HARSH_SHARE, or the stricter HARSH_SHARE_TAG for tonal tags), or one tone above RING_FROM_HZ holding
    more than RING_SHARE of the energy (a piercing, sibilant ring). Library sounds are judged the same way
    (sound/sfximport.py stores harsh_metrics(); sound/sfxlib.py applies harsh_from() per tag)."""
    return harsh_from(harsh_metrics(x, sr), tag)


def soften(x, sr: int, corner_hz: float = SOFTEN_HZ) -> np.ndarray:
    """(channels, samples) through a gentle zero-phase low-pass: 12 dB per octave above corner_hz, nothing
    changed well below it. For a take that is harsh only in its highs."""
    y = _2d(x)
    n = y.shape[-1]
    f = np.fft.rfftfreq(n, 1.0 / sr)
    g = 1.0 / np.sqrt(1.0 + (f / float(corner_hz)) ** 4)
    return np.fft.irfft(np.fft.rfft(y, axis=-1) * g, n=n, axis=-1)


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """(channels, samples) in -1..1 and the rate, for 16-bit WAV (what the generators write)."""
    with wave.open(str(path)) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sw != 2:
        raise ValueError(f"{Path(path).name}: {8 * sw}-bit WAV, expected 16-bit")
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return x.reshape(-1, ch).T, sr


def broken_file(path: Path) -> str | None:
    """broken() for a WAV file; a file that cannot be read counts as broken."""
    try:
        x, sr = read_wav(Path(path))
    except Exception as ex:                                          # noqa: BLE001
        return f"unreadable ({str(ex)[:80]})"
    return broken(x, sr)


def harsh_file(path: Path, tag: str | None = None) -> str | None:
    """harsh() for a WAV file; a file that cannot be read is left to broken_file()."""
    try:
        x, sr = read_wav(Path(path))
    except Exception:                                                # noqa: BLE001
        return None
    return harsh(x, sr, tag)
