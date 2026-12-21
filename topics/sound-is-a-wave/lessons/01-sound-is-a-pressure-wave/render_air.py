"""Render the Blender air world (air_blender.py) for one language, under the shared GPU lock.

  tools\\.venv\\Scripts\\python.exe <this file> --lang es [--stills 60,200] [--size 1920x1080] [--samples 8]

Needs build/<lang>/timing.json (vc build ... --stage voice clean demo pace timing). Writes build/<lang>/air-frames
(or air-stills with --stills). A full render is skipped when the frames were made from the same timing,
script and room script.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "pipeline"))
from core import config, gpulock  # noqa: E402
from engines import blender_shot  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--lang", default="en")
ap.add_argument("--stills", default="")
ap.add_argument("--size", default="1920x1080")
ap.add_argument("--samples", type=int, default=8)
ap.add_argument("--force", action="store_true")
ap.add_argument("--check-only", action="store_true", help="measure the shot plan's checks on the camera, render nothing")
ap.add_argument("--chunk", type=int, default=0, help="frames per GPU-lock hold, so another job can take the GPU between chunks")
ap.add_argument("--gap", type=float, default=6.0, help="seconds to leave the GPU free between chunks")
a = ap.parse_args()

cfg = config.load()
b = HERE / "build" / a.lang
timing, script = b / "timing.json", HERE / f"script.{a.lang}.json"
shots, bible = HERE / "shotplan.json", HERE.parents[1] / "continuity.json"
if not timing.exists():
    sys.exit(f"no {timing}: build the voice and timing stages first")
fps = int(cfg["formats"].get("fps", 30))
key = hashlib.sha256(b"".join(p.read_bytes() for p in (timing, script, HERE / "air_blender.py", shots, bible))
                     + f"{fps}{a.size}{a.samples}".encode()).hexdigest()[:16]
out = b / ("air-checks" if a.check_only else "air-stills" if a.stills else "air-frames")
done = out / "done.json"
if not a.stills and not a.force and done.exists() and json.loads(done.read_text()).get("key") == key:
    print(f"air frames up to date ({out})")
    sys.exit(0)
if out.exists() and (a.stills or a.force) and not a.check_only:
    shutil.rmtree(out)                # a full render keeps finished frames (Blender skips them)
r = subprocess.CompletedProcess([], 0)
exe = blender_shot.exe(cfg)
cmd = [exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE / "air_blender.py"), "--",
       "--script", str(script), "--timing", str(timing), "--fps", str(fps), "--out", str(out),
       "--size", a.size, "--samples", str(a.samples), "--shots", str(shots), "--continuity", str(bible)] + \
      (["--stills", a.stills] if a.stills else []) + (["--check-only"] if a.check_only else [])
log = b / "logs" / ("air-checks.log" if a.check_only else "air-blender.log")
log.parent.mkdir(parents=True, exist_ok=True)
if a.check_only:
    with open(log, "w", encoding="utf-8") as fh:
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
    print(log.read_text(encoding="utf-8", errors="replace").count("[air]"), "check lines")
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("[air]"):
            print(line)
    sys.exit(r.returncode)
elif a.chunk and not a.stills:
    import math
    import time
    t = json.loads(timing.read_text(encoding="utf-8"))
    total = t.get("total_s") or sum(x["fit_s"] for x in t["segments"])
    n = int(math.ceil(total * fps)) + 2
    with open(log, "w", encoding="utf-8") as fh:
        for fa in range(1, n + 1, a.chunk):
            fb = min(n, fa + a.chunk - 1)
            if all((out / f"f_{f:04d}.png").exists() and (out / f"f_{f:04d}.png").stat().st_size
                   for f in range(fa, fb + 1)):
                continue
            for f in range(fa, fb + 1):   # an empty placeholder from a stopped render would be skipped
                pf = out / f"f_{f:04d}.png"
                if pf.exists() and not pf.stat().st_size:
                    pf.unlink()
            with gpulock.gpu_lock(ROOT / ".zwork" / "gpu.lock"):
                fh.write(f"--- chunk {fa}-{fb}\n")
                fh.flush()
                r = subprocess.run(cmd + ["--frames", f"{fa}-{fb}"], stdout=fh, stderr=subprocess.STDOUT)
            if r.returncode:
                break
            print(f"air: frames {fa}-{fb} of {n}", flush=True)
            time.sleep(a.gap)              # a waiting job (it polls every 2 s) takes the lock here
    if not r.returncode:
        done.write_text(json.dumps({"frames": n, "fps": fps, "total_s": total, "stills": ""}), encoding="utf-8")
else:
    with gpulock.gpu_lock(ROOT / ".zwork" / "gpu.lock"):
        with open(log, "w", encoding="utf-8") as fh:
            r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
if r.returncode:
    sys.exit(f"Blender failed ({r.returncode}), see {log}")
d = json.loads(done.read_text())
d["key"] = key
done.write_text(json.dumps(d), encoding="utf-8")
print(f"air: {d['frames']} frames -> {out}")
