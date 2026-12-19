"""Run one voice cleaner over every clip in clips/manifest.json.

Run it with the Python of that tool's own environment (setup_firebat.ps1 makes them):

  .venv-resemble\\Scripts\\python run_cleaner.py --tool resemble_full   --clips clips --out out
  .venv-clearvoice\\Scripts\\python run_cleaner.py --tool clearvoice_se48 --clips clips --out out --weights weights\\clearvoice
  .venv-unipase\\Scripts\\python  run_cleaner.py --tool unipase         --clips clips --out out --repo code\\unipase --weights weights\\unipase
  .venv-streamfm\\Scripts\\python run_cleaner.py --tool streamfm_se     --clips clips --out out --repo code\\streamfm

Tools:
  resemble_full       Resemble Enhance, enhancer with "Denoise before enhancement" on (lambd 0.9), 44.1 kHz out
  resemble_denoise    Resemble Enhance, denoiser only, 44.1 kHz out
  clearvoice_se48     ClearerVoice MossFormer2_SE_48K, 48 kHz out
  clearvoice_gan16_sr48  ClearerVoice MossFormerGAN_SE_16K, then MossFormer2_SR_48K back to 48 kHz
  unipase             UniPASE (DeWavLM-Omni + Adapter + vocoder + PostNet), out at the input's own rate
  streamfm_se         Stream.FM speech enhancement (predictive-generative), 16 kHz out only

Writes out/<tool>/<clip id>.wav at the tool's own output rate, and out/<tool>/run.json with load time,
seconds per clip, real-time factor and peak GPU memory (torch's own count where the tool runs in this
process, plus the whole card's peak from nvidia-smi).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import soundfile as sf


class GpuPeak:
    """Polls nvidia-smi for the card's used memory; reports the peak above the level at start."""

    def __init__(self, every=0.2):
        self.every, self.base, self.peak, self._stop = every, None, None, threading.Event()
        self.ok = shutil.which("nvidia-smi") is not None

    def _read(self):
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=5)
            return int(r.stdout.strip().splitlines()[0])
        except Exception:
            return None

    def _loop(self):
        while not self._stop.is_set():
            v = self._read()
            if v is not None:
                self.peak = v if self.peak is None else max(self.peak, v)
            time.sleep(self.every)

    def __enter__(self):
        if self.ok:
            self.base = self._read()
            self._t = threading.Thread(target=self._loop, daemon=True)
            self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()

    def result(self):
        if not self.ok or self.base is None or self.peak is None:
            return {}
        return {"card_used_before_mb": self.base, "card_peak_mb": self.peak,
                "card_peak_added_mb": self.peak - self.base}


