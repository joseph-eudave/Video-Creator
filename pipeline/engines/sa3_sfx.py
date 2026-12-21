"""Stable Audio 3 Small-SFX: sound effects from text prompts, for the sfx stage (the default generator).

Runs in its OWN Python environment (not tools/.venv), started by the sfx stage with every take a lesson
needs in one batch, so the model loads once:

    <sa3 venv python> pipeline/engines/sa3_sfx.py --jobs jobs.json
    <sa3 venv python> pipeline/engines/sa3_sfx.py --prompt "a soft airy whoosh" --seconds 1.5 --seed 7 --out x.wav

jobs.json is a list of {"prompt", "seconds", "seed", "out", "tag"} (tag optional: stricter harshness limits); one JSON line {ok, path, seconds, seed} is
printed per job (ok false with an error when one take fails; the others still run), then {done, ok, failed}.

Model: stabilityai/stable-audio-3-small-sfx (433M parameters, 44.1 kHz stereo, up to 120 s, 8 steps, about
2-3 GB of VRAM). Licence: Stability AI Community License (free under US$1M yearly revenue; register with
Stability for commercial use; show "Powered by Stability AI" somewhere public, e.g. the website's about page;
outputs may not train other foundation models). The bundled T5Gemma text encoder is under the Gemma terms.
The weights are GATED: the owner accepts the terms on the model page and logs in with HIS OWN token once.

One-time setup on the Windows PC (Python 3.12) - see pipeline/sound/SFX_GUIDE.md, section "Setup":

    git clone https://github.com/Stability-AI/stable-audio-3 <projects>/stable-audio-3
    py -3.12 -m venv <projects>/stable-audio-3/.venv
    <projects>/stable-audio-3/.venv/Scripts/python -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cu128
    <projects>/stable-audio-3/.venv/Scripts/python -m pip install -e <projects>/stable-audio-3
    <projects>/stable-audio-3/.venv/Scripts/hf auth login        (the owner types his own token)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # pipeline/, for sound.sfxcheck (numpy only)
from sound import sfxcheck  # noqa: E402

TRIES = 3          # a take that comes out as noise is made again with another seed, up to this many times


def _jobs(a) -> list[dict]:
    if a.jobs:
        return json.loads(Path(a.jobs).read_text(encoding="utf-8-sig"))
    if not (a.prompt and a.out):
        raise SystemExit("give --jobs jobs.json, or --prompt and --out")
    one = {"prompt": a.prompt, "seconds": a.seconds, "seed": a.seed, "out": a.out}
    if getattr(a, "tag", None):
        one["tag"] = a.tag
    return [one]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", help="JSON list of {prompt, seconds, seed, out}")
    ap.add_argument("--prompt")
    ap.add_argument("--seconds", type=float, default=1.5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out")
    ap.add_argument("--tag", help="the effect tag (chime, whoosh...), for the harshness check")
    ap.add_argument("--model", default="small-sfx", help="a Stable Audio 3 model name: small-sfx (default)")
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--cfg-scale", dest="cfg_scale", type=float, default=1.0)
    ap.add_argument("--negative", default="music, speech, voice, distortion, clipping",
                    help="only used when --cfg-scale is not 1.0: at 1.0 the model skips guidance (dit.py)")
    a = ap.parse_args(argv)
    jobs = _jobs(a)

    import soundfile as sf
    import torch
    from stable_audio_3 import StableAudioModel

    t0 = time.time()
    model = StableAudioModel.from_pretrained(a.model, device="cuda" if torch.cuda.is_available() else "cpu")
    sr = int(model.model.sample_rate)
    print(json.dumps({"loaded": a.model, "sample_rate": sr, "load_s": round(time.time() - t0, 1)}), flush=True)
    ok = failed = 0
    for j in jobs:
        out = Path(j["out"])
        secs = max(0.3, min(120.0, float(j.get("seconds", 1.5))))
        seed = int(j.get("seed", 7))
        try:
            # Ask for whole seconds (what the model was trained on) and trim: at other lengths it returns
            # full-scale noise (sound/sfxcheck.py). A take that comes out broken or harsh is made again; when
            # every try is only harsh, the last clean one is softened (gentle low-pass) and kept if that fixes it.
            why, soft = None, None
            for k in range(TRIES):
                s = seed + 7919 * k
                audio = model.generate(prompt=j["prompt"], negative_prompt=j.get("negative", a.negative),
                                       duration=sfxcheck.model_seconds(secs), steps=a.steps,
                                       cfg_scale=a.cfg_scale, seed=s)
                x = sfxcheck.finish(audio[0].detach().to("cpu").float().numpy(), sr, secs)  # (channels, samples)
                why = sfxcheck.broken(x, sr)
                if why is None:
                    why = sfxcheck.harsh(x, sr, j.get("tag"))
                    if why is not None:
                        soft = (x, s)
                if why is None:
                    break
                print(json.dumps({"retry": str(out), "seed": s, "why": why}), flush=True)
            if why is not None and soft is not None:
                x, s = sfxcheck.soften(soft[0], sr), soft[1]
                why = sfxcheck.broken(x, sr) or sfxcheck.harsh(x, sr, j.get("tag"))
                if why is None:
                    print(json.dumps({"softened": str(out), "seed": s}), flush=True)
            if why is not None:
                raise RuntimeError(f"every take was unusable: {why}")
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_name(out.stem + ".tmp.wav")
            sf.write(str(tmp), x.T, sr, subtype="PCM_16")
            tmp.replace(out)
            ok += 1
            print(json.dumps({"ok": True, "path": str(out), "seconds": secs, "seed": s}), flush=True)
        except Exception as ex:                                          # noqa: BLE001 - keep the batch going
            failed += 1
            print(json.dumps({"ok": False, "path": str(out), "seed": seed, "error": str(ex)[:300]}), flush=True)
        finally:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    print(json.dumps({"done": len(jobs), "ok": ok, "failed": failed}), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
