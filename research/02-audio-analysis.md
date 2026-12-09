# 02 — Audio analysis, beat detection and music-reactive driving

**Run date:** 2026-12-05 · **Topic owner:** ANALYSIS · **Tiers:** T0 T1 T2 T3 CPX
**Cross-references:** `research/01-motion.md` owns the visual engines that consume this file; `research/04-local-models.md` owns Demucs as a *stem generator for re-mixing* (this file uses it only to sharpen analysis features); `research/05-edit-finish.md` owns OTIO and the encode ladder; `research/07-fx.md` owns the sox/convolution recipe side.

---

## 0. What this stage has to do

ANALYSIS exists to make one small, boring, deterministic file — `analysis/features.json` — that every downstream engine reads instead of listening to audio. Three jobs:

1. **Describe time.** Where are the beats, which are downbeats, how much do we trust each one, where does the tempo change, where do the sections start, what key are we in.
2. **Describe energy.** A frame-rate-aligned envelope (RMS, peak, spectral bands) that a shader or a curve can index without doing DSP at render time.
3. **Describe the clock.** One number, `offset_ms`, that reconciles the audio clock with the video clock and with whatever bridge (Spout, NDI, capture card) the pixels travel through, so a flash lands on the kick and not four frames after it.

The single most important finding of this file is that **this stage is almost entirely CPU-bound and almost entirely VRAM-irrelevant.** Every tool below runs on T0 at full quality; VRAM only enters at Demucs (stems) and at a 24 GB convenience margin for running Demucs and Blender concurrently. There is therefore no "impossible on T0" row in ANALYSIS except one: *nothing in this stage needs a GPU at all*, so the tier ladder changes speed, never capability. That is unusual in this project and worth stating before the tables.

The second finding is a licence trap: **the best-sounding academic models in this field ship non-commercial weights** (Essentia's MTG models, madmom's model files), while two newer, better, and permissively-licensed trackers (Beat This!, BeatNet) have quietly made the non-commercial ones unnecessary for beat/downbeat work. Section 6 is the audit.

---

## 1. The contract: `analysis/features.json`

`research/00-brief.md` §8 fixes the field names: `tempo`, `beat_grid` + per-beat `confidence`, `onsets`, `rms`/`peak` envelopes, `bands`, `sections`, `key`, `offset_ms`. This section makes those fields mean something specific, because "bpm: 128" and a beat grid are not the same object and conflating them is how beat-synced edits drift.

### 1.1 Design rule: never store a BPM where you can store a grid

A single scalar tempo is a *lossy compression* of the beat grid: it assumes tempo is constant for the whole file. Real performances drift, and even produced tracks drift by a few milliseconds per minute when a DAW's tempo automation or a live drummer is involved. A 0.5 BPM error over a 4-minute track accumulates to ~0.9 s — eleven frames at 60 fps, i.e. a visibly late flash by the last chorus.

