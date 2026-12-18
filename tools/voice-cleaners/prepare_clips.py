"""Pick short TTS voice clips for the voice-cleaner comparison.

  python prepare_clips.py --src F:/projects/Video-Creator/projects --n 8 --out clips

Looks for Video-Creator voice takes (projects/<lesson>/build/<lang>/voice/<segment>.wav) under --src,
or takes every .wav in --src if none match that layout. Picks clips spread across lessons and
languages, keeps each file's own sample rate, makes it mono, trims to --max-sec, and writes:

  clips/<id>.wav          the take as the TTS made it (its own hiss)
  clips/<id>__hiss.wav    the same take with extra hiss added at --snr dB (a harder case), unless --no-hiss
  clips/manifest.json     id, source path, sample rate, seconds, variant

Needs numpy, soundfile, scipy.
"""
import argparse
import json
import random
import re
from pathlib import Path

import numpy as np
import soundfile as sf


def find_takes(src: Path) -> list[Path]:
    takes = [p for p in src.rglob("*.wav") if re.search(r"[\\/]build[\\/][^\\/]+[\\/]voice[\\/]", str(p))]
    if not takes:
        takes = sorted(src.rglob("*.wav")) if src.is_dir() else [src]
    return sorted(takes)


def lang_of(p: Path) -> str:
    parts = p.parts
    if "voice" in parts:
        i = parts.index("voice")
        if i >= 1:
            return parts[i - 1]
    return "?"


def lesson_of(p: Path) -> str:
    parts = p.parts
    if "build" in parts:
        i = parts.index("build")
        if i >= 1:
            return parts[i - 1]
    return p.parent.name


def hiss(n: int, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Equal parts white and pink noise, like a cheap preamp or a TTS vocoder floor."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / sr)
    f[0] = f[1] if len(f) > 1 else 1.0
    pink = np.fft.irfft(spec / np.sqrt(f), n)
    pink /= np.std(pink) + 1e-12
    return (white + pink) / np.sqrt(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="Video-Creator projects folder, or any folder of voice .wav files")
    ap.add_argument("--out", default="clips")
    ap.add_argument("--n", type=int, default=8, help="how many takes to pick")
    ap.add_argument("--min-sec", type=float, default=3.0)
    ap.add_argument("--max-sec", type=float, default=15.0, help="UniPASE's normal mode is for clips under ~20 s")
    ap.add_argument("--snr", type=float, default=30.0, help="speech-to-hiss ratio for the __hiss copies, in dB")
    ap.add_argument("--no-hiss", action="store_true")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    random.seed(a.seed)

    ok = []
    for p in find_takes(src):
        try:
            info = sf.info(str(p))
        except Exception:
            continue
        if info.duration >= a.min_sec:
            ok.append(p)
    if not ok:
        raise SystemExit(f"No voice .wav of at least {a.min_sec} s found under {src}")

    # spread the pick: round-robin over (lesson, language) groups
    groups: dict[tuple, list[Path]] = {}
    for p in ok:
        groups.setdefault((lesson_of(p), lang_of(p)), []).append(p)
    for g in groups.values():
        random.shuffle(g)
    keys = sorted(groups)
    random.shuffle(keys)
    picked = []
    while len(picked) < a.n and any(groups[k] for k in keys):
        for k in keys:
            if groups[k] and len(picked) < a.n:
                picked.append(groups[k].pop())

    manifest = []
    for i, p in enumerate(picked, 1):
        x, sr = sf.read(str(p), dtype="float32", always_2d=True)
        x = x.mean(axis=1)[: int(a.max_sec * sr)]
        cid = f"c{i:02d}_{lang_of(p)}"
        sf.write(str(out / f"{cid}.wav"), x, sr, subtype="PCM_24")
        manifest.append({"id": cid, "variant": "raw", "file": f"{cid}.wav", "source": str(p),
                         "sr": sr, "seconds": round(len(x) / sr, 2)})
        if not a.no_hiss:
            sp = np.sqrt(np.mean(x ** 2)) + 1e-12
            n = hiss(len(x), sr, rng) * sp / (10 ** (a.snr / 20))
            y = x + n.astype(np.float32)
            peak = np.abs(y).max()
            if peak > 0.99:
                y = y * (0.99 / peak)
            sf.write(str(out / f"{cid}__hiss.wav"), y, sr, subtype="PCM_24")
            manifest.append({"id": f"{cid}__hiss", "variant": f"hiss {a.snr:g} dB", "file": f"{cid}__hiss.wav",
                             "source": str(p), "sr": sr, "seconds": round(len(y) / sr, 2)})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    rates = sorted({m["sr"] for m in manifest})
    print(f"{len(manifest)} clips in {out} (sample rates: {rates})")


if __name__ == "__main__":
    main()
