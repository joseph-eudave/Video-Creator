"""Test sounds for explainer clips, made with numpy (no files, no licences).

Each preset fills a window of a given length; ``place`` puts presets into one track.
A plan can also use its own WAV (narration or music from Video-Creator) instead.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000

PRESETS = {
    "drums_and_voice": "three drum hits, then a sung note (good for microphones)",
    "bass_beat": "a steady kick drum beat, two hits a second (good for speakers and woofers)",
    "tone": "one steady hum that fades in and out (good for anything that vibrates evenly)",
    "sweep": "a tone that slides from low to high (shows a part reacting to pitch)",
    "voice": "a sung note with vibrato",
}


def _kick(sr=SR):
    d = np.arange(int(0.6 * sr)) / sr
    f = 45 + 75 * np.exp(-d * 18)
    k = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-d * 7)
    k[: int(0.004 * sr)] += np.random.default_rng(1).normal(0, 0.4, int(0.004 * sr))
    return k


def _note(dur, sr=SR, f0=196.0):
    d = np.arange(int(dur * sr)) / sr
    f = f0 * (1 + 0.012 * np.sin(2 * np.pi * 5.2 * d))
    phase = 2 * np.pi * np.cumsum(f) / sr
    y = np.zeros_like(d)
    for h in range(1, 16):
        fh = f0 * h
        w = math.exp(-((fh - 750) / 260) ** 2) + 0.6 * math.exp(-((fh - 1150) / 300) ** 2) + 0.25 / h
        y += w * np.sin(h * phase)
    env = np.minimum(1, d / 0.12) * np.minimum(1, np.maximum(0, dur - d) / 0.35)
    return y / max(1e-9, np.abs(y).max()) * env


def _fade(y, sr=SR, s=0.15):
    n = min(len(y) // 2, int(s * sr))
    if n:
        r = np.linspace(0, 1, n)
        y[:n] *= r
        y[-n:] *= r[::-1]
    return y


def preset(name: str, seconds: float, sr: int = SR) -> np.ndarray:
    """The preset sound, ``seconds`` long, peak 1."""
    n = max(1, int(seconds * sr))
    y = np.zeros(n)

    def add(at, sig):
        i = int(at * sr)
        if i >= n:
            return
        j = min(n, i + len(sig))
        y[i:j] += sig[: j - i]

    if name == "drums_and_voice":
        for k, at in enumerate((0.3, 1.0, 1.7)):
            add(at, _kick(sr) * (0.9 - 0.1 * k))
        if seconds > 2.7:
            add(2.5, _note(min(2.0, seconds - 2.6), sr) * 0.55)
    elif name == "bass_beat":
        at, k = 0.2, 0
        while at < seconds - 0.1:
            add(at, _kick(sr) * (0.9 if k % 2 == 0 else 0.7))
            at, k = at + 0.5, k + 1
    elif name == "tone":
        d = np.arange(n) / sr
        y = _fade(np.sin(2 * np.pi * 110 * d) + 0.3 * np.sin(2 * np.pi * 220 * d), sr, 0.4)
    elif name == "sweep":
        d = np.arange(n) / sr
        f = 60 * (2000 / 60) ** (d / max(1e-6, seconds))
        y = _fade(np.sin(2 * np.pi * np.cumsum(f) / sr), sr, 0.2)
    elif name == "voice":
        add(0.1, _note(max(0.3, seconds - 0.2), sr))
    else:
        raise ValueError(f"unknown sound '{name}'; sounds: {sorted(PRESETS)}")
    return y / max(1e-9, np.abs(y).max())


def place(total_s: float, windows: list[tuple[float, float, str]], sr: int = SR) -> np.ndarray:
    """One track ``total_s`` long with each (start, end, preset) window filled; peak 0.85."""
    y = np.zeros(int(total_s * sr))
    for a, b, name in windows:
        s = preset(name, b - a, sr)
        i = int(a * sr)
        j = min(len(y), i + len(s))
        y[i:j] += s[: j - i]
    m = np.abs(y).max()
    return y / m * 0.85 if m > 0 else y


def write_wav(path: Path, y: np.ndarray, sr: int = SR) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def read_any(src: Path, total_s: float, sr: int = SR) -> np.ndarray:
    """Read any audio file (through ffmpeg) as mono ``sr`` samples, cut or padded to ``total_s``."""
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found")
    p = subprocess.run([ff, "-v", "error", "-i", str(src), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    y = np.frombuffer(p.stdout, "<i2").astype(np.float64) / 32767
    n = int(total_s * sr)
    return np.pad(y[:n], (0, max(0, n - len(y))))


def envelope(y: np.ndarray, sr: int, frames: int, fps: int) -> np.ndarray:
    """Loudness per video frame, 0..1: RMS over each frame, fast rise, ~0.15 s fall."""
    per = sr // fps
    rms = np.array([np.sqrt(np.mean(y[i * per:(i + 1) * per] ** 2)) if i * per < len(y) else 0.0
                    for i in range(frames)])
    out = np.zeros(frames)
    fall = math.exp(-1 / (0.15 * fps))
    for i, v in enumerate(rms):
        out[i] = max(v, (out[i - 1] if i else 0) * fall)
    return out / max(1e-9, out.max())
