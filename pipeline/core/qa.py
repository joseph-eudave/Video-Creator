"""Automatic QA on a finished master (M7). Every check is cheap and uses FFmpeg only;
ASR (does the voice say the script?) runs when faster-whisper is installed.

Errors make the lesson 'needs attention' in the spot-check queue; they never delete anything.
"""

from __future__ import annotations

import difflib
import json
import re
import subprocess
from pathlib import Path


def _ff(ffmpeg: str, args: list[str]) -> str:
    return subprocess.run([ffmpeg, "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr


def loudness(ffmpeg: str, media: Path) -> dict:
    err = _ff(ffmpeg, ["-i", str(media), "-af", "ebur128=peak=true", "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return {"lufs": float(i[-1]) if i else None, "true_peak": float(tp[-1]) if tp else None}


def black(ffmpeg: str, media: Path, min_s: float = 0.6) -> list[tuple[float, float]]:
    err = _ff(ffmpeg, ["-i", str(media), "-vf", f"blackdetect=d={min_s}:pix_th=0.04:pic_th=0.98", "-an", "-f", "null", "-"])
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]


def frozen(ffmpeg: str, media: Path, min_s: float = 5.0) -> list[float]:
    err = _ff(ffmpeg, ["-i", str(media), "-vf", f"freezedetect=n=0.0005:d={min_s}", "-an", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", err)]


def silences(ffmpeg: str, media: Path, min_s: float = 2.5) -> list[float]:
    err = _ff(ffmpeg, ["-i", str(media), "-af", f"silencedetect=noise=-50dB:d={min_s}", "-vn", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", err)]


def stream_lengths(ffmpeg: str, media: Path) -> dict:
    import shutil
    fp = Path(ffmpeg)
    probe = fp.with_name("ffprobe" + fp.suffix)
    probe = str(probe) if probe.exists() else shutil.which("ffprobe")
    if not probe:
        return {}
    try:
        out = subprocess.run([probe, "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json",
                              str(media)], capture_output=True, text=True)
        streams = json.loads(out.stdout)["streams"]
        return {s["codec_type"]: float(s.get("duration", 0)) for s in streams}
    except Exception:                                                    # noqa: BLE001
        return {}


_ASR = {}


def asr_model(size: str = "small"):
    """faster-whisper model, loaded once per process: GPU when its CUDA libraries load, else CPU int8."""
    if size in _ASR:
        return _ASR[size]
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    for dev, ct in (("cuda", "float16"), ("cpu", "int8")):
        try:
            _ASR[size] = WhisperModel(size, device=dev, compute_type=ct)
            return _ASR[size]
        except Exception:                                                # noqa: BLE001 - missing CUDA DLLs etc.
            continue
    return None


def _words(t: str) -> list[str]:
    return re.sub(r"[^\w\s]", "", t.lower()).split()


def _audio16k(wav: Path):
    """Mono float32 at 16 kHz for faster-whisper, decoded here so its PyAV path is never used
    (faster-whisper 1.2.1 passes metadata_errors=, which PyAV 15+ removed). Falls back to the path."""
    try:
        import numpy as np
        from math import gcd
        from scipy.io import wavfile
        from scipy.signal import resample_poly
        sr, x = wavfile.read(str(wav))
        if x.dtype.kind == "i":
            x = x.astype(np.float32) / float(np.iinfo(x.dtype).max)
        elif x.dtype.kind == "u":
            x = (x.astype(np.float32) - 128.0) / 128.0
        x = x.astype(np.float32)
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr != 16000:
            g = gcd(int(sr), 16000)
            x = resample_poly(x, 16000 // g, int(sr) // g).astype(np.float32)
        return x
    except Exception:                                                    # noqa: BLE001
        return str(wav)


def line_score(model, wav: Path, line: str, lang: str) -> tuple[float, str]:
    """0..1 word similarity between the script line and what the take actually says."""
    segs, _ = model.transcribe(_audio16k(wav), language=lang, beam_size=1, vad_filter=False)
    heard = " ".join(s.text for s in segs).strip()
    return round(difflib.SequenceMatcher(None, _words(line), _words(heard)).ratio(), 3), heard


def asr_match(voice_wavs: list[Path], lines: list[str], lang: str) -> dict | None:
    """Word similarity between what the narrator says and the script (needs faster-whisper)."""
    model = asr_model()
    if model is None:
        return None
    scores = [line_score(model, w, l, lang)[0] for w, l in zip(voice_wavs, lines)]
    return {"per_line": scores, "worst": min(scores) if scores else None}


def layout_warnings(visuals_log: Path) -> list[str]:
    if not visuals_log.exists():
        return []
    return sorted({l.split("] ", 1)[-1].strip() for l in visuals_log.read_text(encoding="utf-8", errors="replace").splitlines()
                   if "[lesson_scene]" in l and ("layout" in l or "failed" in l)})


def run(ffmpeg: str, master: Path, target_lufs: float, max_tp: float, voice_wavs=None, lines=None, lang="en",
        visuals_log: Path | None = None, asr_min: float = 0.8) -> dict:
    errors, warnings = [], []
    ld = loudness(ffmpeg, master)
    if ld["lufs"] is None or abs(ld["lufs"] - target_lufs) > 1.0:
        errors.append(f"loudness {ld['lufs']} LUFS, target {target_lufs}")
    if ld["true_peak"] is not None and ld["true_peak"] > max_tp + 0.5:
        errors.append(f"peak {ld['true_peak']} dBFS over {max_tp}")
    bl = black(ffmpeg, master)
    if bl:
        errors.append("black frames at " + ", ".join(f"{a:.1f}-{b:.1f}s" for a, b in bl))
    fr = frozen(ffmpeg, master)
    if fr:
        warnings.append("picture still for " + ", ".join(f"{d:.1f}s" for d in fr) + " (fine for holds, check pacing)")
    si = silences(ffmpeg, master)
    if si:
        errors.append("silence of " + ", ".join(f"{d:.1f}s" for d in si))
    sl = stream_lengths(ffmpeg, master)
    if sl.get("audio") and sl.get("video") and abs(sl["audio"] - sl["video"]) > 0.15:
        warnings.append(f"audio {sl['audio']:.2f}s vs video {sl['video']:.2f}s")
    asr = asr_match(voice_wavs or [], lines or [], lang) if voice_wavs else None
    if asr and asr["worst"] is not None and asr["worst"] < asr_min:
        bad = [i + 1 for i, s in enumerate(asr["per_line"]) if s < asr_min]
        errors.append(f"narration differs from the script on line(s) {bad} (ASR match {asr['worst']})")
    lw = layout_warnings(visuals_log) if visuals_log else []
    warnings += lw
    return {"ok": not errors, "errors": errors, "warnings": warnings, "loudness": ld, "asr": asr,
            "streams": sl, "asr_checked": asr is not None}
