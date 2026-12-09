# pipeline — the runnable half

`orchestrate.py` is `vp`. It plans and runs the eleven stages declared in
`stages.json`, caches on input hashes, and gates delivery on licences.

```bash
python pipeline/orchestrate.py --dry-run --project pipeline/examples/demo
python pipeline/orchestrate.py capabilities
python pipeline/orchestrate.py run --project my-episode --tier T0
python pipeline/orchestrate.py run --project my-episode --from analysis --to mix
python pipeline/orchestrate.py licence check --project my-episode --all
python pipeline/orchestrate.py validate --project my-episode
```

## What is real today

| Stage | State | Needs |
|---|---|---|
| `script` | runs | Ollama + `qwen3:8b`; writes `script.json` from `topic.md` |
| `voice` | runs, one call per segment | Piper + a voice `onnx` at `models/voice.onnx` |
| `analysis` | runs | `librosa`, `numpy`; `pyloudnorm` and `beat_this` optional |
| `captions` | runs | `whisperx` (or point the adapter elsewhere) |
| `mix` | runs | `ffmpeg`; Bench Sound chain, −14 LUFS |
| `deliver` | runs | `ffmpeg` + `edit/roughcut.mov` + `mix/master.wav` |
| `archive` | runs | nothing — hashes outputs, re-runs the licence gate |
| `music` | checkpoint | FL Studio (or the ACE-Step worker), then `music/bed.wav` |
| `visuals` | checkpoint | Blender + `tools/plates.py` (bring your own plates) |
| `capture` | checkpoint | OBS + the marker hotkey, then `capture/markers.json` |
| `edit` | checkpoint | Resolve Studio, then `edit/roughcut.mov` |

A checkpoint is satisfied by its output existing. That is deliberate: the
pipeline never pretends to render a DAW session, and never blocks you from
running the rest once the artefact is on disk.

## Design rules

- **Standard library only on the dry-run path.** No import of librosa, torch or
  ffmpeg-python happens until the stage that needs it runs.
- **No shell.** Every command is an argv list, `shell=False`, `cwd=project`.
- **Detection never raises.** `adapters.snapshot()` answers "what is on this
  machine" even when the answer is nothing.
- **Exit codes are the contract:** 0 ok, 2 usage, 3 licence denied, 4 schema
  invalid, 5 tool missing, 6 repair budget spent.
- **Tier is data.** `config/tiers.json` is the only file that changes between an
  8 GB card and a 5090.

## No GPU

```bash
python pipeline/orchestrate.py run --project my-episode --tier CPX
```
Kokoro/Piper, Manim/FFmpeg plates, FFmpeg delivery. No local video generation,
no realtime TouchDesigner; the rest of the graph is unchanged.

## Debugging a missing tool

`--dry-run` prints `MISSING` against the stage and the tool name in the note.
`capabilities` lists every binary and module it looked for. A run stops at the
first missing requirement instead of cascading; pass the stages you have with
`--from`/`--to` while you install the rest.
