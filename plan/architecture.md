# Architecture — local-first educational video pipeline

**Version 1.0 · 2026-12-05 · reference machine: RTX 3070, 8 GB VRAM, Windows**
Input: `research/00-brief.md` … `research/09-skill-standards.md`. Where a survey and a measured number disagree, the measurement wins; where a vendor claim and a licence file disagree, the licence file wins.

---

## 1. Design principles

1. **Local-first, network-optional.** Every stage runs with no internet; cloud is a flag, never a dependency.
2. **Deterministic.** Same inputs plus same config produce the same bytes; every render records engine, version and seed.
3. **Licence-gated, fail-closed.** A stage refuses to consume an asset or model without a licence record that passes the commercial test. Deny by default.
4. **Tiered by configuration.** T0→T3 and CPX differ only in `config/tiers.json`; no stage is rewritten for a bigger card.
5. **Agent-drivable.** Every stage is a CLI with a JSON manifest and a real exit code. No stage ends in a dialog box.
6. **Human-checkpointed.** Three stops only — script approval, rough-cut approval, licence review — because an agent that never asks is an agent that ships a wrong video quickly.

---

## 2. Stage graph

```mermaid
flowchart LR
  T[topic.md] --> S[script]
  S -->|script.json| V[voice]
  S --> M[music]
  M -->|music/bed.wav| A[analysis]
  A -->|features.json| X[visuals]
  S --> X
  V -->|voice/manifest.json| C[captions]
  CAP[capture + markers.json] --> E[edit]
  X -->|visuals/*.mov| E
  V -->|wav/*| E
  A -->|features.json| E
  E -->|timeline.otio| MIX[mix]
  MIX -->|master.wav| D[deliver]
  C --> D
  D -->|*.mp4 + srt/vtt| AR[archive]
```

| Stage | In | Primary | Fallback | Out | Tier | Failure mode |
|---|---|---|---|---|---|---|
| **script** | topic.md, style guide | Ollama Qwen3-8B Q4_K_M, JSON-schema + repair×2 | template + human outline | `script.json` | T0 | schema invalid → exit 4 |
| **voice** | script.json narration | GPT-SoVITS (final), Kokoro-82M (draft) | CosyVoice2, or the owner's mic | `voice/manifest.json` + `wav/*.wav` 48k/24 | T0 | model licence missing → exit 3 |
| **music** | brief, key, tempo, duration | FL Studio session rendered by hand (owned) | ACE-Step v1 generated bed | `music/bed.wav` + `music/stems/*` | T0/T1 | no unattended FL render → checkpoint |
| **analysis** | bed.wav | librosa 0.11 + Beat This! 1.1 | BeatNet 1.2 (realtime), Sonic Visualiser | `analysis/features.json` | T0 CPU | grid confidence < 0.6 → warn |
| **visuals** | script.json + features.json | Blender 5.2.3 `-b -P` (procedural), Manim CE (diagrams), Fusion macros (cards by hand) | FFmpeg/glslViewer, AE via `aerender` | `visuals/*.mov` ProRes 4444 + manifest | T0 | alpha not ProRes → reject |
| **capture** | step list, controller map | OBS 33 + obs-websocket + Advanced Scene Switcher | FFmpeg `ddagrab`/`gdigrab` | `capture/*.mkv` + `markers.json` | T0 | dropped frames → abort take |
| **edit** | visuals, capture, voice, features, markers | Resolve Studio 21 via `resolve` module + OTIO 0.18.1 | FFmpeg concat + MoviePy compose | `edit/timeline.otio` + rough cut | T1 | free-build scripting unconfirmed → Studio |
| **captions** | script.json + master audio | faster-whisper large-v3 `int8_float16` + WhisperX align | forced alignment from script | `captions/*.srt/.vtt/.ass` | T0 | WER on proper nouns → glossary pass |
| **mix** | voice, bed, SFX | Reaper 7.86 `-renderproject` (bus) + Matchering/pedalboard | FFmpeg two-pass `loudnorm` | `mix/master.wav` + `loudness.json` | T0 | true peak > −1 dBTP → remaster |
| **deliver** | master + captions + thumb | FFmpeg 8.1.1 (measured) / 9.1 | Resolve render queue | platform `*.mp4` + sidecars | T0 | bitrate/level out of spec → exit 4 |
| **archive** | all manifests | content-hash index + licence re-check | — | `archive/index.json` | all | licence record missing → exit 3 |

