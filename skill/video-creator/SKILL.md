---
name: video-creator
description: Produce educational videos about music, audio engineering, video and realtime graphics on a local machine — scripting, local TTS and voice cloning, generated or produced music, beat-accurate motion graphics, screen-captured software demos with hardware control, automated editing, captions and per-platform delivery. Use when a task asks for a tutorial video, lesson, explainer, DAW/Blender/TouchDesigner demo recording, music-reactive visual, or a repeatable pipeline that turns a topic into a published cut without a studio.
license: MIT
metadata:
  version: 1.0.0
  requires:
    - python>=3.11
    - ffmpeg
    - optional: ollama, blender, davinci-resolve, obs-studio, reaper
---

# video-creator

One topic in, one published cut out. Everything below runs locally; the network is a flag, never a dependency.

## When to use

- A lesson, explainer, tutorial or demo that teaches music, audio engineering, video or realtime graphics.
- A screen recording of real software (DAW, Blender, TouchDesigner, Resolve) that must become a structured video.
- A series that needs the same look, sound and delivery every episode.
- Beat-synced visual work where graphics must land on the grid, not near it.

## When not to use

- Talking-head vlogs with no screen content — the pipeline's value is in capture and graphics, not in camera work.
- Anything requiring a non-commercial model or asset. The licence gate stops it; do not "just this once" past it.
- A one-off 15-second clip: `ffmpeg` alone is faster than this pipeline's contracts.

## The pipeline

| # | Stage | Command | Produces |
|---|---|---|---|
| 1 | script | `vp run script` | `script.json` |
| 2 | voice | `vp run voice` | `voice/manifest.json` + wav |
| 3 | music | `vp run music` | `music/bed.wav` (+ stems) |
| 4 | analysis | `vp run analysis` | `analysis/features.json` |
| 5 | visuals | `vp run visuals` | `visuals/*.mov` ProRes 4444 |
| 6 | capture | `vp run capture` | `capture/*.mkv` + `markers.json` |
| 7 | edit | `vp run edit` | `edit/timeline.otio` |
| 8 | captions | `vp run captions` | `captions/*.srt/.vtt` |
| 9 | mix | `vp run mix` | `mix/master.wav` |
| 10 | deliver | `vp run deliver` | platform mp4s |
| 11 | archive | `vp run archive` | `archive/index.json` |

`vp` is `python <skill>/../pipeline/orchestrate.py`. Every stage is idempotent: it hashes its inputs, its config and its tool version, and skips on a cache hit. `--dry-run` resolves the whole graph and exits 0 without touching anything.

## Decision rules

**Tier first.** Read the machine before choosing a model: `vp capabilities`. It reports VRAM, free VRAM, and which adapters exist.

| Tier | VRAM | Consequence |
|---|---|---|
| T0 | 8 GB (≈6.8 free) | Kokoro drafts, GPT-SoVITS finals, SDXL 1024, Wan 1.3B at 480p ≤4 s, Demucs `--segment 8` |
| T1 | 12–16 GB | + CosyVoice2, SDXL batches, Wan at 720p |
| T2 | 24 GB | + RoFormer stems, FLUX.1-schnell Q8, Wan 2.2 5B |
| T3 | 32 GB+ | + FLUX BF16, Wan 2.2 14B, parallel generations |
| CPX | no GPU | Kokoro/Piper, Manim, FFmpeg, Kdenlive/`melt`; no local video gen, no realtime TD |

**Engine per job, not per preference:**

