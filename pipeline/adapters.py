"""Tool detection. Never raises on import: an agent must be able to ask
'what is on this machine?' without the answer being an exception."""

from __future__ import annotations

import importlib.util
import shutil

# binaries we look for, plus the usual Windows install paths for the GUI ones
BINARIES: dict[str, dict] = {
    "ffmpeg": {"bin": "ffmpeg", "paths": []},
    "ffprobe": {"bin": "ffprobe", "paths": []},
    "ollama": {"bin": "ollama", "paths": []},
    "piper": {"bin": "piper", "paths": []},
    "blender": {"bin": "blender", "paths": [
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"]},
    "manim": {"bin": "manim", "paths": []},
    "reaper": {"bin": "reaper", "paths": [r"C:\Program Files\REAPER (x64)\reaper.exe"]},
    "obs": {"bin": "obs64", "paths": [
        r"C:\Program Files\obs-studio\bin\64bit\obs64.exe"]},
    "resolve": {"bin": "Resolve", "paths": [
        r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe"]},
    "whisperx": {"bin": "whisperx", "paths": []},
    "nvidia-smi": {"bin": "nvidia-smi", "paths": [
        r"C:\Windows\System32\nvidia-smi.exe"]},
}

# python packages that carry a stage
MODULES = {
    "librosa": "analysis",
    "beat_this": "analysis",
    "soundfile": "analysis",
    "opentimelineio": "edit",
    "faster_whisper": "captions",
    "moviepy": "edit",
    "torch": "models",
}

REQUIRED_BY_STAGE = {
    "script": ["ollama"],
    "voice": ["piper"],
    "music": [],
    "analysis": [],            # checked as modules
    "visuals": ["blender"],
    "capture": [],
    "edit": [],
    "captions": ["whisperx"],
    "mix": ["ffmpeg"],
    "deliver": ["ffmpeg"],
    "archive": [],
}


def _first_existing(paths):
    for p in paths:
        if p and shutil.os.path.exists(p):
            return p
    return None


def detect(binary: str) -> dict:
    spec = BINARIES.get(binary)
    if not spec:
        return {"present": False, "path": None, "reason": "unknown binary"}
    found = shutil.which(spec["bin"])
    if found:
        return {"present": True, "path": found, "reason": "PATH"}
    local = _first_existing(spec.get("paths", []))
    if local:
        return {"present": True, "path": local, "reason": "install path"}
    return {"present": False, "path": None, "reason": "not found"}


def has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def gpu() -> dict:
    """Total and free VRAM, when nvidia-smi exists. Unknown is a valid answer."""
    d = detect("nvidia-smi")
    if not d["present"]:
        return {"present": False, "name": None, "total_mb": None, "free_mb": None}
    import subprocess
    try:
        out = subprocess.run(
            [d["path"], "--query-gpu=name,memory.total,memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode != 0 or not out.stdout.strip():
            return {"present": False, "name": None, "total_mb": None, "free_mb": None}
        name, total, used = [x.strip() for x in out.stdout.strip().splitlines()[0].split(",")]
        total_i, used_i = int(float(total)), int(float(used))
        return {"present": True, "name": name, "total_mb": total_i,
                "free_mb": total_i - used_i}
    except Exception as exc:  # noqa: BLE001 - detection must not raise
        return {"present": False, "name": None, "total_mb": None,
                "free_mb": None, "error": str(exc)}


def snapshot() -> dict:
    bins = {name: detect(name) for name in BINARIES}
    mods = {name: has_module(name) for name in MODULES}
    g = gpu()
    if g["total_mb"] is None:
        tier = "CPX"
    elif g["total_mb"] >= 30000:
        tier = "T3"
    elif g["total_mb"] >= 22000:
        tier = "T2"
    elif g["total_mb"] >= 11000:
        tier = "T1"
    else:
        tier = "T0"
    return {"tier_suggested": tier, "gpu": g, "binaries": bins, "modules": mods}


def missing_for_stage(stage: str, snap: dict | None = None) -> list[str]:
    snap = snap or snapshot()
    missing = []
    for b in REQUIRED_BY_STAGE.get(stage, []):
        if not snap["binaries"].get(b, {}).get("present"):
            missing.append(b)
    return missing
