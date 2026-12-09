# 00 — Research brief: the shared contract

**Run date:** 2026-12-05 · **Brief version:** 1.0
**Consumers:** researchers 01–09, verifiers A–C, then architect, skill-author, pipeline-author, matrix-author.

This file is a contract, not a survey. It fixes the vocabulary, filenames, field names, evidence rules and licence test that nine parallel research files must obey, so that their output can be merged, diffed and checked without anyone re-interpreting a word. It contains exactly two tool records — After Effects and Piper — and those exist only to show the required shape. Every other tool in this programme is named by the researchers, not by this file.

**Order of precedence when sources disagree:** a live vendor page (read during this run) beats a verifier correction, which beats a research file, which beats this brief. The brief was written before the research; it cannot know more than the researcher who read the page. When you contradict this file, say so in one line at the top of your verdict paragraph and let the verifier arbitrate.

---

## 1. Objective and audience

The pipeline serves one person — a working educator who already owns After Effects, Premiere, DaVinci Resolve/Fusion, Blender, FL Studio, Ableton Live with Max, TouchDesigner and OBS — and it must let that person publish teaching material about music, audio engineering, video and realtime graphics without hiring an editor, a narrator or a motion designer. A finished video is a 5–20 minute 16:9 YouTube cut plus 3–5 vertical Shorts/Reels/TikToks derived from the same timeline, in which the software being taught is visibly driven on screen, the narration is intelligible and correctly levelled, the music never fights the voice, every beat-synced graphic lands on the beat grid, captions are burned or sidecarred per platform, and every asset in it carries a licence that permits monetised publication. The build target is a Windows machine with an RTX 3070 and 8 GB of VRAM today, scaling to 16, 24 and 32 GB cards and degrading to a CPU-only path by changing configuration, not by rewriting the pipeline.

---

## 2. The nine research topics

Write to exactly these paths. One file per topic, Markdown, under 900 lines, ending in a verdict paragraph.

| # | File | The question this file must answer |
|---|---|---|
| 01 | `research/01-motion.md` | What can an agent drive frame-accurately and repeatably to make the moving picture — After Effects, Blender, Fusion, Natron, Manim, Motion Canvas, Remotion, Rive, p5/Three, Cables, vvvv, TouchDesigner, Resolume, FFmpeg and GLSL — and exactly where does each stop being automatable? |
| 02 | `research/02-audio-analysis.md` | What is the single normalised feature JSON (tempo, beat grid with confidence, onsets, envelopes, bands, sections, key) that every downstream visual engine can read, which libraries produce it offline versus in realtime, and how is drift and latency calibrated? |
| 03 | `research/03-daw.md` | Where do FL Studio and Ableton stop and Reaper begin for a tutorial studio that must render unattended, and what is the cheapest repeatable path from session to mastered WAV? |
| 04 | `research/04-local-models.md` | Which local models — TTS, voice cloning, music, stems, ASR, LLM, image, video, lip-sync, upscale — can this channel legally ship in monetised videos at 8 GB, at what quantisation, and at what honest cost per minute of output? |
| 05 | `research/05-edit-finish.md` | What is the deterministic assembly-and-delivery backbone — Resolve scripting, OTIO, FFmpeg, the encode ladder, caption formats, platform specs — that turns artefacts into publishable files with no human in the timeline? |
| 06 | `research/06-assets.md` | Which free libraries are reachable by API or bulk download, under which licence per item, and how is attribution automated so no video can ship with an unattributed CC BY asset? |
| 07 | `research/07-fx.md` | What is the channel's reusable look and sound — free shader packs, overlays, grain, LUTs, VST chains, mastering recipes — and which parts must be baked rather than previewed on 8 GB? |
| 08 | `research/08-capture.md` | How is a DAW, Blender and TouchDesigner captured in one session with clean audio, no dropped frames, and hardware control an operator can actually reach while talking? |
| 09 | `research/09-skill-standards.md` | What package format lets one skill run under Claude Code, Cursor, Codex, Gemini CLI and a bare shell agent, with machine-checkable stage manifests and a licence gate that fails closed? |

**Ownership rule.** Each file owns the slots listed against it in §3. You may mention another file's tool only where a handoff needs it (the file format, the adapter, the licence) and then you must name the owning file. You may not survey it. The verifiers treat duplicated surveys as a defect.

