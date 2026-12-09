# The stack — local-first educational video on an RTX 3070

**Built 2026-12-05 · reference machine measured: RTX 3070, 8192 MB VRAM, 6720 MB free, FFmpeg present, OBS present, no Ollama / Blender / Resolve / PyTorch installed.**

This report is the reading layer over nine surveys (`research/`), one architecture (`plan/architecture.md`), one installable skill (`skill/video-creator/`) and one runnable harness (`pipeline/`). Every tool named here appears in a survey; every licence verdict appears in `skill/video-creator/references/models-and-licences.md`.

---

## 1. Executive summary

1. **The expensive part is not the GPU, it is the licence audit.** Five of the most-recommended local models in this space — XTTS-v2, F5-TTS, Fish/OpenAudio, MusicGen, FLUX.1-dev — cannot legally ship in a monetised video. Wav2Lip says so in its own README.
2. **8 GB is not 8 GB.** This machine reports 6,720 MB free before anything is loaded. Every model choice in the T0 column is made against 6.7 GB, which is why half the rows say "tile" or "offload" rather than "fits".
3. **Buy two licences early: Resolve Studio (US$295) and Reaper (US$60).** Studio removes the free build's scripting unknown — the single most load-bearing unverified claim in the whole survey. Reaper is the only DAW here that renders unattended.
4. **Blender and Manim are the visual backbone, not After Effects.** AE stays as the `aerender` template-compatibility layer; anything repeated or data-driven belongs in Blender (procedural) or Manim (diagrams).
5. **The beat grid is a calibration problem, not a library problem.** librosa + Beat This! give you the grid; `offset_ms` plus a click-and-flash check is what makes graphics land on the beat.
6. **FFmpeg is the deterministic spine and the measured winner.** `h264_nvenc` encodes 4K at 5.3× realtime versus `x264` at 0.5×; `lut3d` is eleven times the cost of `curves` for the same look and should never appear in the assembly pass.
7. **One controller buys most of the tutorial quality: a Stream Deck MK.2 at US$119.99** with Companion and AutoHotkey. The key that matters is the step-marker hotkey, because markers become chapters become the edit.
8. **The capture stack's risk is version drift, not performance.** OBS 33 plus five third-party plugins built against particular majors; a plugin that fails to load is discovered on recording day.
9. **The free asset libraries are good; the "free" music services are traps.** Uppbeat, Jamendo's free API and the YouTube Audio Library are platform-scoped — a Reel cut from them is a claim waiting to happen.
10. **Everything here is drivable from a shell.** That is the actual deliverable: a stage graph with JSON contracts and exit codes, not a folder of presets.

---

## 2. What works on this machine today

Install order matters: each item unblocks the next stage of a 60-second test video.

| # | Install | Why now | Cost |
|---|---|---|---|
| 1 | **FFmpeg 8.1.1** (present) | Assembly, encode, loudness, captions burn-in | free |
| 2 | **Python 3.11 + `librosa`, `numpy`, `soundfile`** | `analysis` stage; `tools/features.py` needs only these | free |
| 3 | **Beat This! (`pip install beat-this`)** | The beat grid; falls back to librosa if absent, loudly | free |
| 4 | **Ollama + `qwen3:8b` (Q4_K_M)** | `script` stage, JSON-schema output plus one repair pass | free |
| 5 | **Piper + one voice `onnx`** | `voice` stage for drafts; seconds per segment on CPU | free |
| 6 | **OBS Studio 33 + obs-websocket 5 + Advanced Scene Switcher** | `capture`; already present, plugin chain is the risk | free |
| 7 | **Blender 5.2.3 LTS** | `visuals`: procedural plates, `blender -b -P` | free |
| 8 | **WhisperX or faster-whisper large-v3 `int8_float16`** | `captions`; also the timing source for karaoke | free |
| 9 | **Resolve Studio 21** | `edit` + grade + master; the scripting API you can rely on | US$295 |
| 10 | **Reaper 7.86** | The audio bus with `-renderproject`; the mix stage | US$60 |

**Skip and it breaks:** without FFmpeg nothing delivers; without librosa the analysis stage exits 5 and beat-synced graphics have no grid; without Studio the edit stage is a checkpoint forever.

---

## 3. Scale-up path

