"""Qwen3-TTS fallback voice: clones the channel's anchor voice and writes one WAV per script segment.

Runs in its OWN Python environment (not tools/.venv), started by the voice stage:

    <qwen venv python> pipeline/engines/qwen3_tts.py --script script.es.json --out-dir voice/es
        --anchor library/voices/es/anchor.wav --status status.json --language Spanish --seed 123

One-time setup on the Windows PC (Python 3.12, from github.com/QwenLM/Qwen3-TTS, Apache-2.0):

    py -3.12 -m venv F:/projects/qwen3-tts/.venv
    F:/projects/qwen3-tts/.venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
    F:/projects/qwen3-tts/.venv/Scripts/python -m pip install -U qwen-tts soundfile

then set engines.voice.qwen3-tts.python to that python.exe and engines.voice.fallback to "qwen3-tts".
attn "sdpa" avoids flash-attn, which is hard to build on Windows. The 1.7B Base model in bfloat16 fits the
8 GB card. Same contract as drama3_voice.ps1: a segment is voiced when its WAV is missing or voice-manifest.json
holds another key for it (other text, another anchor or settings, or a take Drama 3 made), so retakes redo
just the deleted lines, an edited line gets new audio and a lesson is never half one voice and half the other.
A status JSON {ok, message, generated, batch} is always written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import traceback
from pathlib import Path


MANIFEST = "voice-manifest.json"


def line_key(text: str, anchor_hash: str, settings: str) -> str:
    """This engine's key for one line; Drama 3's keys are plain hashes, so the two never match."""
    return "qwen3-tts:" + hashlib.sha256(f"{text}|{anchor_hash}|{settings}".encode()).hexdigest()


def read_manifest(out_dir: Path) -> dict:
    try:
        return json.loads((out_dir / MANIFEST).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def write_manifest(out_dir: Path, manifest: dict) -> None:
    tmp = out_dir / (MANIFEST + ".tmp")
    tmp.write_text(json.dumps(manifest, indent=1), encoding="ascii")
    tmp.replace(out_dir / MANIFEST)


def lines_to_voice(script: dict, out_dir: Path, keys: dict | None = None) -> list[tuple[str, str]]:
    """(segment id, narration) for every segment whose WAV is missing, or (with keys) whose manifest entry is
    not this line's key."""
    manifest = read_manifest(out_dir) if keys is not None else {}
    todo = []
    for s in script.get("segments", []):
        text = (s.get("narration") or "").strip()
        if not text:
            continue
        stale = keys is not None and manifest.get(s["id"]) != keys.get(s["id"])
        if stale or not (out_dir / f"{s['id']}.wav").exists():
            todo.append((s["id"], text))
    return todo


def line_seed(seed: int, sid: str) -> int:
    """A stable seed per line, so a rebuild repeats a take and a retake (new base seed) changes it."""
    digits = re.sub(r"\D", "", sid) or "0"
    return seed + int(digits)


def gen_kwargs(a) -> dict:
    kw = {}
    for k in ("temperature", "top_p", "top_k"):
        v = getattr(a, k)
        if v is not None:
            kw[k] = v
    return kw


def write_status(path: Path, **st) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--anchor", required=True, help="reference WAV; its transcript is the .txt beside it")
    ap.add_argument("--status", required=True)
    ap.add_argument("--language", default="English")
    ap.add_argument("--seed", type=int, default=123)
    ap.add_argument("--model", default="Qwen/Qwen3-TTS-12Hz-1.7B-Base")
    ap.add_argument("--attn", default="sdpa")
    ap.add_argument("--temperature", type=float)
    ap.add_argument("--top-p", dest="top_p", type=float)
    ap.add_argument("--top-k", dest="top_k", type=int)
    a = ap.parse_args(argv)
    status, out_dir, t0 = Path(a.status), Path(a.out_dir), time.time()
    try:
        script = json.loads(Path(a.script).read_text(encoding="utf-8-sig"))
        anchor = Path(a.anchor)
        ref_txt = anchor.with_suffix(".txt")
        if not (anchor.exists() and ref_txt.exists()):
            raise FileNotFoundError(f"anchor voice missing: {anchor} (+ .txt transcript); make it with Drama 3 first")
        anchor_hash = hashlib.sha256(anchor.read_bytes()).hexdigest()
        settings = json.dumps({"model": a.model, **gen_kwargs(a)}, sort_keys=True)
        keys = {s["id"]: line_key((s.get("narration") or "").strip(), anchor_hash, settings)
                for s in script.get("segments", [])}
        todo = lines_to_voice(script, out_dir, keys)
        if not todo:
            write_status(status, ok=True, message="nothing to voice", generated=[], batch={"seconds": 0})
            return 0
        import soundfile as sf
        import torch
        from qwen_tts import Qwen3TTSModel

        model = Qwen3TTSModel.from_pretrained(a.model, device_map="cuda:0", dtype=torch.bfloat16,
                                              attn_implementation=a.attn)
        prompt = model.create_voice_clone_prompt(ref_audio=str(anchor),
                                                 ref_text=ref_txt.read_text(encoding="utf-8-sig").strip(),
                                                 x_vector_only_mode=False)
        out_dir.mkdir(parents=True, exist_ok=True)
        done = []
        for sid, text in todo:
            torch.manual_seed(line_seed(a.seed, sid))
            wavs, sr = model.generate_voice_clone(text=text, language=a.language, voice_clone_prompt=prompt,
                                                  **gen_kwargs(a))
            tmp = out_dir / f"{sid}.tmp.wav"
            sf.write(str(tmp), wavs[0], sr)
            tmp.replace(out_dir / f"{sid}.wav")
            manifest = read_manifest(out_dir)
            manifest[sid] = keys[sid]
            write_manifest(out_dir, manifest)
            done.append(sid)
            print(f"voiced {sid} ({len(text)} chars)", flush=True)
        write_status(status, ok=True, message=f"{len(done)} lines", generated=done,
                     batch={"seconds": round(time.time() - t0, 1)})
        return 0
    except Exception as e:                                              # noqa: BLE001
        traceback.print_exc()
        write_status(status, ok=False, message=f"{type(e).__name__}: {e}", generated=[],
                     batch={"seconds": round(time.time() - t0, 1)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
