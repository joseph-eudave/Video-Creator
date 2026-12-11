"""Video encoder settings for every ffmpeg re-encode (the mix stage's master.mp4 and `vc compile`).

config `encode.video`: "h264_nvenc" (the GPU's hardware encoder, high-quality settings) or "libx264" (CPU).
NVENC is tried with a one-frame test encode the first time it is asked for; a PC without it (no NVIDIA GPU,
an old driver, or an ffmpeg build without NVENC) uses libx264, so the build never fails over the encoder.
"""
from __future__ import annotations

import functools
import subprocess

# NVENC high quality: slowest preset (p7), hq tuning, constant-quality VBR (cq 19 ~ x264 crf 18),
# spatial + temporal adaptive quantisation, look-ahead and B-frames as references (Turing and newer).
NVENC_HQ = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0",
            "-multipass", "fullres", "-spatial-aq", "1", "-temporal-aq", "1", "-rc-lookahead", "32",
            "-bf", "3", "-b_ref_mode", "middle", "-profile:v", "high", "-pix_fmt", "yuv420p"]
def x264(preset: str = "medium") -> list[str]:
    return ["-c:v", "libx264", "-preset", preset, "-crf", "18", "-pix_fmt", "yuv420p"]


@functools.lru_cache(maxsize=8)
def nvenc_works(ffmpeg: str) -> bool:
    """True when this ffmpeg can open the NVENC encoder on this PC (a tiny test encode, once per process)."""
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.1",
                            *NVENC_HQ, "-f", "null", "-"], capture_output=True, timeout=60)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def wanted(cfg: dict) -> str:
    """The configured encoder name (part of the mix stage's cache key, so it is the same on every PC)."""
    return str(cfg.get("encode", {}).get("video", "libx264"))


def video_args(cfg: dict | None, ffmpeg: str, log=None, x264_preset: str = "medium") -> list[str]:
    """ffmpeg output arguments for the video stream, falling back to libx264 when NVENC is not usable.
    No cfg = libx264 as before (callers and tests that don't pass one keep their old output)."""
    if cfg and wanted(cfg) == "h264_nvenc":
        if nvenc_works(ffmpeg):
            return list(NVENC_HQ)
        if log:
            log("encode: h264_nvenc not available with this ffmpeg/GPU; using libx264")
    return x264(x264_preset)
