"""Load config/pipeline.json and map its paths to this machine."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # this project, on whichever PC
IS_WINDOWS = os.name == "nt"

# Paths in config/pipeline.json are relative to ROOT, or start with {projects}: the folder that holds the
# sibling tools and models (audio.cpp, ACE-Step-1.5, models/...). It is the folder next to this project
# unless the environment variable VC_PROJECTS or pipeline.local.json "paths": {"projects": "..."} says
# otherwise, so the same config works on both PCs whatever drive letter they use.
# Older configs spelled absolute paths of the studio PC; they still resolve (see local()).
LEGACY_ROOT = "F:/projects/video creator"
LEGACY_PROJECTS = "F:/projects/"
_PROJECTS: dict[str, Path] = {}


def _merge(base: dict, over: dict) -> dict:
    for k, v in over.items():
        base[k] = _merge(base.get(k, {}), v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base


def load(path: Path | None = None) -> dict:
    """config/pipeline.json, plus config/pipeline.local.json (not in git) for this computer's own values."""
    p = path or ROOT / "config" / "pipeline.json"
    cfg = json.loads(p.read_text(encoding="utf-8-sig"))
    loc = p.with_name("pipeline.local.json")
    if path is None and loc.exists():
        cfg = _merge(cfg, json.loads(loc.read_text(encoding="utf-8-sig")))
    return cfg


def projects_dir() -> Path:
    """Where sibling tools and models live on this PC (see the note at the top)."""
    env = os.environ.get("VC_PROJECTS")
    if env:
        return Path(env)
    if "dir" not in _PROJECTS:
        loc = ROOT / "config" / "pipeline.local.json"
        val = None
        try:
            val = json.loads(loc.read_text(encoding="utf-8-sig")).get("paths", {}).get("projects")
        except (OSError, ValueError, AttributeError):
            pass
        _PROJECTS["dir"] = Path(val) if val else ROOT.parent
    return _PROJECTS["dir"]


def local(path: str | os.PathLike | None) -> Path | None:
    """A config path on this machine: "{projects}/x" -> the projects folder, "{root}/x" or a relative path ->
    under this project. Old absolute studio paths (F:/projects/...) map the same way when they don't exist."""
    if path is None:
        return None
    s = str(path).replace("\\", "/")
    low = s.lower()
    if low.startswith("{projects}"):
        return projects_dir() / s[len("{projects}"):].lstrip("/")
    if low.startswith("{root}"):
        return ROOT / s[len("{root}"):].lstrip("/")
    if low.startswith(LEGACY_ROOT.lower()):
        return ROOT / s[len(LEGACY_ROOT):].lstrip("/")
    p = Path(s)
    if low.startswith(LEGACY_PROJECTS.lower()) and not p.exists():
        return projects_dir() / s[len(LEGACY_PROJECTS):]
    return p if p.is_absolute() else ROOT / p


def ffmpeg(cfg: dict) -> str:
    p = local(cfg.get("tools", {}).get("ffmpeg"))
    if p and p.exists() and (IS_WINDOWS or p.suffix.lower() != ".exe"):
        return str(p)
    import shutil
    found = shutil.which("ffmpeg")
    if not found:
        raise FileNotFoundError("ffmpeg not found: set tools.ffmpeg in config/pipeline.json")
    return found


def render_python(cfg: dict) -> str:
    """The Python that has Manim (tools/.venv on Windows); falls back to this one."""
    venv = cfg.get("engines", {}).get("visuals", {}).get("manim", {}).get("venv")
    if venv:
        v = local(venv)
        exe = v / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")
        if exe.exists():
            return str(exe)
    return sys.executable


def profiles(cfg: dict, names: list[str] | None = None) -> dict[str, dict]:
    pp = cfg.get("formats", {}).get("platform_profiles", {})
    chosen = names or pp.get("selected", [])
    return {n: pp[n] for n in chosen if n in pp}


def refresh_windows_path() -> None:
    """Rebuild PATH from the registry (Machine + User) plus winget links and MiKTeX's usual folders.
    A .bat started from Explorer can carry a PATH older than the last install (LaTeX, dvisvgm, uv)."""
    if not IS_WINDOWS:
        return
    import winreg
    parts = []
    for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, r"Environment")):
        try:
            with winreg.OpenKey(hive, key) as k:
                val, _ = winreg.QueryValueEx(k, "Path")
                parts += os.path.expandvars(val).split(";")
        except OSError:
            pass
    local = os.environ.get("LOCALAPPDATA", "")
    extra = [os.path.join(local, "Microsoft", "WinGet", "Links"),
             os.path.join(local, "Programs", "MiKTeX", "miktex", "bin", "x64"),
             r"C:\Program Files\MiKTeX\miktex\bin\x64", r"C:\texlive\2025\bin\windows",
             r"C:\texlive\2026\bin\windows"]
    parts += [p for p in extra if os.path.isdir(p)]
    seen, merged = set(), []
    for p in os.environ.get("PATH", "").split(";") + parts:
        if p and p.lower() not in seen:
            seen.add(p.lower())
            merged.append(p)
    os.environ["PATH"] = ";".join(merged)


def find_tool(name: str) -> str | None:
    import shutil
    return shutil.which(name)
