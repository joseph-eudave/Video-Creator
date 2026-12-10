"""Load config/pipeline.json and map its paths to this machine."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # F:\projects\video creator
WINDOWS_ROOT = "F:/projects/video creator"           # how config/pipeline.json spells ROOT
IS_WINDOWS = os.name == "nt"


PROJECTS_PREFIX = "F:/projects/"                       # sibling tools/models on the studio PC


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


def local(path: str | os.PathLike | None) -> Path | None:
    """A config path on this machine: relative -> under ROOT; the Windows root -> ROOT
    (so the same config works in the Linux VM for tests)."""
    if path is None:
        return None
    s = str(path).replace("\\", "/")
    if s.lower().startswith(WINDOWS_ROOT.lower()):
        return ROOT / s[len(WINDOWS_ROOT):].lstrip("/")
    p = Path(s)
    if s.lower().startswith(PROJECTS_PREFIX.lower()) and not p.exists():
        # another computer: F:/projects/<x> -> the folder next to this project (e.g. D:/projects/<x>)
        return ROOT.parent / s[len(PROJECTS_PREFIX):]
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