def to_rate(x: np.ndarray, sr: int, target: int) -> np.ndarray:
    if sr == target:
        return x
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(sr, target)
    return resample_poly(x, target // g, sr // g).astype(np.float32)


def mono(path: Path):
    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return x.mean(axis=1), sr


# ---------------------------------------------------------------- tools that run in this process

def _stub_deepspeed():
    """resemble-enhance imports deepspeed in modules that inference never runs (training only).
    deepspeed does not install on Windows, so register an empty stand-in when it is missing."""
    import importlib.util
    import sys
    import types
    if importlib.util.find_spec("deepspeed") is not None:
        return
    def missing(name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (), {"__init__": lambda self, *a, **k: None})
    for name in ("deepspeed", "deepspeed.accelerator", "deepspeed.runtime",
                 "deepspeed.runtime.engine", "deepspeed.runtime.utils"):
        m = types.ModuleType(name)
        m.__getattr__ = missing
        sys.modules[name] = m


def load_resemble(a):
    import torch
    _stub_deepspeed()
    if os.name == "nt":   # the released checkpoint's hparams were saved on Linux with PosixPath values
        import pathlib
        pathlib.PosixPath = pathlib.WindowsPath
    from resemble_enhance.enhancer.inference import denoise, enhance
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    def run(x, sr):
        t = torch.from_numpy(x)
        if a.tool == "resemble_denoise":
            y, osr = denoise(t, sr, dev)
        else:
            y, osr = enhance(t, sr, dev, nfe=a.nfe, solver=a.solver, lambd=a.lambd, tau=a.tau)
        return y.cpu().numpy().astype(np.float32), osr
    return run


def load_clearvoice(a):
    if a.weights:  # ClearVoice keeps its checkpoints in ./checkpoints/<model> under the working folder
        Path(a.weights).mkdir(parents=True, exist_ok=True)
        os.chdir(a.weights)
    from clearvoice import ClearVoice
    if a.tool == "clearvoice_se48":
        se = ClearVoice(task="speech_enhancement", model_names=["MossFormer2_SE_48K"])

        def run(x, sr):
            y = se(to_rate(x, sr, 48000)[None, :].astype(np.float32), False)
            return np.asarray(y)[0].astype(np.float32), 48000
        return run
    se = ClearVoice(task="speech_enhancement", model_names=["MossFormerGAN_SE_16K"])
    srm = ClearVoice(task="speech_super_resolution", model_names=["MossFormer2_SR_48K"])

    def run(x, sr):
        y16 = np.asarray(se(to_rate(x, sr, 16000)[None, :].astype(np.float32), False))[0]
        y48 = np.asarray(srm(to_rate(y16, 16000, 48000)[None, :].astype(np.float32), False))[0]
        return y48.astype(np.float32), 48000
    return run


def load_unipase(a):
    import torch
    sys.path.insert(0, str(Path(a.repo).resolve()))
    from models.unipase import UniPASE
    w = Path(a.weights)
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = UniPASE(dewavlm_ckpt_path=str(w / "DeWavLM-Omni.pt"), adapter_ckpt_path=str(w / "Adapter.pt"),
                    vocoder_ckpt_path=str(w / "Vocoder_DWO-L1.pt"), postnet_ckpt_path=str(w / "PostNet.pt"))
    model = model.to(dev).eval()

    def run(x, sr):
        with torch.inference_mode():
            y = model(torch.from_numpy(x)[None].to(dev), sr_in=sr, sr_out=sr, enable_plc=a.plc)
        y = y.cpu().numpy().squeeze().astype(np.float32)
        return y * (np.abs(x).max() / (np.abs(y).max() + 1e-8)), sr  # same peak as the input, as UniPASE's own script does
    return run


IN_PROCESS = {"resemble_full": load_resemble, "resemble_denoise": load_resemble,
              "clearvoice_se48": load_clearvoice, "clearvoice_gan16_sr48": load_clearvoice,
              "unipase": load_unipase}


# ---------------------------------------------------------------- Stream.FM runs its own script

def run_streamfm(a, clips, out_dir: Path) -> dict:
    """Stream.FM's inference.py does a whole folder; we time the folder and split the time per clip."""
    repo = Path(a.repo).resolve()
    tmp_in = out_dir / "_in"
    tmp_in.mkdir(parents=True, exist_ok=True)
    for c in clips:
        x, sr = mono(Path(a.clips) / c["file"])
        sf.write(str(tmp_in / f"{c['id']}.wav"), x, sr, subtype="FLOAT")
    q = lambda p: "'" + str(Path(p).resolve()).replace("\\", "/") + "'"
    cmd = [sys.executable, "inference.py", "--config-name", a.streamfm_config,
           f"+inpath={q(tmp_in)}", f"+outpath={q(out_dir)}", f"+ckpt={q(repo / 'checkpoints' / (a.streamfm_config + '.ckpt'))}",
           "+apply_corruption=false", f"hydra.run.dir={q(out_dir / '_hydra')}"]
    if a.streamfm_solver != "learned":
        cmd.append(f"+solver={a.streamfm_solver}")
    print(" ".join(cmd))
    t0 = time.perf_counter()
    r = subprocess.run(cmd, cwd=str(repo))
    total = time.perf_counter() - t0
    shutil.rmtree(tmp_in, ignore_errors=True)
    if r.returncode != 0:
        raise SystemExit(f"Stream.FM inference.py failed with exit code {r.returncode}")
    audio_s = sum(c["seconds"] for c in clips)
    return {"total_seconds_incl_load": round(total, 2), "audio_seconds": round(audio_s, 2),
            "note": "Stream.FM runs as one folder job, so load time is inside the total",
            "rtf_incl_load": round(total / max(audio_s, 1e-6), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True, choices=sorted(list(IN_PROCESS) + ["streamfm_se"]))
    ap.add_argument("--clips", default="clips")
    ap.add_argument("--out", default="out")
    ap.add_argument("--repo", help="code folder (unipase, streamfm)")
    ap.add_argument("--weights", help="weights folder (unipase, clearvoice)")
    ap.add_argument("--only", help="comma-separated clip ids")
    # Resemble Enhance (defaults = its own app with 'Denoise before enhancement' ticked)
    ap.add_argument("--nfe", type=int, default=64)
    ap.add_argument("--solver", default="midpoint", choices=["midpoint", "rk4", "euler"])
    ap.add_argument("--lambd", type=float, default=0.9)
    ap.add_argument("--tau", type=float, default=0.5)
    # UniPASE
    ap.add_argument("--plc", action="store_true", help="UniPASE packet-loss repair (off: TTS has no dropouts)")
    # Stream.FM
    ap.add_argument("--streamfm-config", default="streamfm_se_predgen")
    ap.add_argument("--streamfm-solver", default="5xeuler", help="an ODE solver name, or 'learned' for an LRK checkpoint")
    a = ap.parse_args()

    clips = json.loads((Path(a.clips) / "manifest.json").read_text(encoding="utf-8"))
    if a.only:
        keep = set(a.only.split(","))
        clips = [c for c in clips if c["id"] in keep]
    clips_dir = Path(a.clips).resolve()
    out_dir = Path(a.out).resolve() / a.tool
    out_dir.mkdir(parents=True, exist_ok=True)
    a.clips = str(clips_dir)
    report = {"tool": a.tool, "settings": {k: v for k, v in vars(a).items() if k not in ("clips", "out", "only")},
              "clips": {}}

    with GpuPeak() as gpu:
        if a.tool == "streamfm_se":
            report.update(run_streamfm(a, clips, out_dir))
            for c in clips:
                report["clips"][c["id"]] = {"out_sr": 16000}
        else:
            t0 = time.perf_counter()
            run = IN_PROCESS[a.tool](a)
            report["load_seconds"] = round(time.perf_counter() - t0, 2)
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.reset_peak_memory_stats()
            except Exception:
                torch = None
            for c in clips:
                x, sr = mono(clips_dir / c["file"])
                if torch is not None and torch.cuda.is_available():
                    torch.cuda.synchronize()
                t = time.perf_counter()
                y, osr = run(x, sr)
                if torch is not None and torch.cuda.is_available():
                    torch.cuda.synchronize()
                dt = time.perf_counter() - t
                sf.write(str(out_dir / f"{c['id']}.wav"), np.clip(y, -1, 1), osr, subtype="PCM_24")
                report["clips"][c["id"]] = {"seconds": round(dt, 3), "rtf": round(dt / (len(x) / sr), 3), "out_sr": osr}
                print(f"{a.tool} {c['id']}: {dt:.2f} s for {len(x) / sr:.1f} s of audio -> {osr} Hz")
            if torch is not None and torch.cuda.is_available():
                report["torch_peak_mb"] = round(torch.cuda.max_memory_allocated() / 2 ** 20)
            rtfs = [v["rtf"] for v in report["clips"].values()]
            report["rtf_median"] = round(float(np.median(rtfs)), 3) if rtfs else None
    report.update(gpu.result())
    (out_dir / "run.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"done: {out_dir}")


if __name__ == "__main__":
    main()