---

## 3. The slots — shared vocabulary

A slot is a stage contract: an artefact goes in, a different artefact comes out, and any tool that honours the contract can fill it. Slots are not departments and not tools. Use these fourteen names verbatim, in this order, in every table and every manifest.

| Slot | Enters | Leaves | Kinds of tool that fill it | Owning file |
|---|---|---|---|---|
| **SCRIPT** | topic, audience level, learning objectives, channel style guide | `script.json` — segments, narration text, on-screen actions, b-roll cues, per-segment duration estimate | local LLM via Ollama/llama.cpp, prompt templates, human outline | 04, 09 |
| **VOICE** | `script.json` narration blocks | `voice/manifest.json` + per-segment `wav/` at 48 kHz/24-bit, word or phoneme timings | local TTS, voice cloning, RVC, or the owner's own mic take edited in a DAW | 04, 03 |
| **MUSIC** | mood/brief, key, tempo, target duration | `music/bed.wav` + `music/stems/*.wav`, loop points, section map | DAW production (FL, Ableton, Reaper), local music generation, CC-licensed library music | 03, 04, 06 |
| **ANALYSIS** | final mixed music bed and/or the voice track | `analysis/features.json` — tempo, beat grid + confidence, onsets, RMS/peak envelope, bands, sections, key, offset | librosa, Essentia, aubio, madmom, BeatNet, allin1, Vamp, pyloudnorm, FFmpeg ebur128 | 02 |
| **VISUALS** | `script.json` + `features.json` + brand kit | `visuals/*.mov` ProRes 4444, `*.png` sequences, or `*.webm` VP9 alpha; plus a render manifest | AE, Blender, Fusion, Manim, Motion Canvas, Remotion, TouchDesigner, FFmpeg/GLSL, generated image/video | 01, 04 |
| **CAPTURE** | the software to be demonstrated, a step list, a controller map | screen `*.mkv`/ProRes, system and mic audio, `markers.json` with step boundaries, chapter titles | OBS + websocket, capture APIs, FFmpeg gdigrab/ddagrab, ShareX, hardware controllers, AutoHotkey | 08 |
| **FX** | plates, overlays, audio stems | graded/composited plates, overlay elements, processed audio | shader packs, ISF/ShaderToy, Blender addons, Natron gizmos, AE templates, VST chains, sox, convolution IRs | 07 |
| **EDIT** | visuals, capture, voice, music, `markers.json` | `edit/timeline.otio` + a rendered rough cut | Resolve (scripted), Premiere, AE, FFmpeg, MoviePy, auto-editor, OTIO as the spine | 05, 01 |
| **MIX** | voice, music bed, SFX, stems | `mix/master.wav` 48 kHz/24-bit + `loudness.json` per platform | DAW mastering, Matchering, pedalboard, FFmpeg loudnorm two-pass, pyloudnorm | 03, 07, 02 |
| **CAPTIONS** | `script.json` + `voice/manifest.json` + master audio | `captions/*.srt`, `*.vtt`, `*.ass`, plus a burn-in decision per platform | faster-whisper, WhisperX, stable-ts, forced alignment, Resolve subtitle track, FFmpeg subtitles filter | 04, 05 |
| **DELIVER** | master + captions + thumbnail + metadata | platform `*.mp4` per spec, sidecar captions, chapter list, thumbnail PNG, upload manifest | Resolve render queue, FFmpeg/NVENC, Media Encoder, platform APIs | 05 |
| **ASSETS** | search terms, style references | downloaded files + `provenance.json` sidecar per asset with licence, source URL, author, attribution string | stock APIs, museum/archive APIs, font and icon libraries, 3D/HDRIs, local catalogue with content hashes | 06 |
| **ORCHESTRATION** | project config, tier, stage graph | `run manifest`, cache keys, exit codes, agent-facing skill package | runner scripts, JSON Schema manifests, MCP servers, CLI adapters, Ollama, ComfyUI API | 09 |
| **CONTROL** | operator intent (mark a step, punch in, switch scene, retake) | hardware events → actions in AE/Resolve/FL/Ableton/TouchDesigner/OBS, or timestamp markers | Stream Deck + Companion, Loupedeck, TourBox, ShuttlePRO, SpaceMouse, MIDI surfaces, AutoHotkey | 08 |

