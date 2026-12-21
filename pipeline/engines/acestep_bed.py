"""ACE-Step 1.5 instrumental bed. Runs INSIDE the ACE-Step checkout's own environment:

    uv run --project <ACE-Step-1.5 dir> python pipeline/engines/acestep_bed.py --root <dir>
        --caption "..." --duration 45 --bpm 84 --key "D Minor" --seed 7 --out bed.wav

Follows the ACE-Step 1.5 inference API (docs/en/INFERENCE.md): AceStepHandler + GenerationParams
(task text2music, instrumental=True, lyrics "[Instrumental]"). The language model is used only if it
loads; with thinking=False the DiT works from the caption alone. Untested on the PC yet.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path


def small_gpu(limit_gb: float = 12) -> bool:
    """ACE-Step docs: on 6-8 GB cards keep CPU offload on (a 240 s bed did not fit next to the desktop)."""
    try:
        import torch
        return torch.cuda.get_device_properties(0).total_memory < limit_gb * 2**30
    except Exception:                      # noqa: BLE001 - unknown card: offload is slower but always fits
        return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="ACE-Step-1.5 checkout")
    ap.add_argument("--caption", required=True)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--bpm", type=int)
    ap.add_argument("--key", default="")
    ap.add_argument("--seed", type=int, default=-1)
    ap.add_argument("--model", default="acestep-v15-turbo")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.root)
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music
    from acestep.llm_inference import LLMHandler

    offload = small_gpu()
    dit = AceStepHandler()
    dit.initialize_service(project_root=a.root, config_path=a.model, device="cuda", offload_to_cpu=offload)
    llm = LLMHandler()
    thinking = False
    try:                                   # optional: lets the LM refine the caption and metadata
        llm.initialize(checkpoint_dir=str(Path(a.root) / "checkpoints"), lm_model_path="acestep-5Hz-lm-0.6B",
                       backend="pt", device="cuda", offload_to_cpu=offload)
        thinking = True
    except Exception as e:                 # noqa: BLE001
        print(f"LM not loaded ({e}); generating from the caption only", flush=True)
    params = GenerationParams(task_type="text2music", caption=a.caption, lyrics="[Instrumental]",
                              instrumental=True, duration=a.duration, bpm=a.bpm, keyscale=a.key,
                              seed=a.seed, thinking=thinking)
    config = GenerationConfig(batch_size=1, audio_format="wav", use_random_seed=a.seed < 0,
                              seeds=None if a.seed < 0 else [a.seed])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    result = generate_music(dit, llm, params, config, save_dir=str(out.parent / "acestep-tmp"))
    if not result.success:
        print(json.dumps({"ok": False, "error": str(result.error)}))
        sys.exit(1)
    shutil.copy2(result.audios[0]["path"], out)
    print(json.dumps({"ok": True, "seed": result.audios[0]["params"].get("seed"), "path": str(out)}))


if __name__ == "__main__":
    main()
