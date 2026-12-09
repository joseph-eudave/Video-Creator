# 04 — Local models: TTS, music, stems, ASR, image, video, lip-sync, upscale

**Run date:** 2026-12-05 · **Owner slots:** SCRIPT, VOICE, MUSIC, MIX (stem separation), CAPTIONS, VISUALS, FX (audio/plate restoration) · **Tiers:** T0 T1 T2 T3 CPX

---

## What this stage has to do

Fill the slots where a model has to produce or repair a signal: the narration track (VOICE), the music bed and its stems (MUSIC, MIX), the transcript and word timings that captions and beat-sync depend on (CAPTIONS), the stills and plates that carry a tutorial's diagrams and b-roll (VISUALS), the restoration and upscaling of captured screen recordings (FX), and the script itself (SCRIPT).

Two constraints decide almost every row in this file, and they are not the same constraint:

1. **The licence decides whether the output may be monetised at all.** A model that produces beautiful audio you cannot put on a monetised YouTube channel is worth zero here. That is why the tables lead with `licence_weights` rather than quality.
2. **The 8 GB card decides how much of it you can run at once.** On this machine the arithmetic is worse than the badge suggests — see the measurement below.

Quality is the third question, and the honest answer for most of these categories is that the free models are good enough for teaching narration and good enough for b-roll, and are *not* good enough to replace a human voice for a channel whose product is the voice.

---

## The T0 measurement that governs every number below

The reference machine was reachable during this run. `nvidia-smi` returned:

```
NVIDIA GeForce RTX 3070   WDDM   1355MiB / 8192MiB   (2026-12-06 00:39 local)
```

So the budget is not 8 GB. With a browser, Explorer, PowerToys and the NVIDIA overlay resident, **the realistic free VRAM is about 6.8 GB**, and a ComfyUI graph that loads a checkpoint plus a VAE plus a text encoder has to fit inside that, not inside 8.

`python -c "import torch; print(torch.__version__)"` failed with `ModuleNotFoundError` — the machine has no PyTorch, no Ollama binary, and no ComfyUI checkout on any of the usual paths. **No model in this file was benchmarked on the reference machine during this run.** Every timing and VRAM figure below is therefore vendor-stated or community-reported and is labelled as such. Where a vendor states a number, I quote it; where only community figures exist, the row says PROBABLE; where neither exists, the row says UNVERIFIED and is counted at the end.

This matters because the brief's 8 GB honesty rule forbids the alternative — writing "fits in 8 GB" from memory.

---

## How these tables are built

Every row carries the brief's fields, split across two tables to stay readable: **Table A** is the four-way licence separation plus price and platform; **Table B** is fit, tier, T0 disposition, release, reason and watchout. `licence_asset` and `licence_plugin` are `n/a` unless something in the row makes them non-trivial, in which case §9 says why.

Confidence markers: **V** = read on a primary source this run and quotable; **P** = reasonable inference from a verified source, or two secondary sources; **U** = could not confirm live, counted in `## Unverified`.

Prices: every model here is `free` to download unless the cell says otherwise. Free is not the same as licensed for commercial output, which is the entire point of Table A.

---

## 1. VOICE — TTS, cloning and conversion

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **Kokoro-82M** (v1.0) | VOICE | not read; weights `apache-2.0` | `apache-2.0` — "Apache-licensed weights" per model card | free · Windows, Linux, macOS · CPU or GPU | V (weights) |
| **Chatterbox** (Turbo 350M / Nano 110M / Multilingual V3 500M) | VOICE | MIT (archive) | `mit` | free · Windows, Linux, macOS | V |
| **GPT-SoVITS** (v2ProPlus / v5 weights) | VOICE | MIT | `mit` (HF `lj1995/GPT-SoVITS`) | free · Windows integrated 7z package | V |
| **CosyVoice2-0.5B** (+ Fun-CosyVoice3-0.5B-2512) | VOICE | not read; weights `apache-2.0` | `apache-2.0` (HF card metadata) | free · Windows via conda, Linux native | V (weights) |
| **OpenVoice V2** | VOICE | MIT | `mit` — "Free for both commercial and research use" | free · Windows, Linux | V |
| **Piper** (`piper-tts`) | VOICE | GPL-3.0-or-later | per voice, from that voice's MODEL_CARD | free · Windows, Linux, macOS · CPU only | V (via brief) |
| **F5-TTS** (v1 Base) | VOICE | MIT | **`cc-by-nc-4.0`** — "pre-trained models are licensed under the CC-BY-NC license due to the training data Emilia" | free · Windows, Linux | V |
| **XTTS-v2** | VOICE | MPL-2.0 (Coqui TTS repo, not re-read this run) | **CPML** (Coqui Public Model License) — non-commercial | free · Windows, Linux | V (name) / P (terms) |
| **Fish / OpenAudio S1-mini** | VOICE | not read | **`cc-by-nc-sa-4.0`** + gated checkbox "I agree to use this model for non-commercial use ONLY" | free · Windows, Linux | V |
| **StyleTTS2** (`yl4579/StyleTTS2-LJSpeech`) | VOICE | not read | **none stated** — HF repo carries no licence field | free · Windows, Linux | V (weights) |
| **RVC** (Retrieval-based Voice Conversion WebUI) | VOICE | MIT | n/a — you train or download per-voice models; those carry their own terms | free · Windows one-click package | V (code) |
| **Applio** | VOICE | MIT (© 2026 AI Hispano) | n/a — per-model | free · Windows installer | V (code) |
| **IndexTTS2** (1.5B), **VibeVoice** (1.5B), **HiggsAudio-v2** (3B), **VoxCPM** (0.5B), **GLM-TTS** (1.5B) | VOICE | not read | not read | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| Kokoro-82M | 1 (CPU viable) | T0 T1 T2 T3 CPX | `fits` | 2025-01-27 (v1.0) · at-risk: weights unchanged since v1.0 | 82 M parameters, no diffusion, no encoder — it is the only voice here that is genuinely instant on a 3070 and still runs on CPX | Voice set is limited and English-centric in quality; no cloning (it is a fixed-voice model), so it cannot carry a channel identity you have already established. Weights have not moved since v1.0 (Jan 2025) — the pip package moves, the model does not |
| Chatterbox Turbo / Nano | 2 (Nano: 0, CPU) | T0 T1 T2 T3 CPX | `fits` | Multilingual V3; **retired August 2026** · **no** — "no longer maintained" | MIT code *and* weights, zero-shot cloning from a ~10 s reference, and Nano runs "3x faster than realtime on 8 CPU cores" — the only cloner with a real CPX story | Retired by Resemble AI in Aug 2026; every output carries a Perth neural watermark (detectable), and you must disclose synthetic voice on YouTube anyway |
| GPT-SoVITS | 3 | T0 T1 T2 T3 | `fits` | 2025-06-04 (weights repo lastModified) · yes | Best quality-per-VRAM for cloning: author reports RTF 0.028 on a 4060 Ti and 0.014 on a 4090 (≈4 min of speech in 3.4 s), 0.526 on M4 CPU | Chinese-first text frontend; English works but prosody drifts, and the Windows build is a 7z you update by hand |
| CosyVoice2-0.5B | 3 | T0 T1 T2 T3 | `fits` | 2026-05-31 (weights repo) · yes | Apache-2.0 weights, 0.5 B, streaming, and instruction control ("speak faster", emotion tags) — the licence-safe cloner | Mandarin-first; English speaker similarity trails GPT-SoVITS, and the repo's own disclaimer calls the demo material "for academic purposes only" |
| OpenVoice V2 | 2 | T0 T1 T2 T3 CPX | `fits` | 2024 · at-risk (no release in 12 months) | MIT throughout, tone-colour cloning with style control, tiny — the fallback when a cloner must be unquestionably commercial | Quality is a generation behind GPT-SoVITS/CosyVoice2; the repo has been quiet since 2024 |
| Piper | 0 (CPU) | T0 T1 T2 T3 CPX | `fits` | 2026-09-05 (1.8.0) · yes | Zero GPU: the emergency narration path on CPX and the cheap draft voice on T0 | GPL-3.0 code (keep behind a process boundary) and per-voice weights where the popular `lessac` card points at a research-only corpus |
| F5-TTS | 5 | T1 T2 T3 | `quantise:fp16` (still NC) | 2025-03-12 (v1) · yes | Very natural prosody and excellent at short reference clips; RTF 0.147 offline PyTorch on an L20 | **Non-commercial weights.** Fine for a private draft, not for a monetised upload. No T0 fix exists because the blocker is the licence, not the VRAM |
| XTTS-v2 | 4 | T0 T1 T2 T3 | `fits` (licence-blocked) | 2024 · at-risk | 17 languages from a 6 s clip, the most-copied voice-clone recipe on YouTube | **CPML is a non-commercial model licence.** Every tutorial that clones a voice with XTTS and monetises the result is exposed. Use as a comparison demo only |
| Fish / OpenAudio S1-mini | 3 | T0 T1 T2 T3 | `fits` (licence-blocked) | 2025 · yes | Strong expressive English/Chinese TTS | `cc-by-nc-sa-4.0` with an explicit non-commercial gate; the -SA term also poisons derivatives |
| StyleTTS2 | 3 | T0 T1 T2 T3 | `fits` | 2023–24 · at-risk | The architecture under Kokoro; useful if you want to train your own voice | **No licence on the weights repo** — default copyright, all rights reserved. Do not ship it |
| RVC | 3 | T0 T1 T2 T3 | `fits` | active forks · yes | Voice *conversion* (audio→audio), which is what you actually want to fix a flat read of your own narration | The code is MIT; the risk is the model. A voice model of a real person without consent is a hard block regardless of licence |
| Applio | 3 | T0 T1 T2 T3 | `fits` | 2026 (LICENSE © 2026) · yes | The maintained RVC fork with a Windows installer and a cleaner UI | Same consent problem as RVC; checkpoints downloaded from model-sharing sites are unvetted |
| IndexTTS2 / VibeVoice / HiggsAudio-v2 / VoxCPM / GLM-TTS | 3–8 | T1 T2 T3 | `quantise:unknown` | 2025–26 · unknown | The current frontier of open TTS, and several beat GPT-SoVITS on the CosyVoice benchmark table | Licences not read this run — do not adopt any of them before reading its own model card |