**Slot rules**

1. One primary tool per slot per tier. Alternatives go in the same file under an "alternatives considered and rejected" heading with a one-line reason. A menu is not a recommendation.
2. A tool may serve several slots (Resolve serves EDIT, MIX, DELIVER, CAPTIONS). In a table it gets one row per slot it actually fills, because its licence and VRAM story differ by use.
3. If a slot's output format is not named in §8, you are inventing an interface. Say so before you do it.
4. CONTROL is hardware plus the software that binds it. A controller without a named binding path (SDK, plugin, MIDI map, keystroke) is a shopping suggestion, not a recommendation.

---

## 4. The tier ladder

Five tiers, these exact labels, everywhere. Tiers are defined by VRAM and system RAM, not by card model; the card names are examples of what lands in the band.

| Tier | VRAM | System RAM | Example hardware | What the tier is for | Config consequence |
|---|---|---|---|---|---|
| **T0** | 8 GB | 32 GB | RTX 3070 — the machine owned today | Every stage runs; heavy generative work is quantised, tiled or deferred | Baseline profile; every adapter must have a T0 path or an explicit "impossible" entry |
| **T1** | 12–16 GB | 64 GB | RTX 3060 12 GB, 4070 12 GB, 4070 Ti Super 16 GB, 5070 Ti 16 GB | Larger checkpoints at usable speed; video generation becomes possible at low resolution/short length | Same adapters, higher-precision weights, larger batch, longer clip caps |
| **T2** | 24 GB | 64–128 GB | RTX 3090, 4090 | Full-precision image models without tiling; video generation at usable length; concurrent DAW + Blender + OBS | Model variant and resolution change; no code change |
| **T3** | 32 GB+ | 128 GB | RTX 5090 class, or a rented cloud GPU for a single job | Everything local at once, no offload; the tier where long-form generative video is comfortable | Top model variant per slot; optional cloud burst for peak jobs |
| **CPX** | 0 (integrated graphics) | 32 GB | Any modern 8-core CPU, Intel Iris/UHD or AMD Radeon integrated | Editing, capture, DAW work, FFmpeg, Manim, scripted Resolve/AE, CPU TTS and ASR still run; diffusion and most video models do not | CPU adapters selected, GPU adapters disabled, generative slots replaced by library assets or human work |

**The rule that makes the ladder real.** Every recommendation in every file must carry a minimum tier and a T0 disposition, drawn from this closed vocabulary:

| T0 disposition | Means | What the researcher must supply |
|---|---|---|
| `fits` | Runs at T0 at the stated quality without tricks | A measured or vendor-documented VRAM figure, and the batch/resolution assumed |
| `quantise:<scheme>` | Runs at T0 only with reduced precision weights | The exact scheme (e.g. GGUF Q4_K_M, fp8, nf4, fp16→bf16), the quality cost, and whether the scheme is officially supported or community-converted |
| `offload/tile` | Runs at T0 by moving work to RAM or tiles | The mechanism (CPU offload, sequential offload, tiled VAE, sequential ControlNet) and the time penalty |
| `cloud` | Not viable locally at T0; rent for the job | The class of rented GPU and the per-job cost basis |
| `impossible` | Does not run at T0 at any acceptable quality or time | What the pipeline substitutes, named |

A file that says "works on 8 GB" without one of those five words is not finished. The same applies to CPX: state explicitly which slots survive and which do not.

**Scaling rule.** Tier changes must be data, not code: one config file selects adapter, model variant, quantisation, resolution and concurrency per slot. If your recommendation cannot be expressed as a row in that config, it does not fit the architecture.

**8 GB honesty rule.** Do not assert what fits from memory, a Reddit thread, or a model card's "requirements" line. Acceptable evidence, in order: a number you produced by running it on this machine during the run; a vendor or maintainer statement with a URL; a widely reproduced community figure labelled PROBABLE with the source. Everything else is UNVERIFIED and counted.

---

## 5. The required entry shape for a tool

Every tool, model, asset library, plugin or controller gets one record with these fields. In a comparison table you may drop `last_release`, `maintained` and `confidence` into a footnote column, but the record exists in full somewhere in the file.

