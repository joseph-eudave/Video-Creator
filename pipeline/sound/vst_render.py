"""Worker: render MIDI events through a VST3 instrument with Pedalboard. Run by sound/plugins.py in its own
process (a plugin that crashes takes only this process down).

python vst_render.py jobs.json
jobs: {"jobs": [{"vst3": path, "patch": .fxp path or "", "events": [["on"|"off", note, seconds]], "dur": s,
                 "sr": hz, "velocity": 1-127, "out": wav path}]}
Each plugin is loaded once for the whole batch: Surge XT takes ~16 s to load and ~16 s for its first patch
change, then ~0.05 s per patch, so a lesson's demos share one worker. A job that fails is reported and skipped.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def render_one(plug, job: dict, initial: bytes) -> None:
    import numpy as np
    from sound import plugins
    from sound.recipe import write_wav
    sr = int(job["sr"])
    if job.get("patch"):
        chunk = plugins.fxp_chunk(Path(job["patch"]).read_bytes())
        plug.raw_state = plugins.with_component(plug.raw_state, chunk)
    else:
        plug.raw_state = initial                                  # "init": the default patch, not the last one
    plug.reset()
    plug([], duration=0.25, sample_rate=sr, num_channels=2)      # Surge applies a new patch on its audio thread
    vel = int(job.get("velocity", 100))
    msgs = [(bytes([0x90 if kind == "on" else 0x80, int(n), vel if kind == "on" else 0]), float(t))
            for kind, n, t in job["events"]]
    audio = np.asarray(plug(msgs, duration=float(job["dur"]), sample_rate=sr, num_channels=2), dtype=np.float64)
    if not np.isfinite(audio).all() or float(np.max(np.abs(audio))) < 1e-5:
        raise RuntimeError("the plugin rendered silence")
    write_wav(Path(job["out"]), audio / max(1.0, float(np.max(np.abs(audio)))), sr)


def main(jobs_file: str) -> int:
    import pedalboard as pb
    jobs = json.loads(Path(jobs_file).read_text(encoding="utf-8"))["jobs"]
    loaded, initial, failed = {}, {}, 0
    for job in jobs:
        try:
            if job["vst3"] not in loaded:
                loaded[job["vst3"]] = pb.load_plugin(job["vst3"])
                initial[job["vst3"]] = loaded[job["vst3"]].raw_state
            plug = loaded[job["vst3"]]
            if not plug.is_instrument:
                raise RuntimeError(f"{job['vst3']} is not an instrument")
            render_one(plug, job, initial[job["vst3"]])
            print(f"[vst_render] ok {job['out']}", flush=True)
        except Exception as e:                                  # noqa: BLE001 - one bad job, not the batch
            failed += 1
            print(f"[vst_render] failed {job.get('out')}: {e}", file=sys.stderr, flush=True)
    return 1 if failed == len(jobs) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
