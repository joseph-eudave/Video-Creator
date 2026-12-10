"""MOSS-SoundEffect v2.0: one sound effect from a text prompt, for the sfx stage.

Runs in its OWN Python environment (not tools/.venv), started by the sfx stage when the library has no
sound for a tag and fx.generate.moss-soundeffect-v2.enabled is true:

    <moss venv python> pipeline/engines/moss_sfx.py --prompt "a soft whoosh" --seconds 1.5 --seed 7 --out x.wav

One-time setup on the Windows PC (Python 3.12; code and weights Apache-2.0, checked 2026-12-10):

    git clone https://github.com/OpenMOSS/MOSS-TTS F:/projects/MOSS-TTS
    py -3.12 -m venv F:/projects/MOSS-TTS/moss_soundeffect_v2/.venv
    cd F:/projects/MOSS-TTS/moss_soundeffect_v2
    .venv/Scripts/python -m pip install --extra-index-url https://download.pytorch.org/whl/cu128 -e ".[torch-cu128]"

then set fx.generate.moss-soundeffect-v2.python to that python.exe and enabled to true. The first call can take
minutes to compile; TORCHDYNAMO_DISABLE=1 is set here to skip that (the model card's advice for Triton errors,
and Triton is unreliable on Windows). Prints one JSON line {ok, path, seconds} at the end.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--seconds", type=float, default=1.5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--model", default="OpenMOSS-Team/MOSS-SoundEffect-v2.0")
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--cfg-scale", dest="cfg_scale", type=float, default=4.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
    import torch
    from moss_soundeffect_v2 import MossSoundEffectPipeline

    torch.manual_seed(a.seed)
    pipe = MossSoundEffectPipeline.from_pretrained(a.model, torch_dtype=torch.bfloat16, device="cuda")
    audio = pipe(prompt=a.prompt, seconds=max(0.5, min(30.0, a.seconds)), num_inference_steps=a.steps,
                 cfg_scale=a.cfg_scale)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".tmp.wav")
    pipe.save_audio(audio, str(tmp))
    tmp.replace(out)
    print(json.dumps({"ok": True, "path": str(out), "seconds": a.seconds}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