| Field | Required content | Allowed values / format |
|---|---|---|
| `name` | Canonical product name plus the version you actually checked | e.g. `After Effects 26.3`, `piper-tts 1.8.0` |
| `slot` | Which slots it fills, primary first | SCRIPT … CONTROL, from §3 |
| `licence_class` | Which licence decides the verdict: code, weights, asset, plugin | one or more of `code` / `weights` / `asset` / `plugin` |
| `licence_code` | Source-code licence | SPDX id (`MIT`, `Apache-2.0`, `GPL-3.0-or-later`), or `proprietary:<EULA name>`, or `none stated` |
| `licence_weights` | Model-weights licence, separately | SPDX or custom id, `per-checkpoint: see model card`, or `n/a` |
| `licence_asset` | Output/asset licence, separately | e.g. `CC-BY-4.0`, `OFL-1.1`, `n/a` |
| `licence_plugin` | Plugin/host-integration licence, separately | e.g. `proprietary`, `GPL-3.0` (host boundary matters), `n/a` |
| `price_today` | Price with currency, billing basis, date and what it includes | `free`, `free tier: <limits>`, `US$X one-time`, `US$X/mo (annual, billed monthly)`, `included in <owned licence>` |
| `platform` | Where it installs and runs | `Windows 10/11 x64` primary; add macOS/Linux only if the difference changes the recommendation |
| `min_vram_gb` | VRAM floor at the stated quality | integer, or `0 (CPU-bound)` with the qualifier |
| `tiers` | Tiers where it is a sane choice | subset of `T0 T1 T2 T3 CPX` |
| `t0_fallback` | The T0 disposition from §4 | `fits` / `quantise:<scheme>` / `offload/tile` / `cloud` / `impossible` |
| `last_release` + `maintained` | Date + version of the newest release, and maintenance status | `2026-09-05 (1.8.0)`; `yes` / `at-risk: no release in 12 months` / `abandoned` / `unknown` |
| `reason` | One sentence: the specific job it wins, not praise | prose, one sentence |
| `watchout` | One sentence: the thing that bites in this pipeline | prose, one sentence; `UNVERIFIED` marker goes here if anything is unconfirmed |
| `source` | The page you actually read, plus the date | URL + `read 2026-12-05` |
| `confidence` | Evidence grade | `VERIFIED` / `PROBABLE` / `UNVERIFIED` |

### Example record A — owned anchor, proprietary

| Field | Value |
|---|---|
| `name` | After Effects 26.3 |
| `slot` | VISUALS, FX, EDIT |
| `licence_class` | code (proprietary application) + plugin (third-party effects) |
| `licence_code` | `proprietary: Adobe Creative Cloud subscriber EULA`; seat-bound, subscription only, no perpetual option |
| `licence_weights` | `n/a` |
| `licence_asset` | `n/a` — output is yours; bundled fonts, templates and stock are separately licensed |
| `licence_plugin` | per plugin; many "free" AE plugins are personal-use only — check each |
| `price_today` | US$22.99/mo single-app, annual plan billed monthly (US list, excl. tax), as of 2026-12-05; already owned by this user |
| `platform` | Windows x64, macOS (Apple silicon native); the exact OS floor is part of the UNVERIFIED line below |
| `min_vram_gb` | 0 (CPU-bound renderer); GPU accelerates specific effects only. Adobe's requirements table did not render on this run, so the VRAM floor and the Windows/macOS version floor are UNVERIFIED |
| `tiers` | T0, T1, T2, T3, CPX (slower on CPX; no GPU-dependent effects) |
| `t0_fallback` | `fits` |
| `last_release` + `maintained` | 2026-06 (26.3); `yes` — rolling Creative Cloud releases |
| `reason` | The only owned application in the stack with a mature scripted render path (`aerender`), a native project format that survives round-tripping, and a decade of tutorial-grade motion templates to borrow from. |
| `watchout` | Subscription-gated and Windows licence-bound: any agent-driven render needs an activated seat on the render machine, and `.aep` automation breaks whenever the scripting host changes — pin a version per project. |
| `source` | https://www.adobe.com/products/aftereffects/plans.html and https://helpx.adobe.com/after-effects/system-requirements.html, read 2026-12-05 |
| `confidence` | VERIFIED (price from Adobe's own plan page text; version from Adobe's system-requirements page) |

### Example record B — free tool whose licence decides everything

