"""Health check: is every piece a build needs on this PC, before a run starts? (GUI > Health, vc health)

Each check returns {"id", "name", "ok", "detail", "fix", "needed"}. ok is True, False, or None (an optional
piece that is not set up). needed=True means a video cannot be made without it; the others only lower quality
or turn a feature off (ACE-Step music, thumbnails, the voice check). Checks are quick and never call Claude:
the GUI's Brain > Test button does that on demand.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

from . import config


def _row(id_, name, ok, detail="", fix="", needed=True) -> dict:
    return {"id": id_, "name": name, "ok": ok, "detail": detail, "fix": fix if ok is not True else "", "needed": needed}


def _http_ok(url: str, timeout: float = 2.0) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return True, r.read(4000).decode("utf-8", "replace")
    except (OSError, ValueError) as e:
        return False, str(getattr(e, "reason", e))


def check_ffmpeg(cfg: dict) -> list[dict]:
    from . import encode
    try:
        ff = config.ffmpeg(cfg)
    except FileNotFoundError as e:
        return [_row("ffmpeg", "ffmpeg (full build)", False, str(e).splitlines()[0], "winget install Gyan.FFmpeg")]
    if not config._full_ffmpeg(str(ff)):
        return [_row("ffmpeg", "ffmpeg (full build)", False, f"{ff} has no lavfi/libx264 (a cut-down copy)",
                     "winget install Gyan.FFmpeg, and put its folder before other ffmpeg copies on PATH")]
    rows = [_row("ffmpeg", "ffmpeg (full build)", True, str(ff))]
    if encode.wanted(cfg) == "h264_nvenc":
        ok = encode.nvenc_works(str(ff))
        rows.append(_row("nvenc", "GPU video encoding (NVENC)", ok, "h264_nvenc works" if ok else
                         "h264_nvenc failed a test encode; builds use libx264 (slower, same quality)",
                         "update the NVIDIA driver", needed=False))
    return rows


def check_gpu() -> dict:
    smi = shutil.which("nvidia-smi")
    if not smi:
        return _row("gpu", "NVIDIA GPU", False, "nvidia-smi not found", "install the NVIDIA driver")
    try:
        r = subprocess.run([smi, "--query-gpu=name,memory.used,memory.total,driver_version",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as e:
        return _row("gpu", "NVIDIA GPU", False, str(e), "check the NVIDIA driver")
    line = (r.stdout or "").strip().splitlines()[:1]
    if r.returncode != 0 or not line:
        return _row("gpu", "NVIDIA GPU", False, (r.stderr or "no GPU listed").strip()[:200], "check the NVIDIA driver")
    name, used, total, drv = [x.strip() for x in line[0].split(",")]
    return _row("gpu", "NVIDIA GPU", True, f"{name}, {used}/{total} MiB in use, driver {drv}")


def check_drama3(cfg: dict) -> dict:
    d = cfg.get("engines", {}).get("voice", {}).get("drama3", {})
    exe, model = config.local(d.get("runtime")), config.local(d.get("model"))
    missing = [f"{what} {p}" for what, p in (("runtime", exe), ("model", model)) if not p or not Path(p).exists()]
    if missing:
        return _row("drama3", "Drama 3 voice", False, "missing: " + "; ".join(missing), "press Install (or run FINISH INSTALL.bat)")
    return _row("drama3", "Drama 3 voice", True, f"{Path(model).name}")


def check_voices(cfg: dict) -> dict:
    from . import build
    try:
        langs = build.voice_languages(cfg)
    except (KeyError, TypeError) as e:
        return _row("voices", "Narrator voices", False, str(e))
    ready = [v["code"] for v in langs if v["ready"]]
    want = [l for l in cfg.get("languages", []) if l not in ready]
    return _row("voices", "Narrator voices", not want, f"ready: {', '.join(ready) or 'none'}" +
                (f"; missing for {', '.join(want)}" if want else ""),
                f"vc narrator --lang {want[0]} --candidates 5" if want else "")


def check_manim() -> list[dict]:
    py = config.ROOT / "tools" / ".venv" / "Scripts" / "python.exe"
    rows = [_row("manim", "Render environment (Manim)", py.exists(), str(py) if py.exists() else "tools\\.venv missing",
                 "run MAKE fourier-30s.bat once (it makes tools\\.venv)")]
    latex = shutil.which("latex")
    rows.append(_row("latex", "LaTeX (formulas on screen)", bool(latex), latex or "latex not on PATH",
                     "winget install MiKTeX.MiKTeX", needed=False))
    return rows


def claude_signed_in() -> bool | None:
    """True/False from `claude auth status` (only its loggedIn field is read); None if claude isn't installed."""
    exe = shutil.which("claude")
    if not exe:
        return None
    import tempfile
    with tempfile.TemporaryDirectory(prefix="vc-health-") as cwd:
        try:
            r = subprocess.run([exe, "auth", "status"], capture_output=True, text=True, timeout=20, cwd=cwd)
            return bool(json.loads(r.stdout or "{}").get("loggedIn"))
        except (OSError, subprocess.SubprocessError, ValueError):
            return False