| Job | Engine | Why not the obvious one |
|---|---|---|
| Recurring title cards, lower thirds | Fusion macro with exposed parameters | AE needs `aerender` and a subscription seat for what a macro does for free |
| Diagrams, waveforms, EQ curves, math | Manim CE | Frame-accurate, deterministic, CPU-only |
| Procedural / 3D / data-driven | Blender `-b -P` | Geometry Nodes as parameters; artwork licence unambiguous |
| Beat-synced backgrounds | FFmpeg + `features.json`, or Blender | `lut3d` costs 11× `curves`; grade elsewhere |
| Realtime graphics demo | TouchDesigner, recorded live | It is a performance instrument, not a renderer |
| Assembly | Resolve Studio + OTIO | FFmpeg concat is the fallback, not the editor |
| Platform encodes | FFmpeg | Resolve presets give one file per platform with no caption/safe-area control |

**8 GB rules that are not negotiable:** plan against 6.8 GB free, not 8. Anything the surveys mark `offload`/`tile` is baked, not previewed. Never run a Blender render and a TouchDesigner capture in the same hour. Encode 4K with NVENC or not at all.

## Quality gates (all must pass before deliver)

1. **Beats land.** For any beat-synced cut, marker times are within ±1 frame of `features.json.beat_grid.times_s`, and `offset_ms` is calibrated, not assumed.
2. **Voice is intelligible and level.** Integrated loudness −14 LUFS ±0.5 for YouTube/TikTok/Reels, true peak ≤ −1 dBTP, dialogue 6–9 LU above the bed.
3. **Captions match the voice.** Word error on names and jargon is zero after the glossary pass.
4. **Alpha is real.** Every overlay is ProRes 4444 `yuva444p10le`; WebM alpha is delivery-only because FFmpeg cannot read its own VP9 alpha back.
5. **Nothing unattributed.** Every asset has a `provenance.json` with licence, source URL, author and credit string.
6. **No dialog boxes.** Every stage exits with a code; a stage that needs a human says so and stops.

## Licence gate — fail closed

`vp licence check` must exit 0 before `deliver` and again before `archive`. It exits 3 and names the file when it finds any of:

- model weights under a non-commercial or research licence (CC-BY-NC, CPML, community/research terms), including transitive ones pulled in by a pipeline dependency;
- an asset whose platform scope does not cover the target platform;
- a font, LUT, preset, IR, sample pack or plugin whose terms are "personal use" or unread;
- a generated asset whose parent checkpoint has no `licence.json` sidecar.

**Never** substitute a model or asset to get past the gate. Name the blocked item and the passing replacement, and stop.

## Degradation ladder

| Missing | Do this | Say this |
|---|---|---|
| GPU | `--tier CPX`: Kokoro/Piper, Manim, FFmpeg | "Rendering on CPU; visuals limited to diagrams and plates." |
| Ollama | template `script.json`, ask the human for the outline | "No local LLM; I need the outline or I write a thinner script." |
| Blender | Manim + FFmpeg plates | "3D inserts unavailable; using 2D diagrams." |
| Resolve | FFmpeg/OTIO assembly, `melt` fallback | "Rough cut only; no colour grade." |
| OBS | FFmpeg `ddagrab`; markers typed by hand | "Capture is headless; step markers must be timestamped manually." |
| TTS model | Piper, or record with the owner's mic | "Using a stock voice; clone not available." |

Always state which rung you are on. A silent fallback that produces a worse video is the worst outcome in this pipeline.

## Checkpoints — three, and only three

1. **After `script`** — show the outline, segment count and estimated duration. Wait for approval.
2. **After `edit`** — show the rough cut and the chapter list. Wait for approval.
3. **Before `deliver`** — show the licence report (counts, attributions, blocked list). Wait for approval.

Between checkpoints, run. Do not ask permission for reversible work, and do not proceed past a blocked licence.

## References

| File | Read it when |
|---|---|
| `references/tools.md` | choosing an engine, or a tool is missing |
| `references/models-and-licences.md` | picking a model, or auditing an asset — the licence matrix lives here |
| `references/capture-and-control.md` | recording a demo, wiring a controller, setting markers |
| `references/delivery-specs.md` | encoding for a platform, captions, thumbnails, chapters |
| `references/agent-portability.md` | installing into a specific agent, or when the agent has no shell |