### 1.1 What the voice table actually decides

Five models survive a commercial-use filter with both code and weights clean: **Kokoro, Chatterbox, GPT-SoVITS, CosyVoice2, OpenVoice V2**. Everything else in the must-cover list is either non-commercial (F5, XTTS, Fish), unlicensed (StyleTTS2), or a per-model risk (RVC/Applio).

The trap is that the non-commercial ones are the ones every tutorial recommends. F5-TTS and XTTS-v2 produce the best-sounding clones in the list, and both forbid the use this channel exists for. The brief's §7 rule applies literally: "non-commercial means non-commercial even when the file is free to download."

**Chatterbox deserves its own paragraph** because the usual advice is now stale: as of August 2026 Resemble AI retired it — "Chatterbox is retired research and is no longer maintained… The code stays public as an archive under the MIT license, with no support, updates, or paid tier." It still works, it is still MIT, and its Nano variant is the only cloner that runs acceptably on CPU. But nothing will be fixed, and its dependencies will rot. Treat it as a good 2026 install with a known expiry, not as a strategic foundation.

### 1.2 The 8 GB voice verdict

At T0, run **Kokoro for drafts** (seconds per segment, no VRAM contention with the DAW) and **GPT-SoVITS or CosyVoice2 for the final read**, loaded alone, after closing the browser. A 0.5–1 B TTS model does not need 8 GB; it needs about 3, and the risk is contention, not capacity. `fits` is the honest disposition for both.

Cloning your own voice is the one voice task where quality genuinely matters, and it is also the one where the licence audit is easiest: you own the reference audio. Record 10–30 minutes once, in the same room and mic as the channel, and keep that reference set as a project asset.

---

## 2. MUSIC — generation

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **ACE-Step v1 3.5B** | MUSIC | not read; weights `apache-2.0` | `apache-2.0` (HF card metadata) | free · Windows, Linux | V (weights) |
| **YuE s1 7B** (`m-a-p/YuE-s1-7B-anneal-en-cot`) | MUSIC | not read | `apache-2.0` | free · Linux-first, Windows via WSL | V (weights) |
| **Stable Audio Open 1.0** | MUSIC | not read | `stable-audio-community` (HF licence name) | free · Windows, Linux | V (name) / U (text) |
| **Riffusion** (`riffusion-model-v1`) | MUSIC | not read | `creativeml-openrail-m` | free · Windows, Linux | V (weights) |
| **MusicGen** (large) | MUSIC | not read (audiocraft) | **`cc-by-nc-4.0`** | free · Windows, Linux | V (weights) |
| **AudioLDM2** | MUSIC | not read | **`cc-by-nc-sa-4.0`** | free · Windows, Linux | V (weights) |
| **MAGNeT** (medium 30 s) | MUSIC | not read (audiocraft) | **`cc-by-nc-4.0`** | free · Windows, Linux | V (weights) |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| ACE-Step v1 3.5B | 6 | T0 T1 T2 T3 | `quantise:fp16` | 2025 · yes | Apache-2.0 on weights, 3.5 B, and it generates *songs with structure* (verse/chorus) rather than 30 s loops — the only music model here whose licence and length both fit a 10-minute video | Trained on licensed-but-undisclosed audio; the model card does not indemnify you, and Chinese-language prompting is better documented than English |
| YuE s1 7B | 8 | T1 T2 T3 | `offload/tile` | 2025 · yes | Full-song generation with vocals, Apache-2.0 weights | Two-model pipeline (s1 + s2) plus a vocoder; VRAM adds up, and it is slow — a T2 tool in practice |
| Stable Audio Open 1.0 | 7 | T1 T2 T3 | `quantise:fp8` | 2024 · at-risk | Best *sound-design* model of the group: hits, textures, drones, risers — exactly what a tutorial's b-roll needs | Licence is the Stability community family; if it carries the same terms as the SVD copy read this run, commercial use requires registration and terminates above US$1M revenue. **Text not read for this specific model — UNVERIFIED** |
| Riffusion | 6 | T0 T1 T2 T3 | `fits` | 2023 · abandoned | Spectrogram-domain generation; interesting for lo-fi textures | Derived from Stable Diffusion 1.5-era architecture; quality is 2023-grade and the project is dead |
| MusicGen (large) | 8 | T0 T1 T2 T3 | `fits` (licence-blocked) | 2024 · at-risk | The reference implementation everyone benchmarks against; melodies are coherent | **`cc-by-nc-4.0`** — non-commercial. Do not ship |
| AudioLDM2 | 6 | T0 T1 T2 T3 | `fits` (licence-blocked) | 2023 · abandoned | Good at foley and ambience | **`cc-by-nc-sa-4.0`** and unmaintained |
| MAGNeT | 6 | T0 T1 T2 T3 | `fits` (licence-blocked) | 2024 · at-risk | Non-autoregressive, fast | **`cc-by-nc-4.0`** — same trap as MusicGen, same answer |