Change `pipeline/config/tiers.json` only. Same stages, same manifests, same file formats.

| | T0 (now) | T1 12–16 GB | T2 24 GB | T3 32 GB+ |
|---|---|---|---|---|
| LLM | Qwen3-8B Q4_K_M | Qwen3-14B Q4 | Qwen3-32B Q4 | Qwen3-32B Q5 |
| Voice | Kokoro draft → GPT-SoVITS final | + CosyVoice2 | + Chatterbox | batch all takes |
| Music | ACE-Step cues | ACE-Step full | + Stable Audio (terms-checked) | parallel generation |
| Stems | Demucs `--segment 8` | Demucs | RoFormer | RoFormer ensemble |
| Image | SDXL 1024 tiled | SDXL batch | FLUX.1-schnell Q8 | FLUX schnell BF16 |
| Video | Wan 2.1 1.3B 480p ≤4 s | Wan 720p | Wan 2.2 5B | Wan 2.2 14B |
| Upscale | Real-ESRGAN tiled | Real-ESRGAN x4 | SwinIR | SwinIR + RIFE |
| Edit | FFmpeg/OTIO | Resolve scripting | same | same |
| 5-min video (est., unmeasured) | 3–6 h | 1.5–3 h | 40–90 min | 20–45 min |

**The honest T0 limits:** no 1080p video generation, no realtime TouchDesigner capture during a Blender render, no FLUX.1-dev at any tier (licence, not memory), and no batching of voice takes without a queue.

---

## 4. Domain verdicts

### 4.1 Motion and procedural animation
**Wins:** Blender 5.2.3 LTS for anything procedural or 3D (renders are explicitly yours, GPL applies to the binary), Manim CE 0.22.1 for diagrams and EQ curves, Fusion macros for the recurring card system, FFmpeg for format and alpha normalisation, TouchDesigner for realtime.
**Loses:** After Effects as a general renderer (subscription seat plus `aerender`, worth it only for templates), Cavalry (no headless drive below an Enterprise call, 1080p cap on the free tier), Houdini Apprentice and Notch Indie (non-commercial by their own wording).
**Trap:** WebM/VP9 alpha is write-only in FFmpeg — it cannot read its own alpha back. Master in ProRes 4444.
**Install first:** Blender.

### 4.2 Audio analysis
**Wins:** librosa 0.11 for signal, Beat This! 1.1 for time, both MIT/ISC and CPU-capable; BeatNet 1.2 (CC BY 4.0) when a live segment needs a tracker; Sonic Visualiser as the debugger.
**Loses:** madmom — a 2017 Cython extension kept alive by a monkeypatch, dragging non-commercial model files behind it.
**Trap:** grid drift and output latency. A correct grid through an uncalibrated path is a video wrong by a number nobody wrote down.
**Install first:** librosa + Beat This!, then run `tools/features.py` once on a track you know.

### 4.3 DAW and music production
**Wins:** FL Studio and Ableton for production and for teaching, Reaper at US$60 as the only unattended render, Matchering / `pedalboard` / FFmpeg `loudnorm` as a three-tool mastering chain.
**Loses:** VCV Rack Free (Cardinal does the same teaching job inside the DAW, one audio engine, no module-licence lottery).
**Trap:** mistaking a saved GUI state for automation. FL's Patcher and Ableton's Max devices are demo-friendly and not addressable offline; a music stage that needs someone to click Export is a human in the loop with extra steps.
**Install first:** nothing new — wire Reaper as the bus when you need unattended renders.

### 4.4 Local models
**Wins at T0:** Kokoro-82M (draft voice), GPT-SoVITS (final), CosyVoice2 (licence-safe multilingual), ACE-Step v1 (cues), Demucs v4, faster-whisper large-v3, Qwen3-8B, SDXL, FLUX.1-**schnell**, Wan 2.1 1.3B, Real-ESRGAN.
**Loses:** the entire non-commercial TTS and video tier as production tools. Keep them for comparison demos in a directory the render config cannot reach.
**Trap:** transitive model files. allin1 and BeatNet have shipped CC BY-NC model files as dependencies; a LoRA silently inherits its base model's licence.
**Install first:** Ollama with Qwen3-8B, then Kokoro. Both are small and unblock the script and voice stages.