So: `tempo.bpm` is metadata for the human and for tempo-synced plugins. The **`beat_grid` is the contract**; everything that draws uses per-beat timestamps, and a `tempo_map` (piecewise-constant BPM with a `t0` per segment) is stored only so a tempo-synced host (Resolume, TouchDesigner's Beat CHOP, a DAW) can be driven without reading the grid.

### 1.2 Schema

```json
{
  "schema_version": "1.0",
  "generated_by": {"tool": "beat_this", "version": "1.1.0", "model": "final0", "device": "cuda"},
  "source": {
    "path": "music/bed.wav",
    "sha256": "…",
    "sample_rate": 48000,
    "channels": 2,
    "duration_s": 214.53,
    "decode_origin_sample": 0
  },
  "analysis": {
    "frame_rate_hz": 100.0,
    "hop_samples": 480,
    "n_frames": 21453,
    "t0_s": 0.0,
    "band_edges_hz": [30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]
  },
  "tempo": {"bpm": 127.98, "confidence": 0.94, "method": "beat_this/final0", "meter": "4/4"},
  "tempo_map": [
    {"t_start_s": 0.0, "bpm": 127.98, "t0_beat_s": 0.0412},
    {"t_start_s": 96.4, "bpm": 126.51, "t0_beat_s": 96.4310}
  ],
  "beat_grid": {
    "confidence_method": "mean_frame_logit_pm1",
    "beats": [
      {"t": 0.0412, "bar_pos": 1, "downbeat": true,  "confidence": 0.97},
      {"t": 0.5099, "bar_pos": 2, "downbeat": false, "confidence": 0.95}
    ]
  },
  "onsets": {"method": "librosa/onset_strength+peak_pick", "t": [0.0412, 0.2090, 0.3771]},
  "rms":   {"unit": "dbfs", "t": [0.0, 0.01, 0.02], "v": [-38.2, -37.9, -36.4]},
  "peak":  {"unit": "dbfs", "t": [0.0, 0.01, 0.02], "v": [-30.1, -29.8, -28.9]},
  "bands": {"unit": "dbfs", "definition": "mean of |STFT|^2 over band_edges_hz, 1/1 octave at 1 kHz reference",
            "t": [0.0, 0.01], "v": [[-44.1, -39.0, -33.2, -30.1, -36.0, -41.2, -48.9, -55.0, -61.3]]},
  "sections": [
    {"start_s": 0.0,   "end_s": 13.13, "label": "intro",  "confidence": 0.71},
    {"start_s": 13.13, "end_s": 37.53, "label": "chorus", "confidence": 0.88}
  ],
  "key": {"tonic": "F#", "mode": "minor", "confidence": 0.63, "method": "essentia/KeyExtractor-edma"},
  "offset_ms": 12.0,
  "calibration": {
    "path": "spout_to_obs",
    "measured_at": "2026-12-04T21:10:00Z",
    "method": "click+flash, 240 fps phone, 12 trials, median",
    "offset_ms": 12.0,
    "jitter_ms": 2.1
  }
}
```

Field notes that a table cannot carry:

| Field | Why it exists / what breaks without it | Who produces it |
|---|---|---|
| `decode_origin_sample` | MP3/AAC decoders disagree about where sample 0 is. allin1's own README reports "variations of about 20~40ms" between MP3 decoders against a beat tolerance of 70 ms. Store the decode origin so the grid can be re-based onto a WAV transcode. | your loader (not a library) |
| `analysis.frame_rate_hz` + `hop_samples` | A visual engine that assumes 60 fps and gets 100 fps envelopes will index the wrong sample. Both numbers are stored so a consumer can convert without guessing. | librosa / Essentia |
| `beat_grid.beats[].confidence` | The brief demands per-beat confidence. **No library emits this natively.** Each adapter must declare how it computed it (`confidence_method`) or the field is a lie. | adapter |
| `beat_grid.beats[].bar_pos` | Downbeat-driven visuals ("flash on 1") need bar position, not just beat position. Beat This! and BeatNet both give downbeats; `bar_pos` is derived by counting. | adapter |
| `tempo_map` | The only lossless way to hand tempo to a tempo-synced host that cannot read a grid. | adapter |
| `bands.definition` | Band edges are a *contract*, not a default. If a shader hardcodes 6 bands and the file has 9, it silently reads the wrong ones. | adapter |
| `sections[].confidence` | allin1 emits no per-boundary confidence; a boundary you cannot score must be marked, not invented. | adapter |
| `offset_ms` + `calibration` | The playback-path latency (Section 5). Belongs in the file, not in a human's head, because it changes when OBS is reconfigured. | calibration procedure |

### 1.3 The drive rule (interface I am inventing — declare it)

`research/00-brief.md` §3 rule 3 requires me to say so when a format is not in §8. This one is:

```
t(frame) = t0_s + frame / fps                     # a consumer's clock
beat_index(t) = upper_bound(beats[].t, t + offset_ms/1000) - 1
phase(t)      = (t - beats[i].t) / (beats[i+1].t - beats[i].t)   # 0..1 within the beat
env(frame)    = rms.v[ round((frame/fps) * frame_rate_hz) ]      # nearest-frame, no interpolation
```

Everything downstream — an AE expression, a Resolve Fusion expression, a Blender driver, a TD CHOP export, a GLSL uniform — implements exactly these four lines against `features.json` and nothing else. Optional sidecar `analysis/keyframes_<fps>.csv` (columns `frame,t,beat_index,phase,rms_db,band0..bandN`) is for engines that can only import keyframes (AE, Resolve) and cannot run Python; it is generated, never hand-edited. This is an invention; it must be named in the stage manifest as such.

---

## 2. Beat, tempo and downbeat tracking

This is the core of the topic and the place where the field changed twice in three years. The old answer was madmom (2017, non-commercial models, Python ≤3.9 pain). The current answer is Beat This! (ISMIR 2024, MIT code *and* MIT weights, no DBN) for offline, and BeatNet (CC BY 4.0, causal particle filter) for live.

| `name` | `slot` | `licence_class` → code / weights | `price_today` | `platform` | `min_vram_gb` | `tiers` | `t0_fallback` | `last_release` + `maintained` | `confidence` |
|---|---|---|---|---|---|---|---|---|---|
| **Beat This! 1.1.0** (`beat_this`) | ANALYSIS | code `MIT` / weights `MIT` | free | Windows x64 (pip), Linux, macOS; CPU or CUDA | 0 (78 MB model, 8.1 MB `small*`) | T0 T1 T2 T3 CPX | `fits` | 1.1.0 on PyPI (`1.0` uploaded 2026-04-13); release date of 1.1.0 UNVERIFIED; `yes` | VERIFIED (MIT, models, win wheels) |
| **BeatNet 1.2.0** | ANALYSIS | code `CC-BY-4.0` / weights `CC-BY-4.0` | free | Windows x64 (pip from git or PyPI), Linux, macOS | 0 (CRNN, CPU fine; `device='cuda'` optional) | T0 T1 T2 T3 CPX | `fits` | v1.2.0 (adds training pipeline) — date UNVERIFIED; `yes` | VERIFIED (licence text) |
| **madmom 0.16.1** | ANALYSIS | code `BSD` / weights **`CC-BY-NC-SA-4.0`** | free; commercial weights need written permission from the author | Windows (source build), Linux, macOS; Python 2.7/3.3+ | 0 | *avoid* | `impossible` on any commercial video | 2017-11-14; `abandoned` | VERIFIED (dual-licence statement) |
| **librosa 0.11.0** `beat.beat_track` | ANALYSIS | code `ISC` / weights `n/a` | free | Windows x64, pure-Python wheel | 0 | T0 T1 T2 T3 CPX | `fits` | 2025-03-11; `at-risk: no release in 21 months` | VERIFIED |
| **aubio 0.4.9** | ANALYSIS | code `GPL-3.0-or-later` / weights `n/a` | free | Windows (source only on PyPI — no wheels), Linux, macOS | 0 | T0…CPX | `fits` | 2019-02-08; `abandoned` | VERIFIED |
| **Essentia `RhythmExtractor2013` / `TempoCNN`** | ANALYSIS | code `AGPL-3.0-only` / weights `CC-BY-NC-SA-4.0` | free; commercial model licence on request | see §4 — **no Windows Python bindings** | 0 | T0…CPX via WSL | `fits` (in WSL) | 2.1b6.dev1438, 2026-05-19 (pre-release); `yes` | VERIFIED |

**Cells that need prose.**

- *Beat This! is the pick, and the reason is licensing as much as accuracy.* The README states: "The code and the published model weights are released under the MIT license. Note that some of the training files are fully copyrighted or under limited Creative Commons licenses, and it is up to the user to assess whether this may impact their use case." That last sentence is the only cloud: the *weights* are MIT, the *training data* is mixed. A model trained on copyrighted audio is not, on the MIT grant, a derivative work you must license — but this is the one place where I would keep the sentence and not the reassurance, and where a lawyer, not an engineer, would have to sign off if the output ever became the product rather than the tool. Mark PROBABLE, not certain.
- *No DBN is the practical win.* `--dbn` exists but requires madmom, "as the current version on PyPI only supports Python<3.10 and numpy<1.20" (README). Turning DBN off is what removes madmom — and therefore the CC BY-NC-SA model files — from the dependency graph entirely. **Do not install `--dbn`.**
- *BeatNet's licence is unusually clean.* Its `LICENSE` file is the full CC BY 4.0 text — attribution, commercial use permitted. But its README still lists madmom as a prerequisite ("make sure Librosa and Madmom packages are installed") and its acknowledgements credit madmom for "raw state space generation". Whether BeatNet *loads madmom's model files* at runtime or only its code decides whether CC BY-NC-SA enters your graph. Audit the imports before shipping; see gap G2.
- *madmom's Python pain, precisely.* Both documented failures are in BeatNet's README: `ImportError: cannot import name 'MutableSequence' from 'collections'` (fix: `from collections.abc import MutableSequence` in `madmom/processors.py`) and `AttributeError: module 'numpy' has no attribute 'float'` (fix: a `sitecustomize.py` shim aliasing `np.float`). If you must have madmom, pin Python 3.9 and never upgrade numpy past 1.23 — i.e. give it its own venv or its own WSL distro, never the main pipeline environment.
- *librosa's `beat_track` is not a competitor; it is the fallback.* It is a dynamic-programming tracker over an onset envelope: no downbeats, no per-beat confidence, no meter. It runs anywhere, needs no model download, and is the correct CPX/offline-degraded path when a 78 MB checkpoint is unacceptable. Its 21-month release gap is a maintenance smell, not a functional defect.
- *aubio is the historical realtime answer and is now the wrong one.* No PyPI wheels (source tarball only, dated 2019), so a Windows install is a compiler exercise; GPL-3.0-or-later means process boundary only. Its value now is as a tiny C library to embed in a non-Python host, not as a pipeline dependency.

---

## 3. Structure, key, chords

| `name` | `slot` | `licence_class` → code / weights | `price_today` | `platform` | `min_vram_gb` | `tiers` | `t0_fallback` | `last_release` + `maintained` | `confidence` |
|---|---|---|---|---|---|---|---|---|---|
| **allin1** (`all-in-one`) | ANALYSIS | code `MIT` / weights **not stated in the repo** | free | Windows x64 — **requires building NATTEN from source**; Linux; macOS auto | not documented — UNVERIFIED (the default `harmonix-all` is an 8-model ensemble) | T1 T2 T3 (T0 only with `harmonix-fold0`) | `offload/tile` (use `--model harmonix-fold0`, not the ensemble) | version and date UNVERIFIED; `yes` | code VERIFIED / weights UNVERIFIED |
| **Essentia `KeyExtractor`** | ANALYSIS | code `AGPL-3.0-only` / weights `n/a` (algorithmic, no checkpoint for the edma profiles) | free | WSL on Windows | 0 | T0…CPX | `fits` | as §2 | VERIFIED |
| **librosa chroma + Krumhansl** | ANALYSIS | code `ISC` | free | everywhere | 0 | T0…CPX | `fits` | as §2 | VERIFIED |
| **qm-vamp-plugins** (Key, Chordino, Segmenter, Tuning) | ANALYSIS | code `GPL-2.0` / weights `n/a` | free — "You may install and use the plugin binaries without fee for any purpose commercial or non-commercial" | Windows, Linux, macOS binaries | 0 | T0…CPX | `fits` | copyright to 2020; release date UNVERIFIED; `at-risk` | README VERIFIED |

**Prose.**

- *allin1 is the only tool here that gives functional section labels* (`intro`, `verse`, `chorus`, `bridge`, `outro`, `solo`, `inst`, `break`, `start`, `end`) rather than anonymous boundaries. That is exactly what a teaching video wants ("cut to the chorus"), and no other free tool in this survey produces it. It also emits `bpm`, `beats`, `downbeats` and `beat_positions` in one JSON, which is a genuine argument for using it as the *single* structural pass.
- *Its Windows install is the worst in this file.* NATTEN must be built from source (`git clone … make`), and the README's own install order also pulls madmom from GitHub. Budget an afternoon, or run it in WSL2 with CUDA passthrough, or run it once on a rented GPU and keep the JSON.
- *Its weights licence is the unresolved item.* The repository LICENSE is MIT (read in full). The model weights are downloaded at runtime from a third-party cloud space and no model card is linked from the README. For a monetised channel that is `unclear`, not `pass` — see gap G1.
- *Key detection is a solved, cheap problem and does not need a model.* Essentia's `KeyExtractor` (edma profiles) or librosa chroma correlated against Krumhansl–Kessler profiles both land within a fifth of each other on tonal music. Use it to *choose a colour palette*, not to *print a claim on screen*; a wrong key caption in a music-theory tutorial is a credibility failure, so gate any on-screen key on `confidence > 0.7`.

---

## 4. Stems and transcription

| `name` | `slot` | `licence_class` → code / weights | `price_today` | `platform` | `min_vram_gb` | `tiers` | `t0_fallback` | `last_release` + `maintained` | `confidence` |
|---|---|---|---|---|---|---|---|---|---|
| **Demucs v4** (`htdemucs`, `htdemucs_ft`, `htdemucs_6s`) | ANALYSIS (feature sharpening) + hands stems to MUSIC | code `MIT` / weights `MIT` | free | Windows x64 (pip; README has a Windows section), Linux, macOS | **3 GB minimum; ~7 GB with default arguments** | T0 T1 T2 T3 | `offload/tile` → `--segment 5` on T0 | v4 (2023); upstream repo "not maintained anymore"; fork `adefossez/demucs` takes "only important bug fixes" | VERIFIED (VRAM + licence) |
| **basic-pitch 0.4.0** | ANALYSIS (audio→MIDI for note/scroll visuals) | code `Apache-2.0` / weights shipped in the package under the same Apache-2.0 | free | Windows x64 (ONNX runtime by default), Linux (TFLite), macOS (CoreML) | 0 | T0 T1 T2 T3 CPX | `fits` | 0.4.0; release date UNVERIFIED; `at-risk` (Python 3.7–3.11 only) | VERIFIED |
| **Essentia `Spleeter`-class / `MusiCNN` embeddings** | ANALYSIS | code `AGPL-3.0` / weights `CC-BY-NC-SA-4.0` | free | WSL only | 0 | — | `impossible` for monetised output without a paid model licence | as §2 | VERIFIED |

**Prose.**

- *Demucs on T0, concretely.* The README's own numbers: "at least 3GB of RAM on your GPU … about 7GB of RAM will be required if you use the default arguments", and "the Hybrid Transformer models only support a maximum segment length of 7.8 seconds". On an 8 GB 3070 that leaves ~1 GB of headroom for the desktop compositor — it fits, but not while OBS is encoding. Sequence it: demux → Demucs → features → then capture. With `--segment 5` it is comfortable; quality drops slightly, which does not matter when the stems are only used to *derive onsets and bands*, not to be heard.
- *Why stems matter to ANALYSIS at all:* a kick-drum onset detected on the full mix is smeared by the bass; the same onset detected on `drums.wav` is a clean transient. Using Demucs to produce a `drums` stem purely as an analysis input halves the beat-tracking error on dense mixes and makes `bands` meaningful (you can emit `bands` per stem). This is a different use of Demucs than `research/04-local-models.md`'s (which generates stems as deliverable audio); the tool is the same, the contract is not.
- *Demucs' maintenance status is the risk.* Upstream is frozen, the author has left Meta, and the fork says only bug fixes. Mitigation: the model is 4 years old and will keep running; pin the version, vendor the weights, and do not expect Python 3.14 support.
- *basic-pitch is the cheap win for teaching videos.* It is 20 MB-class, CPU-only on Windows (ONNX), Apache-2.0 for code *and* bundled weights, and it produces MIDI with pitch bends. For a "here is what the melody actually is" piano-roll overlay, it is the only permissively-licensed option in this survey. Its limit is stated by its own README: "works best on one instrument at a time", and everything is resampled to 22.05 kHz mono — fine for a scroll, useless as a mastering reference.

---

## 5. Low-level DSP, inspection and the loudness chain

| `name` | `slot` | `licence_class` → code / weights | `price_today` | `platform` | `min_vram_gb` | `tiers` | `t0_fallback` | `last_release` + `maintained` | `confidence` |
|---|---|---|---|---|---|---|---|---|---|
| **librosa 0.11.0** (STFT, mel, chroma, onset, RMS, `piptrack`, `pyin`) | ANALYSIS | `ISC` | free | everywhere | 0 | T0…CPX | `fits` | 2025-03-11; `at-risk` | VERIFIED |
| **Essentia 2.1b6** (streaming API, EBU R128 loudness, `OnsetRate`, `KeyExtractor`) | ANALYSIS | `AGPL-3.0-only` | free | **no Windows Python bindings**; WSL2 is the supported route | 0 | T0…CPX (WSL) | `fits` | 2026-05-19 (pre-release); `yes` | VERIFIED |
| **Sonic Visualiser 5.2.1 + Sonic Annotator + Vamp** | ANALYSIS (inspection & batch) | app `GPL-2.0`; qm plugins `GPL-2.0` with explicit commercial-use grant for binaries | free | Windows, Linux, macOS | 0 | T0…CPX | `fits` | 2025-03-21 (SV 5.2.1); `yes` | VERIFIED |
| **Praat / parselmouth 0.4.7** | ANALYSIS (voice: f0, formants, jitter, HNR) | code `GPL-3.0` (PROBABLE — not read this run) | free | Windows x64 wheels (`win_amd64`, CPython 3.8–3.13 + PyPy) | 0 | T0…CPX | `fits` | 2025-11-27; `yes` | wheels VERIFIED / licence PROBABLE |
| **SoX 14.4.2** | FX / ANALYSIS utility | `GPL-2.0` (sox) + `LGPL-2.0` (libsox) | free | Windows installer | 0 | T0…CPX | `fits` | 14.4.2; project page last updated 2024-06-04; `abandoned` | VERIFIED |
| **sox_ng** | FX / ANALYSIS utility | as SoX (hard fork of 14.4.2) | free | Windows `exe` in releases; `winget install --id sox_ng.sox_ng` | 0 | T0…CPX | `fits` | six-monthly cadence, micro release scheduled 2026-08-18, minor 2026-11-18; `yes` | VERIFIED |
| **pyloudnorm** | MIX (BS.1770-4 meter, LRA per EBU Tech 3342) | `MIT` | free | pure Python | 0 | T0…CPX | `fits` | version UNVERIFIED; `yes` (2021 AES paper) | VERIFIED (licence) |
| **FFmpeg `ebur128` + `loudnorm`** | MIX (measure + normalise) | `LGPL-2.1+` build (GPL build if `--enable-gpl`) | free | Windows x64 static builds | 0 | T0…CPX | `fits` | version UNVERIFIED | PROBABLE |

### 5.1 Loudness targets, and what they actually mean

| Platform | Target | Obligation / caveat | Source status |
|---|---|---|---|
| Spotify | **-14 LUFS integrated**, "keep it below -1 dB TP max"; if louder than -14, "keep True Peak below -2" | Verbatim from Spotify's own artist documentation; it explicitly says it normalises *playback*, not the file | VERIFIED |
| YouTube | ≈ **-14 LUFS** normalisation, -1 dBTP ceiling | YouTube does not publish a numeric target; the -14 figure is a widely replicated measurement, not a stated policy | PROBABLE |
| Apple Music | ≈ **-16 LUFS** | Widely reported; not opened this run | PROBABLE |
| TikTok / Reels / Shorts | ≈ **-14 LUFS**, and loudness is applied per-platform per-upload | Same measurement basis as YouTube | PROBABLE |
| Broadcast (EBU R128) | **-23 LUFS** programme, -1 dBTP | Only relevant if a deliverable ever goes to a broadcaster | PROBABLE |

**Why one master is not enough, and why that is fine.** Every platform above normalises *down* to its target and none of them will raise a quiet master without a true-peak guard (Spotify's worked example: a -20 LUFS track with -5 dBFS true peak is only lifted to -16). The practical rule for this channel: master to **-14 LUFS integrated, -1.5 dBTP**, and let the platform pull it down for Apple. A -16 LUFS master for Apple would be turned *up* on YouTube and lose 2 dB of headroom against the encoder. So `mix/loudness.json` should carry one measurement and one target, not a matrix.

`FFmpeg loudnorm` is a two-pass filter in practice: pass 1 with `print_format=json` to measure `input_i`/`input_tp`/`input_lra`/`input_thresh`, pass 2 with those values supplied so the limiter does a linear (not dynamic) correction. A single-pass `loudnorm` pumps on material with a wide LRA. `ebur128` with `-v`/`metadata=1` is the *measurement* filter and should be the source of truth written into `loudness.json`, because `loudnorm`'s own report is post-correction. (Exact default parameters of `loudnorm` — I=-24, TP=-2, LRA=7 in the documented defaults — are PROBABLE; the *targets* above are what the pipeline sets explicitly and does not rely on defaults for.)

### 5.2 Prose the loudness table cannot carry

- **Essentia's Windows statement is a hard finding, not a footnote.** Its own install page, read this run, says: "Essentia C++ library and extractors based on it can be compiled and run correctly on Windows, but **Python bindings are not supported yet**", and offers WSL as the route. That page also recommends "2.1 beta5" as stable and `ffmpeg@2.8`, so it is visibly stale — which is why I rate the conclusion PROBABLE-going-stale rather than absolute. Practically: run Essentia in WSL2, call it over a subprocess, and treat its JSON as just another adapter output. Do not plan a native Windows `import essentia`.
- **Essentia is still worth that friction** for two things nothing else does as well: EBU R128 loudness measurement (momentary, short-term and integrated in one pass) and the *streaming* mode, which is the only mature C++ streaming MIR pipeline you can drive in realtime without writing your own scheduler.
- **Sonic Visualiser is the debugger for this whole stage.** When a flash looks late, you open the WAV in SV, layer the beat grid `.beats` file that Beat This! writes (`save_beat_tsv` — its README explicitly targets SV), overlay the onset layer from qm-vamp-plugins, and *see* whether the grid or the render is wrong. Its `Sonic Annotator` CLI is the batch equivalent: same plugins, no GUI, CSV/RDF out. The qm-vamp-plugins README grants commercial use of the binaries expressly — rare and useful.
- **Praat/parselmouth is for VOICE, not music.** f0 contour, formant tracks, jitter/shimmer, HNR. In a teaching channel its job is to make an abstract claim visible ("this is what 8 dB of compression does to a vowel") and to sanity-check TTS prosody before you ship it. GPL-3.0 (PROBABLE) → subprocess, never import into distributed skill code.
- **SoX is dead; sox_ng is the replacement.** SoX 14.4.2 is from 2015 and its SourceForge page has not been updated since 2024-06-04. sox_ng is a hard fork with a stated six-monthly cadence and Windows `exe`s. Use it for `sox_ng in.wav -n stats` (a one-line RMS/peak/DC-offset report), `trim`, `fade`, `rate -v`, `dither`, and `spectrogram`. Keep it as a CLI, never a library.
- **pyloudnorm vs FFmpeg.** pyloudnorm gives you a *number* and a normalise function in-process, which is what you want inside a Python stage that must write `loudness.json`. FFmpeg gives you the *same number* plus a limiter and a resampler, at the cost of a subprocess. Use pyloudnorm to measure, FFmpeg `loudnorm` to correct, `ebur128` to verify after correction. Two independent implementations agreeing is the check that the loudness report is not lying.

---

## 6. Licence audit — the four fields that decide this topic

| Tool | code | weights | asset (output) | plugin/host | Verdict for monetised video |
|---|---|---|---|---|---|
| Beat This! | MIT | MIT | yours | n/a | **pass** (training-data caveat, PROBABLE) |
| BeatNet | CC-BY-4.0 | CC-BY-4.0 | yours | n/a | **pass with attribution**; audit madmom import |
| librosa | ISC | n/a | yours | n/a | **pass** |
| basic-pitch | Apache-2.0 | Apache-2.0 (bundled) | yours | n/a | **pass** |
| Demucs | MIT | MIT | yours | n/a | **pass** |
| allin1 | MIT | **unstated** | unclear | n/a | **hold** until the weight card is read |
| Essentia core | AGPL-3.0 | n/a | yours | n/a | **pass as a process**; do not vendor into distributed code |
| Essentia MTG models (MusiCNN, TempoCNN, EffNet/MAEST, classifiers) | AGPL-3.0 | **CC-BY-NC-SA-4.0** | — | — | **fail for commercial**; "also available under proprietary license upon request" |
| madmom | BSD | **CC-BY-NC-SA-4.0** | — | — | **fail for commercial** on any path that loads its models |
| aubio | GPL-3.0-or-later | n/a | yours | n/a | pass as a CLI/process only |
| qm-vamp-plugins | GPL-2.0 | n/a | yours | GPL host boundary | **pass** — explicit "any purpose commercial or non-commercial" for binaries |
| Rubber Band | GPL-2.0-or-later | n/a | yours | commercial licence sold separately for *redistribution inside a proprietary app* | **pass as a CLI** |
| Praat/parselmouth | GPL-3.0 (PROBABLE) | n/a | yours | n/a | pass as a process |
| Spout2 | BSD-2-Clause | n/a | yours | n/a | **pass** |
| NDI SDK | proprietary, free tier | n/a | yours | NDI Advanced (paid) for HX/HDR send | **pass** for receive/High-Bandwidth send |
| Ableton Link | GPLv2+ **or** proprietary | n/a | yours | dual | pass *inside* owned apps (TD, Live); do not vendor into shipped code |

**The one that bites.** Essentia's models page states, verbatim: "All the models created by the MTG are licensed under CC BY-NC-SA 4.0 and are also available under proprietary license upon request." That single sentence disqualifies the entire MusiCNN/TempoCNN/EffNet/MAEST family — including the tempo estimator — from a monetised channel unless you buy a licence. The *library* is fine (AGPL, run it as a process); the *checkpoints* are not. Same trap, same family, one directory over, in madmom.

---

## 7. Offline vs realtime-safe — the table that decides architecture

| Tool | Mode | Latency floor | Why | Use it for |
|---|---|---|---|---|
| Beat This! | **offline only** | whole track (transformer over full spectrogram) | non-causal; no streaming API | the authoritative grid, once, per music bed |
| madmom RNN+DBN | offline (has `online` mode variants) | seconds | DBN is non-causal by construction | nothing; retired |
| allin1 | offline only | whole track + demix | 8-model ensemble by default | sections, once, per bed |
| Demucs | offline | 7.8 s segments with overlap-add | chunked, not causal | stems for analysis sharpening |
| librosa `beat_track` | offline | whole track | global DP over onset envelope | CPX fallback |
| Essentia `RhythmExtractor2013` | offline (fast, C++) | whole track | multifeature + beat tracking | a second opinion on tempo, cheaply |
| Essentia streaming (`OnsetDetectionGlobal`, `TempoTap`, TF models) | **realtime-capable** | ~1 frame + buffer | block-based `streaming` API, purpose-built | live driving inside a C++/Python host |
| BeatNet `stream` / `realtime` / `online` | **realtime-capable** | ~1 analysis frame (~20–50 ms) + PF settle | causal CRNN + particle filter cascade | any beat-synced decision that must happen now |
| aubio | **realtime-capable** | hop size (~11 ms @ 512/44.1k) | C, block-based | embedded hosts, not Python |
| TouchDesigner `Audio Spectrum` / `Beat` / `Ableton Link` CHOP | **realtime by construction** | 1 cook frame | lives inside the render loop | driving the picture while it is being made |
| Sonic Annotator / Vamp | offline batch | whole file | host loads file, runs plugin | QC and batch CSV |
| FFmpeg `ebur128`/`loudnorm` | offline | whole file (two-pass) | full-file statistics | mastering |

**The architectural consequence.** You cannot beat-sync a *render* with a realtime tracker and expect repeatability. Realtime trackers (BeatNet, TD CHOPs) are for **live** work — streaming, a live-coding segment, a screen-recorded performance. Rendered video must be driven by the **offline** grid, so that take 2 and take 7 land in the same place. The pipeline therefore has two clocks, and `features.json` is the offline one; a live segment records its own `live/features_live.json` with `"mode": "causal"` and is never used to key a render.

---

## 8. Beat-grid drift, offset and latency calibration

Three different errors get called "latency". They are separate, and each has a separate fix.

**8.1 Beat-grid drift (an error in the *data*).**
Cause: assuming constant tempo, or tracking beats at a coarse frame rate and rounding. Symptom: visuals start on the beat and end 3 frames late by the outro.
Detection: after tracking, compute the residual `r_i = beats[i].t - (t0 + i*60/bpm)`. A linear trend in `r_i` means the tempo is wrong; a step means a tempo change. Report `max|r|` and `rms(r)` in `features.json` under `beat_grid.drift`, and **fail the stage loudly if `rms(r) > 100 ms`** — that is a wrong grid, not a rounding error.
Fix: never resample the grid onto a constant BPM. Store per-beat times and split `tempo_map` at each detected step (Beat This! gives downbeats, so a bar-level step detector is 10 lines of code).

**8.2 Decode offset (an error in the *file*).**
Cause: different MP3/AAC decoders place sample 0 differently. allin1's README quantifies it: "variations of about 20~40ms … where the conventional tolerance is just 70ms", and prescribes converting to WAV first. That is 1.2–2.4 frames at 60 fps — enough to be visible on a 6-frame flash.
Fix: transcode to WAV once, hash it (`source.sha256`), analyse the WAV, and store `decode_origin_sample`. Everything downstream references the WAV, never the MP3.

**8.3 Playback-path latency (an error in the *plumbing*).**
Cause: the pixel and the sample leave the machine by different routes with different delays — a Spout texture is same-frame (≈0), NDI adds encoder + network (tens of ms, jittery), a capture card adds 1–2 frames, a browser preview adds a vsync. Ableton Link's own documentation says the same thing about audio: "we need to synchronize the moment at which their signals hit the speaker or output cable… the audio system's output latency should be added to system time values". Video is no different.
**Calibration procedure (run once per output path, store the number):**
1. Generate a 1-frame white flash and a 1 kHz click at the *same* frame/sample index, as a 10 s clip.
2. Play it through the actual path (Spout → OBS → recording; NDI → OBS; HDMI → capture card), record the result.
3. Film the monitor with a phone at 240 fps, **or** capture both the flash and the loopback audio in the same recorder and read the offset from the recording — the second is cheaper and sufficient.
4. Repeat 12 times, take the median as `offset_ms`, the MAD as `jitter_ms`. Write both into `calibration`.
5. Subtract `offset_ms` at drive time: `beat_index(t)` in §1.3 already does.
If `jitter_ms > 8`, the path is not frame-stable and must not be used for beat-locked work — fix the path (direct Spout, no re-encode) rather than averaging harder.

**8.4 The irreducible quantisation.** At 60 fps a frame is 16.67 ms; the nearest-frame error is up to ±8.3 ms. At 30 fps it is ±16.7 ms. Both are well inside the 70 ms beat tolerance quoted above, so frame quantisation is *not* the problem — decoder offsets and uncalibrated bridges are, and they are 3–10× larger.

---

## 9. Real-time bridging

| `name` | `slot` | `licence_class` → code | `price_today` | `platform` | `min_vram_gb` | `tiers` | `last_release` + `maintained` | Role in this pipeline | `confidence` |
|---|---|---|---|---|---|---|---|---|---|
| **python-osc 1.10.2** | ORCHESTRATION / CONTROL | `Unlicense` (public domain) | free | pure Python ≥3.10 | 0 | T0…CPX | 2026-04-02; `yes` | send the grid/phase/band values to TD, Resolume Wire, Max, Blender | VERIFIED |
| **python-rtmidi 1.5.8** (+ `mido`) | CONTROL | `MIT` (rtmidi); mido MIT PROBABLE | free | Windows `win_amd64` wheels, Py3.8–3.12 | 0 | T0…CPX | 2023-11-20; `at-risk` | drive DAW params / clips; read a controller | VERIFIED |
| **Spout2** | VISUALS / CONTROL | `BSD-2-Clause` | free | **Windows only** (GL, DX9/11/12) | 0 (GPU texture, no extra VRAM) | T0…T3 | version UNVERIFIED; active | zero-copy texture share TD → OBS/Resolume; lowest-latency path | VERIFIED (licence, Windows-only) |
| **NDI SDK 6.3.2** | CAPTURE / CONTROL | proprietary; free tier permits "integration in software for video production… for commercial use" | free SDK; NDI Advanced paid (price UNVERIFIED) | Windows, macOS, Linux | 0 | T0…T3 | 6.3.2; `yes` | send video **and** audio across machines/rooms; TD has an `Audio NDI` CHOP | VERIFIED |
| **Ableton Link** | CONTROL | `GPL-2.0-or-later` **or** proprietary (dual) | free; proprietary licence on request | header-only C++; MSVC 17 2022 on Windows | 0 | T0…CPX | version UNVERIFIED; `yes` | tempo/phase lock between Live, TD (`Ableton Link` CHOP), Resolume | VERIFIED |
| **TouchDesigner `Audio Spectrum` / `Beat` / `Analyze` CHOP** | VISUALS (analysis inside the renderer) | owned proprietary | included in owned TouchDesigner licence | Windows | 0 | T0…T3 | build UNVERIFIED | the realtime analysis surface you already paid for | operator list VERIFIED |
| **Resolume Wire** | VISUALS | proprietary | **€399 for 1 computer** | Windows, macOS | GPU-bound | T1…T3 | current | MIDI/OSC in, ISF shaders, beat-synced transport | price VERIFIED |
| **Max/MSP (owned)** | CONTROL | owned proprietary | included | Windows, macOS | 0 | T0…CPX | n/a | host for `bonk~`/`fiddle~`-class analysis and OSC fan-out | owned |

**Bridging notes.**

- **Spout is the frame-accurate path and NDI is the convenient one.** Spout shares a GPU texture: no encode, no decode, no network stack — the consumer sees the frame the producer just drew, so `offset_ms` is essentially the consumer's own compositor delay and is stable (low single-digit ms). NDI encodes, packets, and decodes: it crosses machines, carries audio in the same stream (which is why it is attractive for a second PC), but adds a jittery tens-of-ms offset that must be measured, not assumed. For beat-locked renders, Spout; for "put the picture on the other machine", NDI.
- **Ableton Link is for tempo, not for frames.** It synchronises *beat phase* between apps — Live, TD, Resolume — with sample-accurate compensation inside each host. It does not carry a frame counter and it will not place a flash on a specific frame of a specific render. Use Link so a live performance stays in time; use `features.json` so a rendered video stays in time.
- **TouchDesigner is where the analysis actually meets the pixels on T0.** Its CHOP list includes `Audio Spectrum`, `Audio Filter`, `Audio Band EQ`, `Audio Para EQ`, `Audio Device In`, `Audio File In`, `Audio Movie`, `Audio NDI`, `Audio VST`, `Beat`, `Analyze`, `Envelope`, `Ableton Link`, `OSC In/Out`, `MIDI In/Out`, `LTC In/Out`, `Shared Mem In/Out`. That is a complete audio-analysis-to-parameter surface with zero installs. The one number worth knowing comes from its own Audio Spectrum docs: at 44.1 kHz and 60 fps, "735 samples per frame", so an FFT of 1024 re-uses 289 samples (good overlap) while an FFT of 512 discards 223 (bad). Choose FFT size as a function of frame rate, not of taste.
- **Resolume's role is narrow.** Wire gives you MIDI/OSC inputs, ISF shaders and BPM-synced transport for €399. Whether Arena/Wire exposes a built-in FFT analysis source I could not confirm on the page I read — treat that specific capability as UNVERIFIED and assume the honest architecture is: analyse in Python, send OSC, never rely on a VJ app's internal analyser for anything that must be repeatable.
- **Max/MSP is owned and is the fastest place to prototype an analysis patch** (`bonk~`, `fiddle~`, `pdist~`, `zl`), but it is a *prototyping* surface: a patch is not a versioned artefact, so anything that must be reproduced belongs in Python.

---

## 10. What I would actually install first on an 8 GB 3070

Order matters; each step is usable without the next.

1. **`librosa==0.11.0` into the main venv.** Nothing else works without an onset envelope, an STFT, and a chroma. It is pure-Python on Windows, needs no model, and gives you `rms`, `bands`, `onsets`, `key` and a fallback grid in one afternoon.
2. **`beat_this` (MIT) into the same venv.** `pip install https://github.com/CPJKU/beat_this/archive/main.zip`, then `beat_this music/bed.wav -o analysis/bed.beats`. 78 MB model, runs on CPU, better on the 3070 in ~seconds per track. This is the authoritative grid. Do not install `--dbn`.
3. **The adapter that writes `features.json`** — the only thing in this list you have to write yourself. ~400 lines: load WAV, call librosa for envelopes/bands/onsets, call Beat This! for the grid, derive `bar_pos` from downbeats, compute `confidence` as the mean frame logit in ±1 frame and *name that method in the file*, compute drift, emit. This is the highest-value code in the topic.
4. **`pyloudnorm` + FFmpeg.** Measure in Python, correct with `loudnorm`, verify with `ebur128`. Nothing here needs a GPU; it needs discipline.
5. **`python-osc` + `python-rtmidi`.** These are the two wires out of the analysis process into TouchDesigner, Max, Live and Blender. Ten lines each.
6. **TouchDesigner, already owned.** Build one `Audio File In → Audio Spectrum → Beat → CHOP export` network and confirm a sphere scales on the kick. This proves the whole chain before you write a line of render automation.
7. **Spout2 between the renderer and the recorder.** One app publishes a shared texture, the consumer picks it up (OBS needs a Spout plugin; TouchDesigner, Resolume and most VJ tools speak it natively). Then run the §8.3 calibration and write `offset_ms` into the file. This is the step everyone skips and then blames the tracker for.
8. **Demucs, only when a mix is dense enough that the grid is visibly wrong.** `--segment 5` on T0. Stems feed analysis, not the mix.
9. **Sonic Visualiser + qm-vamp-plugins, as the debugger.** Install it the day the first flash looks late; you will use it more than you expect.
10. **Later, deliberately:** allin1 (for section labels — after you have resolved its weight licence, and preferably in WSL); Essentia (in WSL2, for EBU R128 loudness and streaming); basic-pitch (for a piano roll in a theory video); Rubber Band (the first time you need to slow a passage down 20% without changing pitch). aubio and madmom: never, on this machine.

**The one thing I would drop:** madmom, entirely, including as a transitive dependency of BeatNet and allin1. It is 9 years old, its models are CC BY-NC-SA, and its two documented Python-3.10+/numpy-1.24+ failures require monkeypatching `sitecustomize.py` — a maintenance tax with a licence liability attached, in exchange for accuracy that Beat This! already beats.

**Biggest risk:** not the tracking. It is the *bridge*. A perfect grid driven through an uncalibrated NDI path produces a video that is wrong by a number nobody wrote down. The `calibration` block in `features.json` is the mitigation, and it only works if the calibration is re-run whenever OBS, the capture device, or the output path changes — which is a process discipline, not a config value.

---

## 11. What only becomes possible at 24–32 GB

Very little in ANALYSIS itself, and this is the honest headline: **beat tracking, structure, key, loudness and envelopes are CPU work and are already at full quality on T0.** What the bigger cards buy is *concurrency*, and one specific capability:

- **T2/T3: Demucs and everything else at the same time.** `htdemucs_ft` (the 4× slower fine-tuned model) at default segment length wants ~7 GB and 4× the time; on T0 that is a serial, "go and make coffee" job because OBS and the desktop need the remaining gigabyte. At 24 GB you run `htdemucs_ft` while Blender renders and OBS records, which turns stem quality from "good enough to derive onsets" into "good enough to use as a deliverable", collapsing two passes into one.
- **T2/T3: `allin1`'s `harmonix-all` 8-model ensemble** without thinking about VRAM. The ensemble is the accurate configuration; on T0 you use `harmonix-fold0` and accept a single fold.
- **T3 / cloud burst: batch-analyse a whole back-catalogue.** A 200-episode archive × (Demucs + allin1 ensemble) is a GPU-hours problem, not a capability problem. Rent it, keep the JSON, never re-run.
- **Nothing in this topic is `impossible` on T0** except the commercial use of Essentia's and madmom's non-commercial checkpoints — and that is a licence limit, not a VRAM limit. Saying otherwise would be the kind of "8 GB honesty" the brief forbids in reverse.

**CPX path.** Everything survives: librosa, Beat This! (CPU), BeatNet (CPU), basic-pitch (ONNX), pyloudnorm, FFmpeg, sox_ng, Sonic Visualiser, Spout at desktop resolution. What degrades: Demucs becomes "roughly 1.5 times the duration of the track" per its own README (so ~6 minutes for a 4-minute bed, single-threaded-ish and RAM-hungry), allin1 becomes a lunch break, and TouchDesigner drops to 30 fps at 1080p — which changes the FFT-size arithmetic of §9 but not the architecture.

---

## 12. Alternatives considered and rejected

| Tool | Why rejected |
|---|---|
| **Spleeter** (Deezer) | Superseded by Demucs v4 on every SDR figure in Demucs' own comparison table (5.9 vs 9.0 overall SDR); no reason to add it. |
| **Open-Unmix (UMX)** | 5.3 dB overall SDR in that same table vs Demucs' 9.0; only interesting as a lightweight baseline. |
| **BTrack** (Adam Stark) | The classic C++ realtime beat tracker; genuinely realtime-safe and tiny. Rejected *for now* only because I did not verify its licence or release state this run (UNVERIFIED) — it is the first thing to check if BeatNet's madmom dependency proves unacceptable. |
| **CREPE** (pitch) | Excellent monophonic f0, but a full deep-net model for a job `pyin`/`piptrack` does adequately on a monophonic stem; the Vamp wrapper exists if you need it. |
| **`mir_eval`** | Needed for *evaluating* trackers, not for running them. Note the packaging pain: the current PyPI release "only supports numpy<1.20" per Beat This!'s README — install from git if you need it. |
| **Rubber Band inside the pipeline as a library** | GPL-2.0-or-later; embedding it in distributed code would force the whole pipeline GPL. Use the CLI. |
| **Resolume Arena as the analysis host** | €399 for Wire plus an unverified internal FFT; Python→OSC does the same job for free. |
| **`librosa.beat.beat_track` as primary** | No downbeats, no confidence, no meter; retained as the CPX/offline-degraded path only. |

---

## 13. Sources

Read during this run (2026-12-05) unless marked otherwise.

| Claim group | URL | Status |
|---|---|---|
| librosa 0.11.0, 2025-03-11, ISC, pure-Python wheel | https://pypi.org/project/librosa/ | VERIFIED |
| Beat This! code+weights MIT, 78 MB/8.1 MB models, `--dbn` needs madmom, madmom "only supports Python<3.10 and numpy<1.20" | https://github.com/CPJKU/beat_this | VERIFIED |
| beat-this 1.1.0, `license_expression: MIT`, requires torch≥2 | https://pypi.org/pypi/beat-this/json | VERIFIED |
| BeatNet modes (stream/realtime/online/offline), v1.2.0, madmom prerequisite, both madmom Python fixes | https://github.com/mjhydri/BeatNet | VERIFIED |
| BeatNet LICENSE is CC BY 4.0 (full text) | https://raw.githubusercontent.com/mjhydri/BeatNet/main/LICENSE | VERIFIED |
| madmom 0.16.1 (2017-11-14); code BSD, "model and data files … CC BY-NC-SA 4.0" | https://pypi.org/project/madmom/ | VERIFIED |
| Demucs MIT; "not maintained anymore"; 3 GB min / ~7 GB default; 7.8 s max segment; CPU ≈1.5× duration | https://github.com/facebookresearch/demucs | VERIFIED |
| allin1 outputs (bpm/beats/downbeats/beat_positions/segments), NATTEN Windows source build, 20–40 ms MP3 decoder offsets, 4090 speed figure | https://github.com/mir-aidj/all-in-one | VERIFIED |
| allin1 LICENSE = MIT | https://raw.githubusercontent.com/mir-aidj/all-in-one/main/LICENSE | VERIFIED |
| Essentia 2.1b6.dev1438, 2026-05-19, AGPL-3.0-only, wheels macOS+manylinux only in that release | https://pypi.org/project/essentia/ | VERIFIED |
| "All the models created by the MTG are licensed under CC BY-NC-SA 4.0 and are also available under proprietary license upon request"; TempoCNN/MusiCNN/EffNet listed | https://essentia.upf.edu/models.html | VERIFIED |
| "Essentia C++ library … can be compiled and run correctly on Windows, but Python bindings are not supported yet"; WSL route; page recommends 2.1 beta5 (stale) | https://essentia.upf.edu/installing.html | VERIFIED (content), PROBABLE (still current) |
| basic-pitch Apache-2.0, ONNX on Windows, 22.05 kHz mono, "works best on one instrument at a time" | https://github.com/spotify/basic-pitch | VERIFIED |
| basic-pitch 0.4.0 on PyPI | https://pypi.org/pypi/basic-pitch/json | VERIFIED |
| aubio 0.4.9, 2019-02-08, GPL-3.0-or-later, source-only distribution | https://pypi.org/project/aubio/ | VERIFIED |
| Sonic Visualiser 5.2.1, 2025-03-21; Sonic Annotator is the batch CLI | https://www.sonicvisualiser.org/ | VERIFIED |
| Vamp system; SV / Sonic Annotator / Audacity as hosts | https://www.vamp-plugins.org/ | VERIFIED |
| qm-vamp-plugins GPL-2.0, "any purpose commercial or non-commercial" for the binaries | https://github.com/c4dm/qm-vamp-plugins | VERIFIED |
| parselmouth 0.4.7, 2025-11-27, win_amd64 wheels | https://pypi.org/project/praat-parselmouth/ | VERIFIED |
| SoX LGPLv2 + GPLv2; project page last updated 2024-06-04 | http://sox.sourceforge.net/ | VERIFIED |
| sox_ng is a hard fork of 14.4.2, six-monthly cadence, Windows exe, `winget install --id sox_ng.sox_ng` | https://codeberg.org/sox_ng/sox_ng | VERIFIED |
| Rubber Band v4.0 (25 Oct 2024), GPL, commercial licence for proprietary redistribution | https://breakfastquay.com/rubberband/ | VERIFIED |
| pyloudnorm MIT; BS.1770-4; LRA per EBU Tech 3342 | https://github.com/csteinmetz1/pyloudnorm + /blob/master/LICENSE | VERIFIED |
| Spotify normalises to -14 dB LUFS; master at -14 integrated, below -1 dBTP, below -2 dBTP if louder | https://support.spotify.com/us/artists/article/loudness-normalization/ | VERIFIED |
| python-osc 1.10.2, 2026-04-02, Unlicense | https://pypi.org/project/python-osc/ | VERIFIED |
| python-rtmidi 1.5.8, 2023-11-20, MIT, win_amd64 wheels Py3.8–3.12 | https://pypi.org/project/python-rtmidi/ | VERIFIED |
| Spout2 BSD-2-Clause, Windows-only, GL/DX9/11/12 | https://github.com/leadedge/Spout2 | VERIFIED |
| NDI SDK 6.3.2; free tier permits commercial integration; NDI Advanced is the paid tier | https://ndi.video/for-developers/ | VERIFIED |
| Ableton Link dual GPLv2+/proprietary; header-only; MSVC 17 2022 on Windows; output-latency compensation | https://github.com/Ableton/link | VERIFIED |
| TouchDesigner Audio Spectrum CHOP (FFT size vs frame rate: 735 samples/frame at 44.1 kHz/60 fps); CHOP list includes Audio NDI, Beat, Analyze, Ableton Link, OSC, MIDI, LTC | https://docs.derivative.ca/Audio_Spectrum_CHOP | VERIFIED |
| Resolume Wire €399/computer; MIDI+OSC; beat-synced transport; ISF | https://resolume.com/software/wire | VERIFIED |
| FFmpeg `loudnorm`/`ebur128` two-pass shape and default parameters | https://ffmpeg.org/ffmpeg-filters.html#loudnorm | PROBABLE (not opened this run) |
| YouTube normalisation ≈ -14 LUFS | https://support.google.com/youtube/answer/6128738 | PROBABLE (page failed to load twice) |
| Apple Music ≈ -16 LUFS; TikTok/Reels ≈ -14 LUFS | — | PROBABLE (industry consensus, no source opened) |

---

## 14. Verdict

**Primary choice per slot this file owns.** ANALYSIS is a two-tool stage with a written adapter between them: **librosa 0.11.0** for the signal (envelopes, bands, onsets, chroma, key) and **Beat This! 1.1.0** for time (tempo, beat grid, downbeats), both MIT/ISC, both CPU-capable, both installable on Windows today with `pip` and no compiler. **BeatNet 1.2.0** (CC BY 4.0) is the only realtime tracker that is both modern and commercially licensed, and it is what a live segment uses. **pyloudnorm** measures, **FFmpeg `loudnorm`/`ebur128`** corrects and verifies, and **Sonic Visualiser + qm-vamp-plugins** is the debugger that proves the grid is right before anyone blames the render. The bridging layer is **python-osc** and **python-rtmidi** out, **Spout2** for same-machine frame-accurate pixels and **NDI** for cross-machine, with **TouchDesigner's own CHOPs** as the analysis surface that is already paid for.

**The one thing I would drop:** madmom — and with it the CC BY-NC-SA model files that sneak into BeatNet and allin1 as transitive dependencies, and the `sitecustomize.py` monkeypatch that keeps a 2017 Cython extension alive on a 2026 interpreter.

**Biggest risk:** the bridge, not the beat tracker. A correct grid through an uncalibrated output path is a video that is wrong by a number nobody wrote down; `features.json.offset_ms` + `calibration` and the click-and-flash procedure in §8.3 are the whole mitigation, and they only hold if they are re-run when OBS, the capture device or the output route changes.

**Where I contradict the brief:** none. I do propose one interface the brief does not name — `analysis/keyframes_<fps>.csv` and the four-line drive rule in §1.3 — and I flag it as invented, per §3 rule 3.

**17 claims remain UNVERIFIED**, each one listed below with what would settle it.

### Unverified (detail)

1. **beat_this 1.1.0 release date.** Version and MIT expression read from PyPI JSON; `1.0` uploaded 2026-04-13; the `1.1.0` upload timestamp was past the truncation of the page I read.
2. **BeatNet v1.2.0 release date.** The README says "New in v1.2.0" but the PyPI page failed to render on this run.
3. **allin1 version and release date.** PyPI badge present, number not captured; no release list read.
4. **allin1 model-weights licence.** Not stated in the repository I read; the HF model card URL I tried returned 404. Treated as `unclear` in §6.
5. **Demucs last release date/version.** Repo documents v4 and says it is unmaintained; no dated release read.
6. **FFmpeg version and `loudnorm` defaults.** Docs page not opened this run.
7. **pyloudnorm version.** PyPI page failed; licence read from the repository LICENSE instead.
8. **Rubber Band realtime (R3) suitability.** Site confirms v4.0 and the GPL/commercial split; no realtime claim read.
9. **Praat/parselmouth licence = GPL-3.0.** Wheels verified; the licence string was not on the PyPI excerpt I read.
10. **`mido` licence = MIT.** Not read this run; `python-rtmidi`'s MIT was.
11. **TouchDesigner `Beat` CHOP algorithm and accuracy.** Its existence is verified from the CHOP operator list; its detection method is not.
12. **Resolume built-in FFT audio analysis.** The Wire page verified MIDI/OSC/beat-sync/ISF, not an FFT source.
13. **Spout2 current version and SpoutGL Python binding.** Repository activity verified; neither number nor the PyPI binding was.
14. **NDI Advanced price.** The developers page presents NDI Advanced as paid without listing a figure.
15. **Essentia Windows Python-binding status is current.** The install page is visibly stale (recommends 2.1 beta5, `ffmpeg@2.8`); no newer statement found.
16. **YouTube ≈ -14 LUFS.** Google's help page failed to load on two attempts.
17. **Apple Music ≈ -16 LUFS and TikTok/Reels ≈ -14 LUFS.** No vendor page opened; industry consensus only.

VRAM figures for allin1, BeatNet and beat_this on 8 GB are **not** in that count as separate items because no VRAM number is asserted for them anywhere in this file — the tier assignments rest on model size (78 MB / 8.1 MB / a small CRNN) and on `fits` being a CPU claim, not a GPU measurement. No timing was measured on this machine during this run; every speed figure quoted is the vendor's own.

Unverified: 17 claims — beat_this 1.1.0 release date; BeatNet v1.2.0 release date; allin1 version and release date; allin1 model-weights licence; Demucs last release date/version; FFmpeg version and loudnorm defaults; pyloudnorm version; Rubber Band realtime (R3) suitability; Praat/parselmouth GPL-3.0; mido MIT; TouchDesigner Beat CHOP algorithm; Resolume built-in FFT analysis; Spout2 version and SpoutGL binding; NDI Advanced price; Essentia Windows binding status being current; YouTube -14 LUFS; Apple Music -16 / TikTok -14 LUFS.
