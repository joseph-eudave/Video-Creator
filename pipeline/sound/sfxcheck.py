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