### 4.5 Edit and delivery
**Wins:** Resolve Studio 21 as the edit seat, FFmpeg 9.1 as the delivery engine, OpenTimelineIO as the spine, auto-editor for the first-pass silence cut.
**Loses:** Premiere and Media Encoder from the automated path — the only two components whose failure mode is a dialog box.
**Trap:** the spine is stale. OTIO 0.18.1 is 13 months old, MoviePy 19, auto-editor 13. Vendor OTIO and keep a 40-line `timeline.json` fallback you own.
**Install first:** Studio, because the free build's `resolve` module is the one thing the survey could not confirm.

### 4.6 Free assets
**Wins:** Pexels + Pixabay as rails, Wikimedia Commons + Openverse as the labelled long tail, Smithsonian / Met / NASA / Internet Archive as the archive layer, Freesound (CC0 filtered), Poly Haven + ambientCG, Google Fonts OFL, Lucide/Tabler.
**Loses:** the Unsplash API (its hotlinking contract is for apps that display images, not pipelines that bin them).
**Trap:** licence drift plus platform lock. Videvo disappeared during this build; Uppbeat and Jamendo-free only cover the platforms they name.
**Install first:** nothing — wire the downloaders behind `provenance.json` and let the gate do the work.

### 4.7 FX and the channel's look
**Wins:** FFmpeg filter graphs (Bench Light, Bench Sound), CHOW Tape, Airwindows, `pedalboard`, ISF standard shaders.
**Loses:** `lut3d` in the assembly pass, and ShaderToy shaders (default licence is non-commercial family).
**Trap:** nine of the ten asset traps are *downloaded* assets, not tools. The two convolution IR libraries this survey wanted to recommend both fail to state a licence on the page that was read.
**Install first:** nothing. Bench Light and Bench Sound are two FFmpeg commands and they are the baseline everything else must beat.

### 4.8 Capture and control
**Wins:** OBS 33 + websocket 5 + Advanced Scene Switcher, VoiceMeeter Banana, Stream Deck MK.2 + Companion + AutoHotkey.
**Loses:** Downstream Keyer on the master — burned step chips survive into every vertical reframe as an unremovable layer.
**Trap:** the plugin-to-OBS version chain, discovered on recording day.
**Install first:** Stream Deck MK.2. It replaces the second person who would otherwise call scenes and punch markers while you talk.

### 4.9 Skill packaging
**Wins:** one skill with eleven stage manifests, a CLI as the public contract, `metadata.version` (the spec has no top-level `version`), generated pointer files for each host.
**Loses:** eleven per-stage skills competing for one trigger budget; a Python library API as the contract (it breaks the copyleft process boundary); MCP-first with no CLI.
**Trap:** eager files. `AGENTS.md` loads every turn and truncates silently at the host's ceiling if someone pastes references into it.
**Install first:** the package as shipped — `install.py --dry-run` then `--host all`.

---

## 5. Controllers — what actually pays for itself

| Rank | Device | Price | What it buys | Verdict |
|---|---|---|---|---|
| 1 | **Stream Deck MK.2** | US$119.99 | Scenes, record, **step marker**, retake mark, mute, punch-in | Buy first. One saved re-record pays for it |
| 2 | **Bitfocus Companion** | free | Resolve/AE/OBS actions without vendor plugins | Install with the deck |
| 3 | AutoHotkey v2 | free | The marker hotkey and every key not covered | Install with the deck |
| 4 | **Stream Deck XL** | US$199 | 32 keys, no profile switching mid-sentence | Only when 15 keys force switching |
| 5 | **Launch Control XL** | ~US$160 | Fader rides performed on camera, Ableton-first | Only if a fader must be *seen* |
| 6 | **Faderport / X-Touch** | US$200–500 | Mackie/HUI across FL and Resolve | Only for mixing episodes |
| — | Loupedeck, TourBox, Monogram, Stream Deck Studio, SpaceMouse | US$180–600 | Dials and footprint | No new binding path; skip |

**The binding that matters is not a fader.** It is key 6: it stamps `{t_s, kind:"step"}` into `markers.json`, and those stamps become the chapter list, the cut points and the Shorts candidates. Everything else is convenience.

---

## 6. Free assets and FX — where the good material is