**Why these primaries.** Blender and Manim can be driven head-less and their output licence is unambiguous; Fusion macros need no code for the recurring card system; AE stays only as the `aerender` template-compatibility layer because its scripting host is mid-migration to UXP (research/01 §unverified 9). Resolve Studio is bought rather than bet against the free build's `resolve` module, which research/05 flags as its single most load-bearing unknown.

---

## 3. Data contracts

### 3.1 `script.json`
```json
{"version":"1.0","project":"ep14","title":"Sidechain compression, audibly","audience":"intermediate",
 "objectives":["hear the pump","measure the gain reduction"],
 "segments":[
   {"id":"s01","kind":"intro","narration":"...","on_screen":["title card"],"broll":[],"duration_s":18},
   {"id":"s04","kind":"demo","narration":"...","on_screen":["FL Studio mixer"],"capture":"demo-sidechain","duration_s":96}],
 "cues":[{"at_s":12.4,"type":"lower_third","text":"Attack 6 ms · Release 140 ms"}]}
```
`kind ∈ {intro,teach,demo,recap,outro}`. `capture` names a folder under `capture/`.

### 3.2 `analysis/features.json`
```json
{"version":"1.0","source":"music/bed.wav","sample_rate":48000,"duration_s":312.44,
 "tempo":{"bpm":124.02,"confidence":0.93,"engine":"beat_this-1.1"},
 "beat_grid":{"times_s":[0.484,0.968,1.452],"downbeats_s":[0.484],"confidence":0.88},
 "offset_ms":-12.0,"calibration":{"method":"click_flash","verified_at":"2026-12-05T18:20:00Z"},
 "onsets_s":[0.49,1.02],"envelope":{"hop_s":0.01,"rms":[...]},
 "bands":{"low":[...],"mid":[...],"high":[...]},
 "sections":[{"start_s":0,"end_s":32.2,"label":"intro","energy":0.31}],
 "key":{"tonic":"F#","mode":"minor","confidence":0.71},
 "loudness":{"integrated_lufs":-14.2,"true_peak_dbfs":-1.1}}
```
`offset_ms` is the single number that makes beat-sync correct on screen. It is re-measured whenever OBS, the capture device or the output route changes; an uncalibrated grid is a warning, not a silent pass.

### 3.3 `markers.json`
```json
{"version":"1.0","session":"2026-12-05-resolve","fps":60,
 "markers":[{"t_s":12.34,"kind":"step","label":"open Fairlight","scene":"daw"},
            {"t_s":45.10,"kind":"retake","label":"fumbled the click"}]}
```
`kind ∈ {step,retake,highlight,chapter}`. Steps become OTIO markers and chapters; retakes become cut candidates.

### 3.4 `deliver/manifest.json`
```json
{"version":"1.0","outputs":[
 {"platform":"youtube","path":"deliver/yt-16x9.mp4","codec":"h264","w":1920,"h":1080,"fps":30,
  "v_bitrate":"12M","audio":"aac 48k 384k","lufs":-14.0,"captions":"deliver/yt.en.srt"}]}
```

---

## 4. Tier matrix

| | T0 (now) | T1 | T2 | T3 |
|---|---|---|---|---|
| GPU / VRAM | 3070, 8 GB (≈6.8 GB free) | 12–16 GB | 24 GB | 32 GB+ (5090) |
| Script LLM | Qwen3-8B Q4_K_M | Qwen3-14B Q4 | Qwen3-32B Q4 | Qwen3-32B Q5 / 72B Q3 |
| TTS | Kokoro (draft) + GPT-SoVITS (final) | + CosyVoice2 | + Chatterbox | + Best-of-breed, batch all takes |
| Music gen | ACE-Step, short cues | ACE-Step full songs | + Stable Audio (licence-checked) | parallel generations |
| Stems | Demucs v4 `--segment 8` | Demucs full | RoFormer/MSST | RoFormer + ensemble |
| Image | SDXL 1024, tiled VAE | SDXL batch 4 | FLUX.1-schnell Q8 | FLUX.1-schnell BF16 |
| Video gen | Wan 2.1 1.3B, 480p, ≤4 s | Wan 2.1 1.3B 720p | Wan 2.2 5B | Wan 2.2 14B |
| Upscale | Real-ESRGAN tiled | Real-ESRGAN x4 | SwinIR | SwinIR + RIFE |
| Edit | FFmpeg/OTIO assembly | Resolve Studio scripting | same | same + render farm |
| 5-min video, wall clock (est., unmeasured) | 3–6 h | 1.5–3 h | 40–90 min | 20–45 min |
| Config key | `"tier":"T0"` | `"T1"` | `"T2"` | `"T3"` |

