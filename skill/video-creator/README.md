# video-creator

A skill plus a CLI that turns a topic into a published educational video, locally, on an 8 GB card.

```
SKILL.md                 what to do, in what order, with which gate
manifest.json            stages, required binaries, licence gate as data
install.py               writes the pointer file for Claude Code / Cursor / Codex / Gemini CLI
references/
  tools.md               engine per slot, tier and licence
  models-and-licences.md the audit table and the blocked→substitute list
  capture-and-control.md OBS, audio routing, controllers, markers
  delivery-specs.md      encode ladder, loudness, captions, thumbnails
  agent-portability.md   how each host loads it, and what to do with no shell
```

## Install

```bash
python skill/video-creator/install.py --target . --host all --dry-run
python skill/video-creator/install.py --target . --host all
```

Then:

```bash
python pipeline/orchestrate.py capabilities
python pipeline/orchestrate.py --dry-run --project pipeline/examples/demo
```

## First real run

1. Put a `topic.md` and `project.json` in a project folder (copy `pipeline/examples/demo`).
2. `python pipeline/orchestrate.py run --project my-episode --tier T0 --from script --to analysis`
3. Music, visuals, capture and edit are checkpoints: produce the artefact, re-run, and the pipeline continues.
4. `python pipeline/orchestrate.py licence check --project my-episode --all` before delivery.

## What it will not do

- Render an FL Studio or Ableton session headlessly. Those are checkpoints by design.
- Pass a non-commercial model through the gate. XTTS-v2, F5-TTS, MusicGen, FLUX.1-dev and Wav2Lip are named and blocked.
- Pretend a stage succeeded. A missing tool returns `{"ok": false, "missing": ...}` and exit 5.

## Requires

Python 3.11+, `ffmpeg` on PATH. Optional per stage: Ollama, Piper, Blender, WhisperX, Resolve Studio, OBS, Reaper. `capabilities` tells you which of these this machine actually has.