| Need | Use | Never use for monetised work |
|---|---|---|
| Stills / b-roll | Pexels, Pixabay, Openverse, Wikimedia | Sketchfab editorial |
| Archive footage | Internet Archive, Prelinger, NASA, ESA | — |
| SFX | Freesound filtered to CC0 | BBC Sound Effects (RemArc is non-commercial) |
| Music | Incompetech (CC-BY, credit), your own FL sessions, ACE-Step | Uppbeat free, Jamendo free API, YouTube Audio Library off-platform |
| Textures / HDRIs | Poly Haven, ambientCG (CC0) | — |
| Type / icons | Google Fonts (OFL), Lucide (ISC), Tabler (MIT) | "Free" fonts with no licence file |
| Grade | `curves` + `eq`, baked | LUTs of unknown provenance |
| Grain / halation / CA | FFmpeg `noise`, `gblur` screen-blend, `rgbashift` | Downloaded overlay packs with no terms |

**Avoiding the default-AI look** is a production decision, not a model choice: real software capture over generated b-roll, one channel LoRA for stills, grain and a real grade, and a palette that is not the default SDXL look.

---

## 7. Licence red flags in this specific stack

| # | Item | Problem | Substitute |
|---|---|---|---|
| 1 | **XTTS-v2** | CPML — non-commercial | GPT-SoVITS, CosyVoice2, Kokoro |
| 2 | **F5-TTS / Fish / OpenAudio** | NC or custom terms | same |
| 3 | **MusicGen** | weights CC-BY-NC even though code is MIT | ACE-Step, or produce in FL |
| 4 | **FLUX.1-dev** | non-commercial licence file | FLUX.1-**schnell** (Apache-2.0), SDXL |
| 5 | **Wav2Lip** | README: commercial use strictly prohibited | LatentSync, SadTalker |
| 6 | **Cavalry Starter / Houdini Apprentice / Notch Indie** | non-commercial, resolution-capped or watermarked | Blender, Fusion, Manim |
| 7 | **TouchDesigner key** | Non-Commercial caps output at 1280×1280 and forbids paid work | confirm the key type before the first TD episode |
| 8 | **Free plugins** | verified 2026-12-06: Vital, Valhalla OK; Kilohearts depends on account licence type; TDR Nova has no EULA online | ReaXcomp/ReaEQ for TDR Nova until verified |
| 9 | **EchoThief IRs** (denied) / **OpenAIR** (per-IR CC) | EchoThief grants no commercial use; OpenAIR licence varies per IR | OpenAIR CC-BY items with credit line, or generate IRs |
| 10 | **Uppbeat / Jamendo free / YouTube Audio Library** | platform-scoped | Incompetech CC-BY, own sessions |

**Rule that prevents all ten:** every model directory carries a `licence.json`; every asset carries a `provenance.json`; the gate exits 3 and names the file. `commercial_ok: null` is a denial, not a question.

---

## 8. Effort and cost

| Item | Hour / cash | Note |
|---|---|---|
| Research and architecture (this build) | done | 9 surveys, 2,650 lines, ~120 claims explicitly unverified |
| Skill + pipeline wiring | 6–10 h | Install, tiers, first dry run |
| First 60-second video | 4–8 h | Script → voice → one plate → mix → captions |
| Tutorial capture rig | 4–6 h | OBS scenes, VoiceMeeter, controller, marker hotkey |
| Look and sound kit | 3–5 h | Bench Light/Sound, channel grade, mastering chain |
| Resolve Studio 21 | US$295 once | Removes the scripting unknown |
| Reaper 7.86 | US$60 once | Unattended audio render |
| Stream Deck MK.2 | US$119.99 | The one controller that pays back |
| Running cost | ~US$0/mo | Electricity; no subscriptions on the core path |

---

## 9. Build order

**Week 1 — a 60-second video, end to end.** FFmpeg + librosa + Beat This! + WhisperX + Ollama/Qwen3-8B + Kokoro. Script → voice → `features.json` → one Blender title card → FFmpeg assembly → captions → `loudnorm` → mp4. No Resolve, no OBS. This proves the contracts.

**Week 2 — the recording.** OBS 33 + websocket + Advanced Scene Switcher + VoiceMeeter + Stream Deck MK.2. Record a 5-minute DAW demo, markers to chapters, cut in Resolve, deliver 16:9 plus one vertical.