**CPX path.** libsrosa + Beat This! on CPU, Kokoro + Piper, SDXL at 512 with 20 steps or no generation at all, Manim + FFmpeg for visuals, Kdenlive/`melt` instead of Resolve, FFmpeg for delivery. Everything except local video generation and realtime TouchDesigner survives; frame rates halve.

**Scaling rule.** A tier change may alter model, quantisation and resolution. It may not alter stage boundaries, file formats or manifest fields. If a change needs a new field, that is a schema version bump, not a tier.

---

## 5. Capture and control

**Scene set (OBS 33.0.3):** `CAM`, `SCREEN-DAW`, `SCREEN-BLENDER`, `SCREEN-TD`, `SLIDE`, `PIP`, `TITLE`. One profile per episode; Advanced Scene Switcher macros exported to `capture/macros/*.json` and version-controlled.

**Audio routing.** VoiceMeeter Banana: hardware in on strip 1, DAW on strip 2 (ASIO, so the DAW renders while OBS hears it), system on strip 3, virtual cable as the OBS device. Rule that matters more than any tool: **one clock domain** — the DAW's multitrack is recorded separately from the capture and aligned by clap, never by hope.

**Controller map (Stream Deck MK.2 + Companion + AutoHotkey v2 — the cheap first buy at US$119.99):**

| Key | Action | Path |
|---|---|---|
| 1–4 | scene CAM / DAW / BLENDER / TD | OBS websocket |
| 5 | start/stop recording | OBS websocket |
| 6 | **step marker** | AHK writes `{t_s, kind:"step"}` to `markers.json` |
| 7 | **retake marker** | AHK, same file, `kind:"retake"` |
| 8 | mute mic | OBS |
| 9 | punch-in zoom | Resolve/Companion page 2 |
| 10 | save + version comp | keystroke to AE/Blender |
| 11 | play/stop DAW transport | MIDI or keystroke |
| 12 | screenshot still | OBS source record |

Upgrade path only when forced: Stream Deck XL (US$199) when 15 keys stop being enough, plus one fader surface (Launch Control XL for Ableton-first, Faderport/X-Touch for Mackie/HUI across FL and Resolve). Everything above that — Stream Deck Studio, Loupedeck, TourBox, Monogram — adds footprint, not bindings.

**Markers → timeline.** `markers.json` → `otio` markers + chapters. A retake marker trims from that point to the next step marker. Chapter titles come from the step labels, so the video's chapters and the tutorial's steps are the same list.

**8 GB reality.** Running FL/Ableton, Blender and TouchDesigner while OBS records will starve the GPU. The schedule that works: capture the software demo with OBS and nothing else GPU-heavy; render the procedural visuals afterwards from `features.json`; composite in Resolve. Do not attempt realtime TD capture and a Blender render in the same hour.

---

## 6. Look and sound kit

**Bench Light (video, FFmpeg, measured):** `curves=preset=strong_contrast` → `gblur=sigma=40` screen-blended at 0.30 → `rgbashift=rh=3:bh=-3` → `noise=alls=10:allf=t+u` → `vignette=PI/5`. Three-layer texture stack measured at 2.6× realtime at 1080p — the whole live budget.

**Bench Sound (audio, measured):** `highpass=f=80` → `equalizer=f=250:t=q:w=1:g=-3` → `equalizer=f=3400:t=q:w=1.2:g=2.5` → `acompressor=threshold=0.08:ratio=3:attack=6:release=140:makeup=3` → `afir` convolution → `alimiter=limit=0.891` → two-pass `loudnorm`. Voice chain measured −24.0 → −14.5 LUFS at 400× realtime.

**Baked, never live:** halation/CA/ghosting at 4K (0.6–0.7× realtime each), any `lut3d` (0.9× — eleven times the cost of `curves` for the same look), datamosh, Blender simulation caches, the 4K encode unless it is NVENC (5.3× vs x264 0.5×).

---

