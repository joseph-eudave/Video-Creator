#!/usr/bin/env python3
"""audio -> analysis/features.json

    python tools/features.py music/bed.wav analysis/features.json

Exits 5 when the analysis stack is not installed, with a JSON body naming
what is missing. Never writes a partial features.json.
"""

from __future__ import annotations

import datetime
import json
import sys


def _fail(detail: str) -> int:
    print(json.dumps({"error": "MISSING_DEP", "detail": detail}))
    return 5


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(json.dumps({"error": "USAGE", "detail": "features.py <in.wav> <out.json>"}))
        return 2
    src, dst = argv[1], argv[2]

    try:
        import librosa
        import numpy as np
    except ImportError as exc:  # noqa: BLE001
        return _fail(f"librosa/numpy unavailable: {exc}")

    y, sr = librosa.load(src, sr=None, mono=True)
    duration = float(len(y) / sr)
    hop = 512

    # Beat tracking: Beat This! when present, librosa otherwise. The fallback is
    # deliberately loud in the output so nobody mistakes one for the other.
    engine, beats, downbeats, confidence = "librosa.beat", [], [], 0.55
    try:
        from beat_this.inference import File2Beats  # type: ignore

        f2b = File2Beats(checkpoint_path="final0", device="cpu", dbn=False)
        beats_t, downbeats_t = f2b(src)
        beats = [round(float(t), 3) for t in beats_t]
        downbeats = [round(float(t), 3) for t in downbeats_t]
        engine, confidence = "beat_this-1.1", 0.92
    except Exception:  # noqa: BLE001 - any failure means fall back, not crash
        tempo, frames = librosa.beat.beat_track(y=y, sr=sr, units="frames", hop_length=hop)
        beats = [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr, hop_length=hop)]
        downbeats = beats[::4]
        bpm_est = float(np.atleast_1d(tempo)[0])
        spread = float(np.std(np.diff(beats))) if len(beats) > 2 else 0.05
        confidence = max(0.2, min(0.9, 1.0 - spread * 4))

    if len(beats) > 2:
        intervals = np.diff(np.array(beats))
        bpm = float(60.0 / np.median(intervals))
    else:
        bpm = float(np.atleast_1d(librosa.beat.tempo(y=y, sr=sr))[0])

    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    onsets = librosa.onset.onset_detect(y=y, sr=sr, hop_length=hop, units="time")
    stft = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

    def band(lo: float, hi: float) -> list[float]:
        mask = (freqs >= lo) & (freqs < hi)
        return [round(float(v), 4) for v in stft[mask].mean(axis=0)[:: max(1, len(stft[0]) // 200)]]

    loudness = {}
    try:
        import pyloudnorm as pyln  # type: ignore

        meter = pyln.Meter(sr)
        loudness["integrated_lufs"] = round(float(meter.integrated_loudness(y)), 2)
        loudness["true_peak_dbfs"] = round(float(20 * np.log10(max(1e-9, float(np.max(np.abs(y)))))), 2)
    except Exception:  # noqa: BLE001
        loudness = {}

    payload = {
        "version": "1.0",
        "source": src.replace("\\", "/"),
        "sample_rate": int(sr),
        "duration_s": round(duration, 2),
        "tempo": {"bpm": round(bpm, 2), "confidence": round(confidence, 2), "engine": engine},
        "beat_grid": {
            "times_s": beats,
            "downbeats_s": downbeats,
            "confidence": round(confidence, 2),
        },
        "offset_ms": 0.0,
        "calibration": {"method": "uncalibrated", "verified_at": ""},
        "onsets_s": [round(float(t), 3) for t in onsets][:4000],
        "envelope": {"hop_s": round(hop / sr, 4), "rms": [round(float(v), 4) for v in rms[::8]]},
        "bands": {"low": band(20, 250), "mid": band(250, 4000), "high": band(4000, 16000)},
        "sections": [],
        "key": {},
        "loudness": loudness,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }

    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print(json.dumps({"ok": True, "engine": engine, "beats": len(beats), "bpm": round(bpm, 2),
                      "confidence": round(confidence, 2)}))
    if confidence < 0.6:
        print(json.dumps({"warning": "low beat confidence; verify in Sonic Visualiser"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