| Field | Value |
|---|---|
| `name` | Piper (`piper-tts` 1.8.0) |
| `slot` | VOICE |
| `licence_class` | code + weights (two separate verdicts, and they disagree) |
| `licence_code` | `GPL-3.0-or-later` |
| `licence_weights` | per voice, from the voice's `MODEL_CARD`; the widely used `en_US-lessac-medium` card points at a dataset licence that is research-only and explicitly excludes commercial use |
| `licence_asset` | `n/a` — generated audio is not restricted by the code licence |
| `licence_plugin` | `n/a` |
| `price_today` | free |
| `platform` | Windows x64, Linux x86-64/ARM64, macOS (wheels present for all three); CPU-only inference |
| `min_vram_gb` | 0 (CPU) |
| `tiers` | T0, T1, T2, T3, CPX |
| `t0_fallback` | `fits` |
| `last_release` + `maintained` | 2026-09-05 (1.8.0); `yes` — active, though the Open Home Foundation is publicly looking for maintainers |
| `reason` | It is the only TTS here that needs no GPU at all — CPU-only ONNX wheels — which makes it the emergency voice on CPX and the cheap draft voice on T0. |
| `watchout` | The code is GPL-3.0-or-later (keep it behind a process boundary, never import it into distributed code), and the most-recommended voices are trained on research-only corpora — pick a voice whose own model card grants commercial use, or do not use it on monetised video. |
| `source` | https://pypi.org/project/piper-tts/ , https://github.com/OHF-Voice/piper1-gpl , https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/lessac/medium/MODEL_CARD , https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html — all read 2026-12-05 |
| `confidence` | VERIFIED for versions, code licence and the quoted voice card; the step from "training data is research-only" to "these weights are non-commercial" is an inference flagged PROBABLE, not a court ruling |

These two records are the only tools this brief surveys. Everything else is the researchers' job.

---

## 6. Confidence labels

Three labels, no others, applied per claim — not per tool. A record can be VERIFIED for its price and UNVERIFIED for its VRAM.

| Label | Test it must pass | How to write it |
|---|---|---|
| **VERIFIED** | You read the claim on a primary source during this run — vendor pricing page, repository, package index, release notes, licence text, or your own measurement — and you can quote the page. | Cite URL + read date. If the page is script-rendered and the number came from the page's own summary text, say so. |
| **PROBABLE** | Two independent secondary sources agree, or one primary source is one version behind, or the claim is a reasonable inference from a verified licence text. | Name the inference explicitly: "X follows from Y" is a different sentence from "X is stated". |
| **UNVERIFIED** | You could not confirm it live. Includes: prices and versions from memory, "free tier" terms you did not open, VRAM figures from a forum, benchmark numbers you did not run. | Mark it in the `watchout` field and in the running count. |

**Counting rule.** Every topic file ends with a line of exactly this form:

`Unverified: N claims — <one-line list>`

and a longer list in a `## Unverified` section if N > 1. The verifiers add these up; the architect and the report writer quote the total. A file with no count line is rejected. Do not pad the count with trivially checkable things to look diligent, and do not hide a load-bearing number inside VERIFIED prose.

**Version and date discipline.** Every tool row carries a release date. If the newest release is more than twelve months old, mark `at-risk`; if the repository is archived or the download is gone, mark `abandoned` and say what replaces it.

---

## 7. The commercial-use test

Monetised YouTube, TikTok, Instagram Reels and LinkedIn are commercial publication. Every asset, model and plugin in this pipeline is judged against that, not against "personal project". Non-commercial means non-commercial even when the file is free to download.

**Fails — do not ship, or ship only after a named replacement:**

| Class | Why it fails | Typical trap |
|---|---|---|
| CC BY-NC, BY-NC-SA, BY-NC-ND | The NC term forbids uses primarily intended for commercial advantage or monetary compensation | A beautiful loop pack, a font, a Blender addon's demo scenes |
| Research-only or evaluation-only dataset/model licences | Terms restrict use to research; derivatives inherit the restriction in practice | Voice and TTS weights trained on academic corpora; "for research purposes only" model cards |
| "Free for personal use" / non-commercial tiers | The free tier is the trap; the paid tier is the licence | Freemium plugins, watermark-free trials, "community edition" |
| CPML | Non-commercial model licence family | Fine-tunes and merges that inherit it |
| Stability AI community licences on the non-commercial variants | Commercial use requires a separate paid licence for those specific models | Video and audio models where the open model is the research one |
| Editorial-use-only stock | Editorial licences do not cover promotional or monetised teaching content | News footage, celebrity images, some museum photography |
| Platform-library-only assets | Licensed for use on that platform, not for your export | YouTube Audio Library tracks used in a TikTok cut |
| No licence stated | Default copyright: all rights reserved | "Free download" pages with no licence link |
| A real person's voice or likeness, cloned without consent | Not a licence class but a hard block; personality rights sit on top of every model licence | RVC/voice-clone models trained on a named creator |