## 7. Paid anchors — where they win, where they are replaced

| Anchor | Wins at | Replaced by | Handoff |
|---|---|---|---|
| After Effects | template compatibility, one-off comps | Blender/Manim for anything repeated | `.aep` → `aerender` → ProRes 4444 |
| Premiere / AME | hand fixes, client review | removed from the automated path | EDL/XML one-way only |
| FL Studio | pattern-based music, teaching surface | ACE-Step for throwaway beds | `bed.wav` + stems, rendered by hand |
| Ableton + Max | sound design, device teaching | none | `bed.wav`, Live set archived |
| TouchDesigner | realtime graphics episodes | Resolve for anything not realtime | Spout/NDI → OBS, or movie record |
| Resolve + Fusion | edit, grade, delivery master | FFmpeg for platform encodes | `timeline.otio`, `EXPORT_OTIO` |

**Bought, not free:** Resolve Studio 21 (US$295) and Reaper (US$60). Both purchases remove a guess: Studio removes the free-build scripting unknown, Reaper is the only unattended audio render in the set.

---

## 8. Risk register

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| 1 | A non-commercial model ships in a monetised video | M | H | `licence.json` sidecar per weights file; adapters refuse to load without it; gate exits 3 |
| 2 | TouchDesigner key is Non-Commercial (1280 cap, no paid work) | M | H | Check key type on the reference machine before the first TD episode |
| 3 | Beat grid wrong by a fixed offset | H | M | `offset_ms` + click-flash calibration; re-run on any route change |
| 4 | Free plugins with "personal use" terms (Vital, Valhalla, TDR, Kilohearts) | M | H | Read each EULA once; record in `licences.json`; substitute if unclear |
| 5 | OTIO/MoviePy/auto-editor are stale (13–19 months) | H | M | Vendor OTIO; own a 40-line `timeline.json` fallback reader |
| 6 | OBS plugin chain breaks on upgrade | H | M | Pin OBS; rehearse the stack once per upgrade |
| 7 | 8 GB treated as 8, not 6.8 | H | M | Tier table uses free VRAM; `offload/tile` where the survey says so |
| 8 | Output looks AI-generated | H | M | Real footage and real software first; LoRA for stills; grain and grade from §6 |
| 9 | Licence drift in stock libraries | M | M | `terms_snapshot_sha256` + `platform_scope` per asset; archive re-check |
| 10 | A stage silently produces nothing | M | H | Structured `skipped` results, non-zero exits, run manifest diffed against expectation |

---

## 9. Build order

> Superseded by `roadmap.md` (v2, 2026-12-06). Kept for history.

**Week 1 — one 60-second video, end to end.** FFmpeg + librosa + Beat This! + faster-whisper + Ollama/Qwen3-8B. Script → TTS (Kokoro) → features.json → one Blender title card → FFmpeg assembly → captions → loudnorm → mp4. No Resolve, no OBS. Proves the contracts.

**Week 2 — the recording.** OBS 33 + websocket + Advanced Scene Switcher + VoiceMeeter + Stream Deck MK.2 + the marker hotkey. Record a 5-minute DAW demo, markers to chapters, cut in Resolve, deliver.

**Week 3–4 — the look and the voice.** Bench Light/Sound baked into `fx.py`; GPT-SoVITS voice; ACE-Step beds; SDXL stills with a channel LoRA; licence gate wired into every stage.

**Day 60.** Resolve Studio scripting replaces manual edit; OTIO spine; auto-editor first-pass silence cut; three-platform delivery from one master.

**Day 90.** Tier T1/T2 config proven on borrowed or upgraded hardware; Wan 2.2 for one b-roll shot per episode; archive index with licence re-check.

---

## 10. Open decisions

| Decision | Recommendation | Cost of guessing wrong |
|---|---|---|
| Buy Resolve Studio now? | Yes, US$295 | A week lost to free-build scripting limits |
| Reaper alongside FL/Ableton? | Yes, US$60, as the audio bus only | Every mix stays manual |
| TouchDesigner Commercial key? | Only if TD episodes are monetised — check the current key first | 1280×1280 cap on a paid video |
| Voice: clone or own mic? | Own mic for trust, GPT-SoVITS for scale | A cloned voice on a teaching channel reads as fake |
| Music: generate or produce? | Produce in FL for the theme; generate only transitions | Generic beds that sound like everyone else's |