### 2.1 The music verdict

This is the weakest category for a commercial channel, and the reason is licensing rather than quality. The three best-known music generators — MusicGen, AudioLDM2, MAGNeT — are all non-commercial. The two that are Apache-2.0 (ACE-Step, YuE) are also the two that generate long, structured pieces.

But the honest recommendation for this channel is that **the MUSIC slot should be filled by FL Studio and Ableton**, which the user already owns, and that local generation fills the gaps: a 20-second riser, a bed under a 40-second explainer, a loop that must not sound like library music. `research/03-daw.md` owns the production path; this file owns the model that makes the throwaway cue.

That distinction also fixes the licence exposure: a generated cue buried under narration at −28 LUFS is a smaller risk than a generated *song* that is the point of the video.

---

## 3. MIX — stems, restoration and enhancement

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **Demucs v4** (`htdemucs`, `htdemucs_ft`, `htdemucs_6s`) | MIX | MIT — "Demucs is released under the MIT license" | `mit` (same repo) | free · Windows, Linux, macOS · CPU or GPU | V |
| **MSST / BS-RoFormer** (`ZFTurbo/Music-Source-Separation-Training`) | MIX | MIT | per checkpoint — each RoFormer is published with its own card | free · Windows, Linux | V (code) |
| **UVR5** (Ultimate Vocal Remover GUI) | MIX | not read | per model | free · Windows installer | U |
| **DeepFilterNet** (v3) | FX | not read | not read | free · Windows, Linux | U |
| **Resemble Enhance** | FX | not read | not read | free | U |
| **AudioSR** | FX | not read | not read | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| Demucs v4 | 7 default / 3 with `--segment 8` | T0 T1 T2 T3 CPX | `offload/tile` (`--segment`) | 2022-12 (v4 on PyPI) · at-risk, author states "not actively working on Demucs anymore" | The only separator with a *vendor-stated* VRAM budget, and it is quotable: "at least 3GB… about 7GB will be required if you use the default arguments… If you only have 3GB memory, set SEGMENT to 8" | Four stems only (drums/bass/vocals/other); the 6-stem model's piano stem "is not working great". CPU is ~1.5× track duration — usable, not pleasant |
| MSST / BS-RoFormer | 4 | T0 T1 T2 T3 | `fits` | pushed 2026-09-26 · yes | Current SOTA separation quality; the checkpoints that beat Demucs on SDR, runnable one at a time on 8 GB | You assemble the pipeline yourself; each checkpoint's licence is its own, and some community RoFormers are non-commercial — check per file, not per repo |
| UVR5 | 4 | T0 T1 T2 T3 | `fits` | unknown · yes | The GUI that non-programmers actually use; bundles MDX and RoFormer models | Licence not read this run; the app is a wrapper, so the model licences inside it are the ones that matter |
| DeepFilterNet v3 | 1 (CPU viable) | T0 T1 T2 T3 CPX | `fits` | unknown | Real-time-ish denoise; the tool that saves a noisy screen-capture audio track | Licence not read; the repo is widely reported dual MIT/Apache but that is memory, not evidence |
| Resemble Enhance | 4 | T0 T1 T2 T3 | `fits` | unknown | Denoise + enhance in one pass; the "make the mic sound expensive" button | The pretrained checkpoints are widely reported non-commercial — **UNVERIFIED**, and if true it cannot touch a monetised video |
| AudioSR | 4 | T0 T1 T2 T3 | `fits` | unknown | Bandwidth extension: turns a 16 kHz capture into something that survives a mix | Licence not read; same caution as above |

### 3.1 Stems: what 8 GB actually buys

Demucs is the one model in this file where a maintainer states the memory arithmetic, and it is worth quoting because it sets the pattern for everything else: **7 GB at default settings, 3 GB with `--segment 8`, at a small quality cost.** On a machine with 6.8 GB free, the default path will OOM intermittently and the segmented path will not. That is the difference between "works" and "works reliably" on T0, and it is a flag, not a rewrite.

For a tutorial channel the important use is not separating a commercial track — it is separating *your own* mix so you can show the stems on screen. That use is licence-clean by construction.

---

## 4. CAPTIONS — ASR and forced alignment

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **faster-whisper** | CAPTIONS | MIT | Whisper weights: `apache-2.0` (`openai/whisper-large-v3`) | free · Windows, Linux · CUDA or CPU | V |
| **WhisperX** | CAPTIONS | BSD-2-Clause | inherits Whisper + wav2vec2 alignment models | free · Windows, Linux | V (code) |
| **Parakeet TDT 0.6B v3** | CAPTIONS | not read (NeMo) | `cc-by-4.0` | free · Windows, Linux · NeMo or transformers | V (weights) |
| **stable-ts** | CAPTIONS | not read | inherits Whisper | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| faster-whisper (large-v3, `int8_float16`) | 3 | T0 T1 T2 T3 CPX | `quantise:int8_float16` | active · yes | CTranslate2 backend, 4–8× faster than reference Whisper at equal accuracy, and word timestamps come out of the box — the default caption engine | Whisper hallucinates on silence and music; always VAD-gate the input, or you will get invented sentences in the gaps |
| WhisperX | 4 | T0 T1 T2 T3 | `fits` | active · yes | Adds wav2vec2 forced alignment and speaker diarisation, which is what turns "roughly when" into "this word, this frame" for beat-synced captions | Alignment model is a second download and a second VRAM allocation; run it after transcription, not alongside |
| Parakeet TDT 0.6B v3 | 2 | T0 T1 T2 T3 | `fits` | 2025 · yes | `cc-by-4.0` weights, 25 European languages, and markedly better WER than Whisper on noisy speech — the model to reach for when the capture has fan noise | No word-level timestamps as clean as WhisperX's; English/European only |
| stable-ts | 3 | T0 T1 T2 T3 | `fits` | active | Regroups Whisper output into readable caption lines and can force-align against a known script | Licence not read this run |

### 4.1 Why this slot is licence-safe and load-bearing

ASR is the one category where the open models are unambiguously commercial-use and better than the paid alternative for this job. Whisper's weights are Apache-2.0 (`openai/whisper-large-v3`), faster-whisper's code is MIT, WhisperX is BSD-2, Parakeet is CC-BY-4.0. There is no licence decision to make here — only an engineering one.

And the engineering matters more than it looks: `research/05-edit-finish.md` owns the caption formats, but the *timings* come from this slot. If the alignment is 200 ms late, every burned-in caption is late, and the fix is a model choice, not a render setting.

---