def check_brain(cfg: dict) -> list[dict]:
    from brain import llm
    chain = cfg.get("brain", {}).get("chain", [])
    rows = []
    signed = claude_signed_in()
    rows.append(_row("claude", "Claude (command line)", True if signed else None,
                     {True: "signed in", False: "installed but not signed in", None: "not installed"}[signed],
                     "open PowerShell, run claude and type /login" if signed is False else
                     "install Claude Code, then run claude and /login", needed=False))
    llm.LMSTUDIO["host"] = cfg.get("brain", {}).get("lmstudio_host") or None
    try:
        models = llm.lmstudio_models(timeout=2)
        rows.append(_row("lmstudio", "LM Studio server", bool(models) or False,
                         f"{llm.lmstudio_host()}: {', '.join(models[:4]) or 'no model loaded'}",
                         "load a model in LM Studio", needed=False))
    except llm.LLMError as e:
        rows.append(_row("lmstudio", "LM Studio server", None if "lmstudio" not in chain[:1] else False,
                         str(e).split(" (start")[0], "LM Studio: load a model, then Developer > Start server", needed=False))
    rows.append(check_cloud(cfg))
    ok, _ = _http_ok("http://localhost:11434/api/tags")
    rows.append(_row("ollama", "Ollama", True if ok else None, "running" if ok else "not running", "optional", needed=False))
    if not any(r["ok"] for r in rows):
        rows.insert(0, _row("brain", "A model to write scripts", False,
                            f"Claude is not signed in, no cloud API key is saved, and neither LM Studio (saved address "
                            f"{llm.lmstudio_host()}) nor Ollama answers",
                            "sign in to Claude (claude, then /login), save a cloud API key in Settings > Brain, or start "
                            "LM Studio's server and save its address there"))
    return rows


def check_cloud(cfg: dict) -> dict:
    """A cloud AI API chosen in Settings > Brain with its key saved. Not called here (that costs money): the
    Test button in Settings does that."""
    from . import apikeys
    c = cfg.get("brain", {}).get("cloud") or {}
    prov = c.get("provider")
    if not prov:
        return _row("cloud", "Cloud AI API", None, "none chosen", "Settings > Brain > Cloud AI API", needed=False)
    models = cfg.get("brain", {}).get("models") or {}
    model = models.get("claude-sdk" if prov == "anthropic" else "cloud")
    if not apikeys.get(prov):
        return _row("cloud", "Cloud AI API", None, f"{prov}: no API key saved", "paste the key in Settings > Brain",
                    needed=False)
    if prov == "anthropic" and importlib.util.find_spec("anthropic") is None:
        return _row("cloud", "Cloud AI API", None, "Claude API key saved, but the anthropic package is missing",
                    "press Install", needed=False)
    if prov != "anthropic" and not model:
        return _row("cloud", "Cloud AI API", None, f"{prov}: key saved, no model chosen", "Settings > Brain",
                    needed=False)
    return _row("cloud", "Cloud AI API", True, f"{prov} key {apikeys.masked(prov)}, model {model or 'default'} "
                "(not called here; Settings > Brain > Test cloud API)", needed=False)


def check_comfyui(cfg: dict) -> dict:
    url = (cfg.get("engines", {}).get("thumbnails", {}).get("comfyui_url") or "http://127.0.0.1:8188").rstrip("/")
    ok, _ = _http_ok(url + "/system_stats")
    return _row("comfyui", "ComfyUI (thumbnails)", True if ok else None, url + (" answers" if ok else " not running"),
                "start ComfyUI before making thumbnails", needed=False)


def check_acestep(cfg: dict) -> dict:
    if cfg.get("engines", {}).get("music", {}).get("default") != "ace-step-1.5":
        return _row("acestep", "ACE-Step music", None, "off (procedural pad or no music)", "", needed=False)
    d = config.projects_dir() / "ACE-Step-1.5"
    ok = d.is_dir() and bool(shutil.which("uv"))
    return _row("acestep", "ACE-Step music", True if ok else None, str(d) if ok else f"{d} or uv missing: the pad is used",
                "run INSTALL ACE-STEP.bat", needed=False)


def check_whisper(cfg: dict | None = None) -> dict:
    ok = importlib.util.find_spec("faster_whisper") is not None
    size = ((cfg or {}).get("audio", {}).get("voice_check", {}).get("model")) or "small"
    return _row("whisper", "Speech check (faster-whisper)", True if ok else None,
                f"installed, model {size}" if ok else "not installed: voice lines are not checked, captions timed by text length",
                "press Install", needed=False)


def check_disk() -> dict:
    free = shutil.disk_usage(config.ROOT).free / 2**30
    return _row("disk", "Free disk space", free >= 10, f"{free:.0f} GB free", "free some space (builds need ~10 GB)")


def run(cfg: dict | None = None) -> dict:
    cfg = cfg or config.load()
    config.refresh_windows_path()             # the same PATH a build gets (vc.py does this too): new installs count
    rows: list[dict] = []
    for fn in (lambda: check_ffmpeg(cfg), check_gpu, lambda: check_drama3(cfg), lambda: check_voices(cfg),
               check_manim, lambda: check_brain(cfg), lambda: check_acestep(cfg), lambda: check_comfyui(cfg),
               lambda: check_whisper(cfg), check_disk):
        try:
            r = fn()
        except Exception as e:                                   # noqa: BLE001 - one broken check never hides the rest
            r = _row("error", getattr(fn, "__name__", "check"), False, str(e)[:200])
        rows += r if isinstance(r, list) else [r]
    from . import installers
    for r in rows:
        inst = installers.FOR_ROW.get(r["id"]) if r["ok"] is not True else None
        if r["id"] == "cloud" and "anthropic package" not in r["detail"]:
            inst = None                          # the cloud row only installs the Claude API package
        r["install"] = inst
    blocking = [r for r in rows if r["needed"] and r["ok"] is False]
    return {"ok": not blocking, "blocking": [r["name"] for r in blocking], "checks": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