**Week 3–4 — the look and the voice.** Bench Light/Sound baked into the pipeline; GPT-SoVITS voice; ACE-Step beds; SDXL stills with a channel LoRA; the licence gate wired into `deliver` and `archive`.

**Day 60.** Resolve scripting replaces manual assembly; OTIO spine plus the `timeline.json` fallback; auto-editor first pass; three-platform delivery from one master.

**Day 90.** T1/T2 proven on borrowed hardware; one Wan 2.2 shot per episode; archive index with a licence re-check.

---

## 10. Open questions

| Question | Recommendation | Cost of guessing wrong |
|---|---|---|
| Buy Resolve Studio now or test the free build first? | Buy it. The free build's `resolve` module is unconfirmed | A week lost to a scripting wall |
| Is the installed TouchDesigner key Commercial? | Check before the first TD episode | A paid video capped at 1280×1280 |
| Voice: cloned or your own mic? | Own mic for trust; clone for volume | A teaching channel that sounds synthetic |
| Music: generate or produce? | Produce the theme in FL; generate only transitions | Generic beds indistinguishable from everyone else's |
| Reaper alongside FL and Ableton? | Yes, as the audio bus only | Every mix stays manual |

---

## 11. Appendix

### 11.1 What was produced

| Path | What it is |
|---|---|
| `research/00-brief.md` | The shared contract: slots, tiers, entry shape, licence test |
| `research/01`–`09` | Nine domain surveys, 2,650 lines, each ending in a verdict |
| `plan/architecture.md` | Stage graph, data contracts, tier matrix, capture design, risks, build order |
| `skill/video-creator/` | `SKILL.md`, `manifest.json`, five references, `install.py`, `README.md` |
| `pipeline/` | `orchestrate.py` (vp), stages, adapters, licence gate, schemas, tier config, demo project |
| `flows/video-creator-build.ts`, `flows/video-creator-lean.ts` | The two workflow scripts that produced the research |

### 11.2 What was actually tested

| Check | Result |
|---|---|
| `python -m compileall -q pipeline` | exit 0 |
| `vp --dry-run --project pipeline/examples/demo` | 11 stages resolved, exit 0, correct `MISSING` flags |
| `vp capabilities` | RTX 3070, 8192 MB total, 6720 MB free, FFmpeg and OBS present |
| `vp licence check` on a clean project | 2 records, 0 fail, exit 0 |
| `vp licence check` on a CC-BY-NC record | denied with the path, exit 3 |
| `vp validate` on the demo script | valid, exit 0 |
| `vp run --from analysis` with librosa absent | exit 5, not cached, not reported as success |
| `vp run --from mix` on synthesised audio | **−14.0 LUFS, peak −9.0 dBFS, 48 kHz pcm_s24le** |

### 11.3 Provenance, and what is not certain

Verified live during this build: Hugging Face model metadata for 30+ checkpoints, repository LICENCE files, Blackmagic's Studio delta and price, FFmpeg filter behaviour measured on this machine, `nvidia-smi` output, OBS and FFmpeg presence.

**Not** verified, and stated as such in the surveys: **~120 claims**, concentrated in
- free plugin EULAs (Vital, Valhalla Supermassive, TDR Nova, Kilohearts Essentials) — commercial-output clauses unread;
- per-IR licences at OpenAIR and EchoThief — the most dangerous gap in the FX survey;
- stock-library sub-licences (Mixkit, Fontshare, Quazzers/Mazwai, Uppbeat limits, BBC pricing);
- the Resolve free build's scripting surface;
- non-YouTube platform specs (duration caps, bitrates, safe areas);
- SD 3.5, LTX-Video and the community image checkpoints' full licence texts.

**Update 2026-12-06:** the licence items above (except Resolve's scripting surface and platform specs) were verified on primary sources — see `references/models-and-licences.md` and HANDOFF P1.

**No independent adversarial verification pass ran.** The plan called for one; both workflow runs hit their token ceiling first (5.5M and 2.0M). The surveys verified themselves against primary sources far more thoroughly than usual — which is why the counts above are explicit rather than hidden — but a second pair of eyes on the licence matrix is the highest-value hour you can spend before publishing.

Re-read every licence page before purchase, and again at the start of each quarter. A licence that changed after publication is the one failure you cannot fix by re-uploading.