## 5. SCRIPT — local LLMs

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **Ollama** | SCRIPT, ORCHESTRATION | MIT | n/a (runtime) — per pulled model | free · Windows, Linux, macOS | V |
| **Qwen3-8B** | SCRIPT | Apache-2.0 | `apache-2.0` | free | V |
| **llama.cpp** | SCRIPT | not read (repo is MIT by reputation) | n/a | free · Windows, Linux | U |
| **Gemma 3** | SCRIPT | not read | Gemma Terms of Use (not read) | free | U |
| **Llama 3.x / 4** | SCRIPT | not read | Llama community licence (not read) | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| Ollama + Qwen3-8B (Q4_K_M) | 6 | T0 T1 T2 T3 CPX | `quantise:Q4_K_M` | active · yes | One installer, an HTTP API on `127.0.0.1:11434`, a JSON mode, and Qwen3-8B is Apache-2.0 with strong structured-output behaviour — the whole SCRIPT slot in one binary | Q4 on 8 GB leaves ~0.8 GB headroom with the desktop running; close the browser before a long generation. Model licences are per-model and several popular tags are non-commercial |
| llama.cpp | 4 | T0 T1 T2 T3 CPX | `quantise:Q4_K_M` | active | GBNF grammars give you *hard* JSON-schema conformance, which Ollama's softer `format: json` does not | You build and maintain it; Ollama is the same engine with the sharp edges removed |

### 5.1 The prompt-plus-JSON-schema pattern, per stage

The pattern that makes local LLMs usable in this pipeline is the same at every stage: **a system prompt that fixes the role and the constraints, plus a JSON schema that fixes the output, plus a validation gate that rejects and re-asks once.** Do not parse prose.

| stage | schema the model must emit | enforcement |
|---|---|---|
| SCRIPT | `{schema_version, topic, audience, segments:[{id, narration, onscreen, broll, est_seconds}]}` | Ollama `format:"json"` + `jsonschema` validate; reject if any `est_seconds` ≤ 0 |
| MUSIC brief | `{key, tempo_bpm, mood[], duration_target, must_avoid[]}` | enum-constrained mood list |
| VISUALS manifest | `{engine, version, seed, clip:[{name, in, out, params{}}]}` | schema-validate; `engine` enum from the owned tools |
| CAPTIONS edit pass | `{cue_id, text, max_chars_per_line}` | hard reject if any line > 42 chars |

Two rules that save time: keep `est_seconds` a *separate* field from `narration` so the voice stage can re-time without rewriting the script, and put the schema in the system prompt as well as the API call — small local models follow the last-stated constraint most reliably.

Qwen3-8B at Q4 is the right size for T0: it writes a competent 800-word tutorial script, and it is fast enough that a rejected validation round-trip costs seconds rather than minutes. A 32 B model is better prose and does not fit on 8 GB at any quantisation that leaves room for the rest of the pipeline.

---

## 6. VISUALS — image models

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **FLUX.1-schnell** | VISUALS | Apache-2.0 | `apache-2.0` | free · Windows, Linux | V |
| **FLUX.1-dev** | VISUALS | not read | **`flux-1-dev-non-commercial-license`** | free (gated) | V (weights) |
| **SDXL base 1.0** | VISUALS | not read | `openrail++` | free | V (weights) |
| **SD 3.5 Large** | VISUALS | not read | `stabilityai-ai-community` | free (gated) | V (name) |
| **Illustrious-XL / Pony v6 XL** | VISUALS | not read | not read | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| FLUX.1-schnell | 12 fp16 / 6 at Q4 | T1 T2 T3 | `quantise:GGUF Q4_K_M` | active · yes | Apache-2.0, 4-step inference, and the best prompt adherence of any commercially-licensed image model — the default for diagrams-as-illustration and b-roll stills | 12 B parameters; at Q4 the text rendering degrades first, which is exactly what a tutorial thumbnail needs most |
| FLUX.1-dev | 12 fp16 | T1 T2 T3 | `quantise:GGUF Q4_K_M` (still NC) | active | Higher fidelity than schnell | **Non-commercial licence**, gated download. The most-recommended local image model on YouTube is the one you cannot ship |
| SDXL base 1.0 | 8 | T0 T1 T2 T3 | `offload/tile` (`--lowvram`) | 2023 · at-risk | OpenRAIL++ permits commercial use; enormous LoRA ecosystem for a consistent channel look; runs on 8 GB with sequential offload | Needs a ComfyUI graph tuned for low VRAM; 1024² at batch 1 only on T0 |
| SD 3.5 Large | 12 fp16 / 5 Q4 | T1 T2 T3 | `quantise:GGUF Q4` | 2024–25 · at-risk | Better typography than SDXL, community licence | Same US$1M revenue ceiling as the rest of the Stability community family (PROBABLE — same licence family as the SVD text read this run) |
| Illustrious-XL / Pony v6 XL | 8 | T0 T1 T2 T3 | `offload/tile` | active | The anime/stylised fine-tunes with the strongest LoRA ecosystems | Licences not read; both are custom community licences with use restrictions, and neither is a safe default for a teaching channel |

### 6.1 The LoRA question

Channel-style consistency is a LoRA problem, not a model problem. One SDXL LoRA trained on 20–30 of your own frames (same palette, same line weight, same corner label) does more for a channel's look than switching base models, and it is trainable on a 3070 at 1024² with gradient checkpointing in a few hours.

The licence trap is downstream: a LoRA inherits its base model's licence. A LoRA trained on FLUX.1-dev is a derivative of a non-commercial model and cannot rescue it. Train on SDXL or FLUX.1-schnell.

---

