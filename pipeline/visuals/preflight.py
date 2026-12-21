"""Layout pre-check (M3 render-and-inspect, cheap half): build every beat of a script without
writing frames (`manim --dry_run`) and collect what the scene's inspect() and beat fallbacks report.

    problems = preflight.run(script_dict, orientation="vertical", variation={...})
    -> ["s03: layout reaches into the caption band ...", "s04: beat keyboard failed (...)"]

The writer's revision loop treats these as errors, so the script is fixed before the real render.
A few seconds per script; skipped (returns []) when Manim cannot start, so writing never blocks on it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import proc  # noqa: E402

LINE = re.compile(r"\[lesson_scene\] (?:layout )?(s\d{2,3}): (.+)")


def run(script: dict, orientation: str = "vertical", variation: dict | None = None, python: str | None = None,
        timeout: int = 240) -> list[str]:
    segs = [s for s in script.get("segments", []) if (s.get("visual") or {}).get("type") not in
            ("scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter", "live")]
    if not segs:
        return []
    trial = {**script, "segments": segs}                   # live visualizers need demo audio: checked at build
    with tempfile.TemporaryDirectory() as td:
        sf = Path(td) / "script.json"
        sf.write_text(json.dumps(trial, ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ, VC_SCRIPT=str(sf), VC_ORIENTATION=orientation, PYTHONIOENCODING="utf-8",
                   VC_VARIATION=json.dumps(variation or script.get("variation", {})))
        env.pop("VC_TIMING", None)
        cmd = [python or sys.executable, "-m", "manim", "--dry_run", "-ql", str(HERE / "lesson_scene.py"), "Lesson",
               "--media_dir", str(Path(td) / "media"), "--disable_caching"]
        # Output to a file and the whole tree killed on timeout: subprocess.run(timeout=) waits forever on Windows
        # when a grandchild keeps the pipe open (MiKTeX's latex waiting on a hidden install prompt, 2026-12-21).
        log = Path(td) / "out.txt"
        try:
            with open(log, "w", encoding="utf-8") as fh:
                t = proc.Tree(cmd, cwd=td, env=env, stdout=fh, stderr=subprocess.STDOUT)
                try:
                    code = t.wait(timeout)
                except subprocess.TimeoutExpired:
                    t.kill(grace=0)
                    return []
                finally:
                    t.close()
        except OSError:
            return []
        out = log.read_text(encoding="utf-8", errors="replace")
    p = subprocess.CompletedProcess(cmd, code)
    probs = [f"{m.group(1)}: {m.group(2).strip()}" for m in LINE.finditer(out)]
    if p.returncode != 0 and not probs:
        tail = [l for l in out.strip().splitlines() if l.strip()][-1:] or ["unknown error"]
        if "No module named manim" in out:
            return []
        probs.append(f"scene failed to build: {tail[0][:200]}")
    return list(dict.fromkeys(probs))
