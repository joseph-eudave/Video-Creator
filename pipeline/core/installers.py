"""One-click installs for what the health check finds missing (GUI > Health > Install, vc install).

Each installer is a list of commands, run one after another as a GUI job, so its output lands in the job log and
Cancel stops it. They only use what the project already depends on: winget for programs, the project's own
scripts (Drama 3, ACE-Step), uv/pip into tools\\.venv for Python packages. winget is run with the publishers'
agreements accepted, which the GUI says before anything starts. Nothing here signs in to anything or picks a
narrator voice: those stay with the owner.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time

from . import config

ROOT = config.ROOT
PY = ROOT / "tools" / ".venv" / "Scripts" / "python.exe"
WINGET_OK = {0, 0x8A15002B, 0x8A150061}         # done; no newer version to apply; already installed


def _winget(pkg: str) -> list[str]:
    return ["winget", "install", "--id", pkg, "-e", "--silent", "--accept-source-agreements",
            "--accept-package-agreements", "--disable-interactivity"]


def _pip(*pkgs: str) -> list[str]:
    return ["@pip", *pkgs]                       # resolved at run time: uv when it is there, else pip


def _ps(script: str, *args: str) -> list[str]:
    return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / script), *args]


def _whisper_model() -> list[str]:
    size = config.load().get("audio", {}).get("voice_check", {}).get("model") or "small"
    return ["@py", "-c", f"from faster_whisper import WhisperModel; WhisperModel({size!r}, device='cpu', "
                         f"compute_type='int8'); print('faster-whisper model {size} ready')"]


def _ollama_pull() -> list[str]:
    model = (config.load().get("brain", {}).get("models") or {}).get("ollama") or "qwen3:8b"
    return ["ollama", "pull", model]


INSTALLERS: dict[str, dict] = {
    "ffmpeg": {"name": "ffmpeg, full build (Gyan, via winget)", "size": "~200 MB", "steps": [_winget("Gyan.FFmpeg")]},
    "latex": {"name": "MiKTeX, LaTeX for formulas on screen (winget)", "size": "~1 GB", "steps": [_winget("MiKTeX.MiKTeX")]},
    "drama3": {"name": "Drama 3 voice: runtime (built with CUDA) and model", "size": "~4 GB, 10-30 min",
               "steps": [_ps("tools/drama3/setup.ps1", "-SkipDownload", "-NoPause"),
                         _ps("tools/drama3/download.ps1", "-NoPause")]},
    "whisper": {"name": "faster-whisper (MIT) and its speech model", "size": "~0.5-3 GB by model size",
                "steps": [_pip("faster-whisper"), _whisper_model]},
    "anthropic": {"name": "Claude API package (anthropic, MIT) for an API key", "size": "~10 MB",
                  "steps": [_pip("anthropic")]},
    "acestep": {"name": "ACE-Step 1.5 music, with its models", "size": "~10 GB",
                "steps": [["cmd", "/c", str(ROOT / "INSTALL ACE-STEP.bat")]]},
    "lmstudio": {"name": "LM Studio, for local models (winget); load a model in it afterwards", "size": "~500 MB",
                 "steps": [_winget("ElementLabs.LMStudio")]},
    "ollama": {"name": "Ollama and its default model", "size": "~5 GB", "default": False,
               "steps": [_winget("Ollama.Ollama"), _ollama_pull]},
}

# health row id -> installer that fixes it
FOR_ROW = {"ffmpeg": "ffmpeg", "nvenc": None, "latex": "latex", "drama3": "drama3", "whisper": "whisper",
           "acestep": "acestep", "lmstudio": "lmstudio", "ollama": "ollama", "cloud": "anthropic"}


def listing() -> list[dict]:
    return [{"id": k, "name": v["name"], "size": v["size"], "default": v.get("default", True)}
            for k, v in INSTALLERS.items()]


def _has_pip() -> bool:
    """Whether the render environment has pip. tools\\.venv is made by uv, which leaves pip out."""
    return (PY.parent.parent / "Lib" / "site-packages" / "pip").is_dir()


def _resolve(step) -> list[list[str]]:
    """The commands for one step: usually one; a pip install without uv first puts pip in the environment."""
    cmd = list(step() if callable(step) else step)
    if cmd[0] == "@pip":
        uv = shutil.which("uv")
        if uv:
            return [[uv, "pip", "install", "--python", str(PY), *cmd[1:]]]
        pip = [str(PY), "-m", "pip", "install", *cmd[1:]]
        # ensurepip ships with Python and works offline
        return [pip] if _has_pip() else [[str(PY), "-m", "ensurepip", "--upgrade"], pip]
    if cmd[0] == "@py":
        return [[str(PY), *cmd[1:]]]
    exe = shutil.which(cmd[0])
    return [[exe or cmd[0], *cmd[1:]]]


def run(ids: list[str], dry_run: bool = False, log=print) -> dict:
    """Install each one in order. A failed step stops that install, not the others. Returns what worked."""
    unknown = [i for i in ids if i not in INSTALLERS]
    if unknown:
        raise ValueError(f"unknown install: {', '.join(unknown)}")
    done, failed = [], []
    for i in ids:
        inst = INSTALLERS[i]
        log(f"\n== {inst['name']} ({inst['size']})")
        ok = True
        for step in inst["steps"]:
            config.refresh_windows_path()        # a program installed by the step before is on PATH now
            for cmd in _resolve(step):
                log("$ " + subprocess.list2cmdline(cmd))
                if dry_run:
                    continue
                t0 = time.time()
                try:
                    sys.stdout.flush()
                    code = subprocess.run(cmd, stdin=subprocess.DEVNULL, cwd=ROOT).returncode
                except OSError as e:
                    log(f"   could not start: {e}")
                    ok = False
                    break
                if cmd[0].lower().endswith(("winget", "winget.exe")) and (code & 0xFFFFFFFF) in WINGET_OK:
                    code = 0
                if code != 0:
                    log(f"   failed (exit {code}) after {time.time() - t0:.0f}s; the lines above say why")
                    ok = False
                    break
            if not ok:
                break
        (done if ok else failed).append(i)
    if dry_run:
        log(f"\ndry run, nothing installed; would install: {', '.join(done) or 'none'}")
        return {"done": [], "failed": [], "would": done}
    log(f"\ninstalled: {', '.join(done) or 'none'}" + (f"; failed: {', '.join(failed)}" if failed else ""))
    if done:
        log("press Reload tools in the GUI (or run vc health) so the new programs are found")
    return {"done": done, "failed": failed}