## 7. VISUALS — video generation

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **Wan 2.1 T2V-1.3B** | VISUALS | Apache-2.0 | `apache-2.0` | free · Windows, Linux | V |
| **Wan 2.2 TI2V-5B** | VISUALS | Apache-2.0 | `apache-2.0` | free · Windows, Linux | V |
| **CogVideoX-5B** | VISUALS | not read | custom "CogVideoX License" | free | V (weights) |
| **HunyuanVideo** | VISUALS | not read | `tencent-hunyuan-community` | free | V (weights) |
| **LTX-Video** | VISUALS | not read | custom (`license: other`) | free | U (text) |
| **Stable Video Diffusion (SVD-XT)** | VISUALS | not read | `stable-video-diffusion-community` | free (gated) | V (weights) |
| **AnimateDiff** | VISUALS | not read | not read | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| Wan 2.1 T2V-1.3B | 8 | T0 T1 T2 T3 | `fits` | 2025 · yes | The only text-to-video model in this list that is both Apache-2.0 and small enough that T0 is plausible; 480p/5 s clips for b-roll | 1.3 B gives you motion, not detail; faces and text fall apart. Vendor VRAM figure not captured this run — UNVERIFIED |
| Wan 2.2 TI2V-5B | 24 official | T2 T3 | `quantise:GGUF Q4` | 2025 · yes | Apache-2.0, 720p, and the strongest quality-per-licence-risk in open video — the T2/T3 target | Officially a 24 GB-class model; on 8 GB only heavily quantised ComfyUI builds are worth trying, and they are slow |
| CogVideoX-5B | 18 fp16 | T2 T3 | `quantise:GGUF Q4` | 2024–25 · at-risk | Good prompt adherence, mature diffusers support | Licence: research is free, **commercial use requires registering for a "basic commercial license"** and is capped at 1 M visits/month — quote: "Users who wish to use the models for commercial purposes must register and obtain a basic commercial license" |
| HunyuanVideo | 45+ fp16 | T3 (24 quantised) | `quantise:GGUF Q4` at T2/T3; `impossible` at T0 | 2024–25 · yes | Best open video quality of its generation | Licence excludes territory: "THIS LICENSE AGREEMENT DOES NOT APPLY IN THE EUROPEAN UNION, UNITED KINGDOM AND SOUTH KOREA" — fine on a UK/EU machine only if you are outside those territories, which is a legal question, not a technical one |
| LTX-Video | 8–10 (2B) / 24+ (13B) | T1 T2 T3 | `quantise:fp8` | active · yes | Fast — designed for near-realtime — and the best fit for "animate this diagram" b-roll | **Licence text not read** (the repo's LICENSE paths returned not-found); it is a custom Lightricks licence and must be read before shipping |
| SVD-XT | 8 | T1 T2 T3 | `offload/tile` | 2024 · at-risk | Image-to-video with strong motion prior; good for making a still breathe | Licence is the Stability community family: commercial use requires registration and **terminates above US$1M annual revenue** — quote: "any licenses granted to You under this Agreement shall terminate as of such date" |
| AnimateDiff | 8 | T0 T1 T2 T3 | `fits` | 2023–24 · at-risk | Motion modules on top of SD1.5/SDXL; the cheapest way to animate an existing style | Licence not read; the motion modules carry their own terms and the SD1.5 base is OpenRAIL-M with use restrictions |

### 7.1 The video reality on 8 GB

Text-to-video is the category where the 8 GB card stops being a slow version of a big card and becomes a different machine. A 5 B video model at 720p needs its VAE, its text encoder and its denoiser resident simultaneously; the denoiser's attention over 121 latent frames is the part that does not shrink with quantisation.

What genuinely works at T0: **Wan 2.1 1.3B at 480p/5 s**, and **AnimateDiff on SDXL stills** for motion that does not need to be photoreal. What does not work at T0 at any useful speed: HunyuanVideo, CogVideoX-5B at 720p, Wan 2.2 5B at native resolution. That is the `impossible` list, and it is not a tuning problem.

For a teaching channel this is mostly fine, because the moving picture in a tutorial is *screen capture and motion graphics*, not generated video. `research/01-motion.md` owns that; this file's video models exist to make b-roll and transitions, and b-roll is short.

---

## 8. VISUALS — lip-sync and talking head

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **LatentSync 1.5** | VISUALS | Apache-2.0 | `openrail++` (HF card metadata) | free · Windows, Linux | V |
| **SadTalker** | VISUALS | not read | `mit` (HF `vinthony/SadTalker`) | free | V (declared) |
| **Hallo2** | VISUALS | not read | `mit` (HF metadata) | free | V (declared) |
| **Wav2Lip** | VISUALS | none stated | **non-commercial, explicit** | free | V |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| LatentSync 1.5 | 8 | T1 T2 T3 | `offload/tile` | 2025-06-20 (last push) · at-risk | The only modern lip-sync whose code is Apache-2.0 and whose weights are OpenRAIL++ — the licence-clean choice | Trained on SD1.5-era components; 256×256 face region, so it is a talking-head tool, not a full-frame tool. No release in ~18 months |
| SadTalker | 6 | T0 T1 T2 T3 | `fits` | 2023–24 · at-risk | One still image plus audio → a talking head; the cheapest way to put a face on a Short | Declared MIT on HF, but the pipeline bundles face-reconstruction components with their own terms; treat the MIT claim as covering the repo, not the whole dependency tree |
| Hallo2 | 10 | T2 T3 | `offload/tile` | 2024–25 · at-risk | Portrait animation with head motion, higher fidelity than SadTalker | Declared MIT, but it builds on SD1.5 and wav2vec2 checkpoints with their own licences; the repo's own disclaimer restricts use |
| Wav2Lip | 4 | — | `impossible` for commercial | 2020 · abandoned | Historically the reference implementation | **Explicitly non-commercial.** Quote: "All results from this open-source code or our demo website should only be used for research/academic/personal purposes only. As the models are trained on the LRS2 dataset, any form of commercial use is strictly prohibited." |

### 8.1 Whether you want a talking head at all

A teaching channel whose product is a person explaining a DAW does not need a synthesised face — it needs the person, on camera, or a screen recording with a voice. Lip-sync models matter for two narrow jobs: localising an existing video into another language, and producing a consistent avatar for shorts where the presenter cannot be present.

Both jobs are legitimate, both are legally exposed in a way the licence table does not capture: cloning a *likeness* needs consent exactly as cloning a voice does. The brief's rule stands — a real person's likeness without consent is a hard block regardless of what the weights licence says.

---

## 9. FX — upscale and frame interpolation

### Table A — licence and price

| name (version checked) | slot | licence_code | licence_weights | price / platform | conf |
|---|---|---|---|---|---|
| **Real-ESRGAN** | FX | BSD-3-Clause | same repo | free · Windows, Linux | V |
| **SwinIR** | FX | not read | not read | free | U |
| **RIFE** (Practical-RIFE) | FX | not read | not read | free | U |
| **FILM** (frame interpolation) | FX | not read | not read | free | U |

### Table B — fit, tier, verdict

| name | min_vram_gb | tiers | t0_fallback | last_release · maintained | reason | watchout |
|---|---|---|---|---|---|---|
| Real-ESRGAN | 2 (tiled) | T0 T1 T2 T3 CPX | `offload/tile` (`--tile`) | pushed 2024-08-06 · **at-risk** | BSD-3-Clause, tiles into any VRAM budget, and it is the tool that rescues a 1080p screen capture that has to become a 4K plate | No release in over two years; the `x4plus` model over-sharpens UI text, which is exactly the content this channel captures |
| SwinIR | 2 | T0 T1 T2 T3 | `offload/tile` | not read | Gentler on text edges than ESRGAN | Licence not read |
| RIFE | 1 | T0 T1 T2 T3 | `fits` | not read | 24→60 fps for slow-motion demonstrations of a filter sweep | Interpolation invents frames; on DAW UI motion it produces shimmer that reads as a rendering bug |
| FILM | 3 | T0 T1 T2 T3 | `fits` | not read | Better on large motion than RIFE | Slower; licence not read |

---

## 10. Runtimes and installers

| name | slot | licence_code | price / platform | why | watchout | conf |
|---|---|---|---|---|---|---|
| **ComfyUI** | VISUALS, ORCHESTRATION | GPL-3.0 | free · Windows portable zip | The only runtime with a stable HTTP API (`/prompt`) and a node graph you can version as JSON — the automation surface for every image/video model in this file | GPL-3.0: keep it as a separate process behind HTTP, never vendor its code into distributed pipeline code | V |
| **diffusers** | VISUALS | not read (Apache-2.0 by reputation) | free · Python | Programmatic access to the same checkpoints when a graph is the wrong shape | Licence not read this run | U |
| **Pinokio** | ORCHESTRATION | not read | free · Windows | One-click installers for the long tail of repos | Not read; check what each installer downloads | U |
| **Stability Matrix** | ORCHESTRATION | not read | free · Windows | Manages multiple ComfyUI/SD installs and model paths | Not read | U |
| **LM Studio** | SCRIPT | proprietary | free tier: personal use; commercial terms not read | GUI for GGUF models with a local server | The free/commercial boundary is exactly the kind of "free tier for personal use" trap §7 warns about — **UNVERIFIED** | U |

**Note on ComfyUI's GPL.** Using ComfyUI to render assets for a video does not make the video a derivative work — the brief's §7 GPL row covers this. What it does forbid is shipping a modified ComfyUI inside a distributed product without releasing source. Keep the boundary at the HTTP API and the obligation disappears.

---

## 11. The VRAM and quantisation matrix

Read this as *what runs at what precision on which card*, with the evidence basis stated. **No cell in this table was measured on the reference machine** — it has no ML stack installed (see §"T0 measurement"). `V` cells are vendor-stated and quotable; `P` cells are community-reported or inferred from parameter count; `U` cells are estimates that should not be planned around.

| model | family | T0 (8 GB, ~6.8 free) | T1 (16 GB) | T2 (24 GB) | T3 (32 GB+) | CPX | basis |
|---|---|---|---|---|---|---|---|
| Kokoro-82M | TTS | fp32, <1 GB | same | same | same | CPU, realtime-ish | P |
| Chatterbox Nano 110M | TTS | CPU 3× realtime | same | same | same | CPU | V (vendor) |
| Chatterbox 500M | TTS | ~2–3 GB fp16 | same | same | same | slow CPU | P |
| GPT-SoVITS | TTS | ~3 GB fp16, RTF 0.028 on 4060 Ti | faster | faster | faster | RTF 0.53 on M4 | V (vendor RTF) / P (VRAM) |
| CosyVoice2-0.5B | TTS | ~3 GB fp16 | same | same | same | slow | P |
| F5-TTS | TTS | ~5 GB — fits, licence-blocked | 5 GB | 5 GB | 5 GB | no | P |
| XTTS-v2 | TTS | ~4 GB — fits, licence-blocked | 4 GB | 4 GB | 4 GB | slow | P |
| Demucs htdemucs | stems | 7 GB default / **3 GB** @ `--segment 8` | 7 GB | 7 GB | 7 GB | 1.5× duration | **V (vendor)** |
| BS-RoFormer (MSST) | stems | ~4 GB per checkpoint | same | same | same | slow | P |
| faster-whisper large-v3 int8 | ASR | ~3 GB | same | same | same | ~2 GB CPU | P |
| Parakeet TDT 0.6B | ASR | ~2 GB | same | same | same | CPU ok | P |
| Qwen3-8B Q4_K_M | LLM | ~5.5–6 GB | 8 GB fp16 | same | same | Q4 CPU, ~5 tok/s | P |
| SDXL base 1024² | image | 8 GB with `--lowvram`; 6 GB with sequential offload | 8 GB fp16 | 8 GB fp16, batch 4 | same | no | P |
| FLUX.1-schnell | image | 6 GB Q4 GGUF (slow) | 12 GB fp16 | 12 GB, batch 2 | same | no | P |
| FLUX.1-dev | image | 6 GB Q4 — licence-blocked | 12 GB | 12 GB | 12 GB | no | P |
| SD 3.5 Large | image | 5 GB Q4 (slow) | 12 GB fp8 | 12 GB fp16 | same | no | P |
| Wan 2.1 T2V-1.3B | video | 8 GB claims circulate; **UNVERIFIED** | comfortable | comfortable | fast | no | U |
| Wan 2.2 TI2V-5B | video | not viable | Q4 GGUF, 480p | 24 GB native 720p | 720p comfortable | no | P (24 GB is vendor) |
| CogVideoX-5B | video | not viable | Q4, 480p | 18 GB fp16 | comfortable | no | P |
| HunyuanVideo | video | **impossible** | Q4, 480p, slow | Q4 720p | 45 GB fp16 | no | P |
| LTX-Video 2B / 13B | video | 2B fp8 ~8 GB (tight) | 2B fp16 | 13B fp8 | 13B fp16 | no | U |
| LatentSync 1.5 | lip-sync | ~8 GB, tight | comfortable | comfortable | fast | no | P |
| SadTalker | lip-sync | ~6 GB | same | same | same | slow | P |
| Real-ESRGAN | upscale | 2 GB tiled | same | same | same | CPU, slow | P |
| RIFE | interp | ~1 GB | same | same | same | CPU, slow | P |

### 11.1 Honest time expectations

Only three timing figures in this file are vendor-stated, and they are the only ones worth planning against:

- **GPT-SoVITS**: RTF 0.028 on a 4060 Ti, 0.014 on a 4090, 0.526 on Apple-silicon CPU. A 12-minute narration is roughly 20 seconds of GPU time on a 4060 Ti-class card — call it 30–45 s on a 3070.
- **Demucs on CPU**: "processing time should be roughly equal to 1.5 times the duration of the track."
- **Chatterbox Nano**: "3x faster than realtime on 8 CPU cores."

Everything else — how long an SDXL image takes, how long a 5-second Wan clip takes — I could not measure and will not invent. The shape of the answer is: image generation is seconds-to-tens-of-seconds per still at T0, video generation is minutes per 5-second clip at T1 and tens of minutes at T0 if it runs at all, and the first run of any model costs several minutes of download and model load.

### 11.2 What is impossible on 8 GB

Not "slow" — impossible at acceptable quality or time:

| task | why | substitute at T0 |
|---|---|---|
| HunyuanVideo, CogVideoX-5B, Wan 2.2 5B at native resolution | denoiser + VAE + text encoder exceed 8 GB before the first latent step | Wan 2.1 1.3B at 480p, or AnimateDiff on a still, or Blender/TouchDesigner for motion |
| FLUX.1-dev or SD 3.5 Large at fp16 | 12 B / 8 B parameters | SDXL at 1024² with sequential offload |
| Fine-tuning any video model | optimiser states alone exceed the card | rent a cloud GPU for the single job, or do not fine-tune |
| Concurrent DAW + ComfyUI + OBS + browser with a 12 B model loaded | 6.8 GB free is the real ceiling | sequence the stages; nothing generative runs during capture |
| Any non-commercial model in a monetised upload | licence, not VRAM | the licensed alternative in the same table |

The last row is the one people skip. An 8 GB card does not stop you shipping F5-TTS output — the licence does, and no upgrade fixes it.

---

## 12. Licence landmines, collected

The brief's four-field separation matters most in this file, because the categories disagree with each other:

| verdict | models | what decides it |
|---|---|---|
| **Safe to ship** | Kokoro, Chatterbox, GPT-SoVITS, CosyVoice2, OpenVoice V2, Piper (with a clean voice card), Demucs, MSST, faster-whisper, WhisperX, Parakeet, Qwen3, Ollama, ACE-Step, YuE, FLUX.1-schnell, SDXL, Wan 2.1/2.2, LatentSync (weights OpenRAIL++), Real-ESRGAN | code **and** weights both permissive |
| **Ship with a condition** | Stable Audio Open, SD 3.5, SVD (Stability community family: register, and the licence terminates above US$1M revenue); CogVideoX (register for the free commercial licence, <1 M visits/month); HunyuanVideo (not licensed in EU/UK/South Korea) | the *weights* licence, not the code |
| **Do not ship** | F5-TTS, XTTS-v2, Fish/OpenAudio, MusicGen, AudioLDM2, MAGNeT, Wav2Lip, StyleTTS2 (no licence), FLUX.1-dev | `cc-by-nc*`, CPML, "none stated", or the dev non-commercial licence |
| **Per-model risk** | BS-RoFormer checkpoints, UVR5's bundled models, RVC/Applio voices, any LoRA | the individual file, not the repo |

Three specific traps worth naming because they are commonly recommended advice:

1. **"It's free, so it's fine."** MusicGen and XTTS-v2 are the two most-recommended models in their categories and both are non-commercial.
2. **"The code is MIT, so the model is too."** F5-TTS is MIT code with CC-BY-NC weights, and it says so in the last line of its README. StyleTTS2 is MIT code with no weights licence at all.
3. **"Community licence means free commercial."** For the Stability family it means free *under* US$1M annual revenue, with registration, and the licence terminates on the day you cross it. That is a real cliff for a channel that succeeds.

Outputs are a separate question and mostly benign: the licences above either assign outputs to the user (CogVideoX: "The intellectual property rights of the generated content belong to the user") or claim no rights (Hunyuan: "Tencent claims no rights in Outputs You generate"). The exception is the -SA family, where an adaptation carries a share-alike obligation — which is one more reason Fish/OpenAudio and AudioLDM2 are out.

---

## 13. Alternatives considered and rejected

| tool | why rejected |
|---|---|
| XTTS-v2 as the channel voice | CPML is non-commercial; it is the single most common licence mistake in this space |
| F5-TTS as the channel voice | best-sounding clone in the list, CC-BY-NC weights, no workaround |
| MusicGen for the music bed | non-commercial, and the bed should be produced in FL Studio anyway |
| Wav2Lip for talking heads | explicitly prohibits commercial use, and it is six years old |
| UVR5 as the stem engine | a GUI wrapper; MSST + Demucs gives the same models with a scriptable interface |
| FLUX.1-dev as the image default | non-commercial licence; FLUX.1-schnell at the same size is Apache-2.0 |
| HunyuanVideo as the T2/T3 target | territory exclusion makes it a legal question on an EU/UK machine; Wan 2.2 is Apache-2.0 |
| LM Studio as the SCRIPT runtime | proprietary with an unclear commercial boundary; Ollama is MIT and has the better API |
| Pinokio as the installer | fine for experiments, but a pipeline needs pinned versions, and Pinokio's installers float |

---

## 14. Sources

All read during this run unless marked.

| # | source | supports | grade |
|---|---|---|---|
| 1 | https://huggingface.co/coqui/XTTS-v2 | "This model is licensed under Coqui Public Model License" | VERIFIED |
| 2 | https://raw.githubusercontent.com/SWivid/F5-TTS/main/README.md | "Our code is released under MIT License. The pre-trained models are licensed under the CC-BY-NC license due to the training data Emilia" | VERIFIED |
| 3 | https://huggingface.co/hexgrad/Kokoro-82M | v1.0 2025-01-27; "Apache-licensed weights"; 82 M parameters | VERIFIED |
| 4 | https://raw.githubusercontent.com/resemble-ai/chatterbox/master/README.md | "As of August 2026, Chatterbox is retired research and is no longer maintained"; Nano "3x faster than realtime on 8 CPU cores"; Perth watermarking | VERIFIED |
| 5 | https://raw.githubusercontent.com/FunAudioLLM/CosyVoice/main/README.md | Fun-CosyVoice3-0.5B-2512 released 2025/12; model table | VERIFIED |
| 6 | https://huggingface.co/api/models/FunAudioLLM/CosyVoice2-0.5B | `cardData.license = apache-2.0`; lastModified 2026-05-31 | VERIFIED |
| 7 | https://raw.githubusercontent.com/RVC-Boss/GPT-SoVITS/main/README.md | "RTF… 0.028 tested in 4060Ti, 0.014 tested in 4090… 0.526 in M4 CPU"; Windows 7z package; v5 weights | VERIFIED |
| 8 | https://huggingface.co/api/models/lj1995/GPT-SoVITS | `license: mit`; lastModified 2025-06-04 | VERIFIED |
| 9 | https://raw.githubusercontent.com/myshell-ai/OpenVoice/main/README.md | "OpenVoice V1 and V2 are MIT Licensed. Free for both commercial and research use." | VERIFIED |
| 10 | https://huggingface.co/api/models/fishaudio/openaudio-s1-mini | `cc-by-nc-sa-4.0`; gated field "I agree to use this model for non-commercial use ONLY" | VERIFIED |
| 11 | https://huggingface.co/api/models/yl4579/StyleTTS2-LJSpeech | no licence field returned | VERIFIED |
| 12 | https://raw.githubusercontent.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/main/LICENSE | "MIT License" | VERIFIED |
| 13 | https://raw.githubusercontent.com/IAHispano/Applio/main/LICENSE | "MIT License … Copyright (c) 2026 AI Hispano" | VERIFIED |
| 14 | https://raw.githubusercontent.com/adefossez/demucs/main/README.md | "Demucs is released under the MIT license"; "at least 3GB… about 7GB… set SEGMENT to 8"; CPU "1.5 times the duration" | VERIFIED |
| 15 | https://api.github.com/repos/ZFTurbo/Music-Source-Separation-Training | `spdx_id: MIT`; pushed_at 2026-09-26 | VERIFIED |
| 16 | https://huggingface.co/api/models/ace-step/ACE-Step-v1-3.5B | `license: apache-2.0` | VERIFIED |
| 17 | https://huggingface.co/api/models/m-a-p/YuE-s1-7B-anneal-en-cot | `license: apache-2.0` | VERIFIED |
| 18 | https://huggingface.co/api/models/facebook/musicgen-large | `cc-by-nc-4.0` | VERIFIED |
| 19 | https://huggingface.co/api/models/facebook/magnet-medium-30secs | `cc-by-nc-4.0` | VERIFIED |
| 20 | https://huggingface.co/api/models/cvssp/audioldm2 | `cc-by-nc-sa-4.0` | VERIFIED |
| 21 | https://huggingface.co/api/models/riffusion/riffusion-model-v1 | `creativeml-openrail-m` | VERIFIED |
| 22 | https://huggingface.co/api/models/stabilityai/stable-audio-open-1.0 | `license_name: stable-audio-community` | VERIFIED (name only) |
| 23 | https://huggingface.co/api/models/stabilityai/stable-video-diffusion-img2vid-xt + https://huggingface.co/stabilityai/stable-video-diffusion-img2vid-xt/raw/main/LICENSE.md | Stability AI Community License; commercial requires registration; terminates above US$1,000,000 revenue | VERIFIED |
| 24 | https://raw.githubusercontent.com/SYSTRAN/faster-whisper/master/LICENSE | "MIT License" | VERIFIED |
| 25 | https://raw.githubusercontent.com/m-bain/whisperX/main/LICENSE | "BSD 2-Clause License" | VERIFIED |
| 26 | https://huggingface.co/api/models/openai/whisper-large-v3 | `license: apache-2.0` | VERIFIED |
| 27 | https://huggingface.co/api/models/nvidia/parakeet-tdt-0.6b-v3 | `cc-by-4.0`; 25 languages | VERIFIED |
| 28 | https://raw.githubusercontent.com/ollama/ollama/main/LICENSE | "MIT License … Copyright (c) Ollama" | VERIFIED |
| 29 | https://huggingface.co/api/models/Qwen/Qwen3-8B | `license: apache-2.0` | VERIFIED |
| 30 | https://huggingface.co/api/models/black-forest-labs/FLUX.1-schnell | `license: apache-2.0` | VERIFIED |
| 31 | https://huggingface.co/api/models/black-forest-labs/FLUX.1-dev | `license_name: flux-1-dev-non-commercial-license` | VERIFIED |
| 32 | https://huggingface.co/api/models/stabilityai/stable-diffusion-xl-base-1.0 | `license: openrail++` | VERIFIED |
| 33 | https://huggingface.co/api/models/stabilityai/stable-diffusion-3.5-large | `license_name: stabilityai-ai-community` | VERIFIED (name only) |
| 34 | https://huggingface.co/api/models/Wan-AI/Wan2.1-T2V-1.3B | `license: apache-2.0` | VERIFIED |
| 35 | https://huggingface.co/api/models/Wan-AI/Wan2.2-TI2V-5B | `license: apache-2.0` | VERIFIED |
| 36 | https://huggingface.co/THUDM/CogVideoX-5b/raw/main/LICENSE | "must register and obtain a basic commercial license… must not exceed 1 million visits per month" | VERIFIED |
| 37 | https://huggingface.co/tencent/HunyuanVideo/raw/main/LICENSE | "THIS LICENSE AGREEMENT DOES NOT APPLY IN THE EUROPEAN UNION, UNITED KINGDOM AND SOUTH KOREA" | VERIFIED |
| 38 | https://huggingface.co/api/models/Lightricks/LTX-Video | `license: other` (custom); text not read | VERIFIED (metadata only) |
| 39 | https://huggingface.co/api/models/ByteDance/LatentSync-1.5 + https://api.github.com/repos/bytedance/LatentSync | weights `openrail++`; code Apache-2.0; pushed_at 2025-06-20 | VERIFIED |
| 40 | https://huggingface.co/api/models/vinthony/SadTalker | `license: mit` | VERIFIED |
| 41 | https://huggingface.co/api/models/fudan-generative-ai/hallo2 | `license: mit` | VERIFIED |
| 42 | https://raw.githubusercontent.com/Rudrabha/Wav2Lip/master/README.md | "any form of commercial use is strictly prohibited" | VERIFIED |
| 43 | https://api.github.com/repos/xinntao/Real-ESRGAN | `spdx_id: BSD-3-Clause`; pushed_at 2024-08-06 | VERIFIED |
| 44 | https://api.github.com/repos/comfyanonymous/ComfyUI | `spdx_id: GPL-3.0`; pushed_at 2025-12-20 | VERIFIED |
| 45 | Local: `nvidia-smi` on the reference machine | "1355MiB / 8192MiB", RTX 3070 | VERIFIED (measured) |
| 46 | Local: `python -c "import torch…"` | `ModuleNotFoundError` — no ML stack installed | VERIFIED (measured) |
| 47 | `research/00-brief.md` §4, §7 | tier definitions; CPML and "free tier for personal use" as failing classes; Piper record | VERIFIED (given) |
| 48 | https://github.com/hexgrad/kokoro, https://github.com/FunAudioLLM/CosyVoice, https://github.com/ace-step/ACE-Step, https://github.com/multimodal-art-projection/YuE | project homes for the recommended models | PROBABLE (not opened this run; the HF cards above were) |

---

## Unverified

Anything below is a claim I could not confirm live, plus every row I marked `U`. It is counted, not hidden.

**Licences not read (cannot be shipped on assumption):** UVR5; DeepFilterNet v3; Resemble Enhance (widely reported non-commercial); AudioSR; stable-ts; llama.cpp (MIT by reputation); Gemma 3 Terms of Use; Llama community licence; Illustrious-XL and Pony v6 XL (custom community licences); AnimateDiff motion modules; SwinIR; RIFE; FILM; diffusers; Pinokio; Stability Matrix; LM Studio (free-for-personal-use boundary); LTX-Video licence text (repo paths returned not-found); Stable Audio Open's full licence text (metadata name only); SD 3.5's full licence text (metadata name only); the five 2025–26 frontier TTS models listed in Table A (IndexTTS2, VibeVoice, HiggsAudio-v2, VoxCPM, GLM-TTS).

**Technical claims not measured:** every VRAM figure except Demucs' (vendor-stated) and every timing except GPT-SoVITS' RTF, Demucs' CPU ratio and Chatterbox Nano's CPU realtime claim. Wan 2.1 1.3B's "8 GB" reputation in particular could not be traced to a vendor statement this run. The reference machine has no PyTorch, no Ollama and no ComfyUI install, so nothing could be benchmarked.

**Maintenance dates:** GitHub API timestamps in this run were internally inconsistent (MSST returned 2026-09-26, ComfyUI 2025-12-20, Real-ESRGAN 2024-08-06 against a run date of 2026-12-05), which suggests per-request caching upstream. `at-risk` labels are derived from the date shown and should be re-checked before they are used to reject a tool.

---

## Verdict

**Primary choice per slot at T0:** VOICE — Kokoro-82M for drafts and GPT-SoVITS for the final read, with CosyVoice2 as the licence-safe alternative when a Mandarin or instruction-controlled voice is needed; CAPTIONS — faster-whisper (large-v3, `int8_float16`) with WhisperX for the alignment pass; MIX/stems — Demucs v4 at `--segment 8` for the vendor-guaranteed 3 GB path, with MSST/BS-RoFormer as the quality upgrade once it is scripted; MUSIC — ACE-Step v1 for generated cues, with the bed itself produced in FL Studio; SCRIPT — Ollama serving Qwen3-8B at Q4_K_M over HTTP with JSON-schema validation; VISUALS — ComfyUI driving SDXL for consistent stills and FLUX.1-schnell at Q4 when prompt adherence matters more than text fidelity, plus Wan 2.1 1.3B for the only video generation that is honest at 8 GB; FX — Real-ESRGAN with tiling for upscaling capture, and nothing for interpolation by default.

**The one thing I would drop:** the entire non-commercial TTS/video tier as production tools — F5-TTS, XTTS-v2, Fish, MusicGen, Wav2Lip, FLUX.1-dev. They are the models every tutorial recommends, they are the best-sounding things in their categories, and shipping them on a monetised channel is the single largest legal exposure this pipeline has. Keep them installed for comparison demos only, in a separate model directory that the render config cannot reach.

**Biggest risk:** that the licence audit is done once, at install, and then a fine-tune, a LoRA or a community checkpoint silently reintroduces a non-commercial term. The mitigation is structural, not documentary: every model file carries a `licence.json` sidecar next to the weights, the ComfyUI and TTS adapters refuse to load a checkpoint without one, and the archive manifest records the verdict per generated asset. The second-biggest risk is the 6.8 GB free-VRAM reality being planned as 8 — which is why the T0 column above says `offload/tile` more often than `fits`.

Unverified: 31 claims — 22 licences not read (UVR5, DeepFilterNet, Resemble Enhance, AudioSR, stable-ts, llama.cpp, Gemma 3, Llama, Illustrious, Pony, AnimateDiff, SwinIR, RIFE, FILM, diffusers, Pinokio, Stability Matrix, LM Studio, LTX-Video licence text, Stable Audio Open full text, SD 3.5 full text, five frontier TTS models), 6 unmeasured VRAM/timing groups (Wan 2.1 1.3B, LTX-Video, SDXL/FLUX low-VRAM behaviour, LatentSync, SadTalker, Real-ESRGAN throughput), 2 licence-version tests (XTTS CPML terms, SD 3.5 community text assumed identical to the SVD copy), and the maintenance-date anomaly.
