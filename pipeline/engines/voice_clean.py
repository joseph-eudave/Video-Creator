"""Voice cleanup with Resemble Enhance's denoiser (no enhancer): takes the fizzy high hiss off TTS takes.

Runs in its own venv, not tools/.venv. One-time setup on a PC (about 2.3 GB with PyTorch; the denoiser weights,
MIT, download on first use from huggingface.co/ResembleAI/resemble-enhance):

    py -3.11 -m venv {projects}/resemble-enhance/.venv
    {projects}/resemble-enhance/.venv/Scripts/pip install resemble-enhance soundfile

then in config/pipeline.local.json: "audio": {"voice_clean": {"python": "{projects}/resemble-enhance/.venv/Scripts/python.exe"}}.
(On Firebat the test venv D:/projects/speech-enhance-test/.venv already has it.)

Usage (the clean stage builds this): voice_clean.py --status s.json --strength 1.0 --device cpu --pair in.wav out.wav ...
strength blends the cleaned take with the original (1 = cleaned only). The output keeps the input's sample rate
and length. Writes {"ok", "files", "seconds"} or {"ok": false, "message"} to --status.
Code licence: resemble-enhance MIT (Copyright (c) 2023 Resemble AI); weights MIT (HF model card).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import types
from pathlib import Path


def _stub_deepspeed() -> None:
    """resemble_enhance imports DeepSpeed for training only; inference never uses it, and it doesn't build on Windows."""
    ds = types.ModuleType("deepspeed")
    ds.DeepSpeedConfig = object
    acc = types.ModuleType("deepspeed.accelerator")
    acc.get_accelerator = lambda: None
    rt = types.ModuleType("deepspeed.runtime")
    eng = types.ModuleType("deepspeed.runtime.engine")
    eng.DeepSpeedEngine = object
    ut = types.ModuleType("deepspeed.runtime.utils")
    ut.clip_grad_norm_ = None
    ds.accelerator, rt.engine, rt.utils = acc, eng, ut
    for name, mod in {"deepspeed": ds, "deepspeed.accelerator": acc, "deepspeed.runtime": rt,
                      "deepspeed.runtime.engine": eng, "deepspeed.runtime.utils": ut}.items():
        sys.modules.setdefault(name, mod)


def blend(clean, orig, strength: float):
    """strength * cleaned + (1 - strength) * original, cut or padded to the original's length."""
    n = orig.shape[-1]
    clean = clean[..., :n]
    if clean.shape[-1] < n:
        import torch
        clean = torch.nn.functional.pad(clean, (0, n - clean.shape[-1]))
    return strength * clean + (1.0 - strength) * orig


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", required=True)
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    ap.add_argument("--pair", nargs=2, action="append", default=[], metavar=("IN", "OUT"))
    a = ap.parse_args(argv)
    status = Path(a.status)
    t0 = time.time()
    try:
        _stub_deepspeed()
        if sys.platform == "win32":                  # the HF snapshot path is stored as a PosixPath in the package
            pathlib.PosixPath = pathlib.WindowsPath
        import soundfile as sf
        import torch
        import torchaudio
        from resemble_enhance.enhancer.inference import denoise
        dev = a.device if (a.device == "cpu" or torch.cuda.is_available()) else "cpu"
        s = max(0.0, min(1.0, a.strength))
        done = []
        for src, dst in a.pair:
            data, sr = sf.read(src, dtype="float32", always_2d=True)
            orig = torch.from_numpy(data.T.copy()).mean(0)
            out, osr = denoise(orig, sr, dev)
            out = out.detach().float().cpu()
            if osr != sr:
                out = torchaudio.functional.resample(out, osr, sr)
            mixed = blend(out, orig, s).clamp(-1.0, 1.0)
            Path(dst).parent.mkdir(parents=True, exist_ok=True)
            sf.write(dst, mixed.numpy(), sr, subtype="PCM_16")
            done.append(dst)
            print(f"clean: {Path(src).name} ({data.shape[0] / sr:.1f}s)", flush=True)
        status.write_text(json.dumps({"ok": True, "files": done, "device": dev, "strength": s,
                                      "seconds": round(time.time() - t0, 1)}), encoding="utf-8")
        return 0
    except Exception as e:                                               # noqa: BLE001
        status.write_text(json.dumps({"ok": False, "message": f"{type(e).__name__}: {e}"[:500]}), encoding="utf-8")
        print(f"clean: FAILED {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