**Passes — with the stated obligation:**

| Class | Obligation |
|---|---|
| CC0, Public Domain Mark, US federal public domain | None, but keep the provenance record anyway |
| CC BY 4.0 / 3.0 | Attribution in the video description and in the on-screen credits where practical; keep the TASL string (title, author, source, licence) in `provenance.json` |
| CC BY-SA | Attribution plus share-alike on any *adaptation* of the asset; using it unmodified inside a video is normally a collection, not an adaptation — record the reasoning per asset, do not assume |
| MIT, Apache-2.0, BSD | Keep the notice file; Apache-2.0 also carries a patent grant and a NOTICE requirement |
| GPL / AGPL / LGPL code | Usable as a separate process invoked over a CLI or socket; the rendered video is not a derivative. Never link or vendor the code into distributed pipeline code without accepting the copyleft |
| OFL fonts | Attribution, no selling the fonts alone, respect Reserved Font Names |
| Royalty-free libraries with an explicit commercial grant | Obey that library's own terms per item; re-check because licences change, and some items are third-party branded or editorial-only |
| Owned commercial licences (Adobe, Resolve Studio, FL Studio, Ableton, TouchDesigner) | Fine for monetised output; they do not grant redistribution of the software, its presets or its bundled assets |

**Separation rule, enforced in the matrix.** Code licence, weights licence, asset licence and plugin licence are four different verdicts and must be recorded in four fields. A tool passes only if the field that actually governs your use passes. `GPL-3.0` code with permissive weights is a pass; MIT code with research-only weights is a fail. Say which one decided it.

This section is a working test for engineers, not legal advice. Where the answer is genuinely unclear, write `unclear`, name the exact clause you read, and name what a lawyer would have to decide.

---

## 8. End-to-end stage list

Eleven stages, in this order, with the artefact each hands on. These names are the ones the orchestrator, the skill manifest and the architecture will use; do not rename them in your file.

| # | Stage | Consumes | Produces | Format |
|---|---|---|---|---|
| 1 | **script** | topic brief, audience level, style guide | `script.json` (+ `script.md` for the human) | UTF-8 JSON, `schema_version`, segments with `id`, `narration`, `onscreen`, `broll`, `est_seconds` |
| 2 | **voice** | `script.json` | `voice/manifest.json` + one file per segment | JSON manifest; WAV 48 kHz/24-bit; word-level timings in the manifest |
| 3 | **music** | brief, key/tempo, duration target | `music/bed.wav`, optional `music/stems/*.wav` | WAV 48 kHz/24-bit; loop points and section map in `music/manifest.json` |
| 4 | **analysis** | mixed bed and/or voice | `analysis/features.json` | JSON: `tempo`, `beat_grid` + per-beat `confidence`, `onsets`, `rms`/`peak` envelopes, `bands`, `sections`, `key`, `offset_ms`; monotonic timestamps in seconds |
| 5 | **visuals** | `script.json`, `features.json`, brand kit | `visuals/*.mov`, `*.png`, `*.webm` + `visuals/manifest.json` | ProRes 4444 (alpha), PNG sequence, or VP9 WebM with alpha; manifest names the engine, version and seed |
| 6 | **capture** | step list, controller map | screen recordings, audio, `markers.json` | MKV (FFV1 or ProRes) for capture safety; 48 kHz audio; markers with `step_id`, `t_in`, `t_out`, `title` |
| 7 | **edit** | visuals, capture, voice, music, markers | `edit/timeline.otio` + rough render | OpenTimelineIO (`.otio`), plus `rough.mp4` for review |
| 8 | **captions** | `script.json`, voice manifest, master audio | `captions/*.srt`, `*.vtt`, `*.ass` | SRT/VTT for platforms, ASS for styled burn-in; one cue per ≤ 2 lines, ≤ 42 characters per line |
| 9 | **mix/master** | voice, music, SFX, stems | `mix/master.wav` + `mix/loudness.json` | WAV 48 kHz/24-bit; loudness report with integrated LUFS, true peak, LRA per platform target |
| 10 | **deliver** | master, captions, thumbnail, metadata | per-platform `*.mp4` + sidecars | MP4 H.264 (Shorts/Reels/TikTok), H.264 or H.265/AV1 for YouTube long form; sidecar SRT; PNG thumbnail; JSON upload manifest |
| 11 | **archive** | every artefact above | `archive/manifest.json` + checksums | JSON with content hashes, tool versions, licence verdict per asset, and the run manifest |

**Interface rules**

1. Every JSON artefact carries `schema_version` and `generated_by` (tool + version). A stage that cannot state its version cannot be cached.
2. All paths in manifests are project-relative with forward slashes, so a Windows project moves to Linux unchanged.
3. Timestamps are seconds as floats, not timecode strings, except inside OTIO and SRT where the format demands timecode.
4. A stage may fail loudly or skip explicitly; it may not emit a half-artefact. The skip is a structured record, not an empty file.
5. Formats above are the contract. If your research says a different format is better, propose it in your verdict paragraph — do not silently substitute it.

---

## 9. Writing rules

1. **Headed sections, in the order this brief gives.** A reader must be able to diff two topic files section by section.
2. **Comparison tables over prose.** One row per tool or per variant. If a table needs more than eight columns, split it rather than shrinking the text.
3. **No filler.** No "in today's fast-moving landscape", no "revolutionary", no restating the question. Every sentence either states a fact with a source, a decision, or a constraint.
4. **Verdict paragraph at the end of every topic file.** It names the primary choice per slot it owns, the one thing it would drop, the biggest risk, and it states the unverified count. It is a decision, not a summary.
5. **Under 900 lines per file.** Over that, move detail into tables or cut it. The architect reads all nine files; length is a cost.
6. **Windows-first.** Mention macOS or Linux only when the recommendation changes (a missing CUDA path, a different capture API, a packaging difference).
7. **Quote, don't paraphrase, on licence terms.** If the clause matters, put the clause in quotation marks and link the page.
8. **Name the boundary of automation.** For every tool you say can be driven, state the entry point (CLI, Python module, HTTP API, websocket, keystroke) and the thing that still needs a human.
9. **Never invent a version, a price or a licence.** If you could not confirm it, write UNVERIFIED, put the marker in `watchout`, and count it.
10. **Stay in your slots.** Cross-reference the owning file by path instead of surveying its tools.

---

## Appendix — provenance of the two example records

Read during this run on 2026-12-05, to keep the sample rows honest:

| Claim | Source |
|---|---|
| After Effects 26.3, June 2026; 26.2.1 and 26.2 April 2026; 26.0 January 2026 | https://helpx.adobe.com/after-effects/system-requirements.html |
| After Effects single-app US$22.99/mo, annual plan billed monthly | https://www.adobe.com/products/aftereffects/plans.html — price table is client-rendered; the figure is from that page's own summary text as returned this run |
| piper-tts 1.8.0 released 2026-09-05, `GPL-3.0-or-later`, Windows wheel present | https://pypi.org/project/piper-tts/ |
| Piper repository licence GPL-3.0; licence changed to GPLv3 at v1.3.0; Open Home Foundation seeking maintainers | https://github.com/OHF-Voice/piper1-gpl and /releases |
| `en_US-lessac-medium` model card points to the Blizzard 2013 Lessac dataset licence | https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/lessac/medium/MODEL_CARD |
| That licence grants "Research Purposes" only and excludes "any commercial purpose" | https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html |
| Adobe's VRAM floor and exact Windows/macOS version floor for After Effects | not captured — the requirements table is client-rendered and returned empty; marked UNVERIFIED above |

**Unverified in this brief: 1 claim group** — After Effects' hardware floors (VRAM and OS versions), because Adobe's requirements table is client-rendered and returned empty. The speed claim for Piper was narrowed to "needs no GPU" rather than any realtime figure, and no timing was measured here. Everything else in this file was read on the pages listed above.
