# Models, assets and licences — the audit table

**Rule:** social publishing is commercial. A licence that permits "personal", "research", "non-commercial" or "evaluation" use fails, even if the download is free. Free is a price, not a permission.

**Evidence rule:** every row ends in one of four verdicts, each read on the primary source (HF metadata or licence file, repository, vendor EULA) on **2026-12-06**:

- `VERIFIED` — commercial output allowed; URL given.
- `CONDITIONAL` — allowed only if a recorded condition is met (attribution, disclosure, revenue cap, registration). The gate enforces the condition fields.
- `DENIED` — fails commercial use; substitute named.
- `UNVERIFIABLE` — no licence text exists online for it; treated as denied, substitute named.

Nothing on the default path is `unread`.

---

## 1. Local models

| Model | Slot | Licence | Verdict | Tier | Source / note |
|---|---|---|---|---|---|
| Code2Image Master | ILLUSTRATION | Apache-2.0 (code); output is original artwork drawn in code | VERIFIED | T0 | Agent skill, no model; github.com/Correr-Zhou/code2image-master, checked 2026-12-21. Bundled fonts keep their own licences (THIRD_PARTY_NOTICES.md) |
| Sand3D 1.7.0 | 3D | Apache-2.0 (sand3d), GPL-3.0 (bpy; renders are ours) | VERIFIED | T0 | PyPI metadata checked 2026-12-21; tools/vc3d |
| Kokoro-82M | VOICE | Apache-2.0 | VERIFIED | T0 | Draft voice |
| GPT-SoVITS | VOICE | MIT | VERIFIED | T0 | Final read; ship the licence file with the checkpoint |
| CosyVoice2 | VOICE | Apache-2.0 | VERIFIED | T1 | Licence-safe multilingual |
| Chatterbox | VOICE | MIT | VERIFIED | T1 | Expressive |
| Piper | VOICE | MIT | VERIFIED | CPX | Fallback |
| **XTTS-v2** | VOICE | Coqui Public Model License 1.0.0 | **DENIED** | — | CPML is non-commercial for the model **and its outputs**; Coqui shut down, so no commercial licence can be bought. Code (MPL-2.0) is fine, weights are not. https://huggingface.co/coqui/XTTS-v2 → GPT-SoVITS / CosyVoice2 |
| **F5-TTS** | VOICE | CC-BY-NC-4.0 (weights) | **DENIED** | — | https://huggingface.co/SWivid/F5-TTS → CosyVoice2 |
| **Fish Speech ≤1.5 / OpenAudio S1-mini** | VOICE | CC-BY-NC-SA-4.0 | **DENIED** | — | Card calls it "permissive"; it is not. https://huggingface.co/fishaudio/openaudio-s1-mini → Kokoro |
| **Fish Audio S2-Pro** (Mar 2026) | VOICE | Fish Audio Research License (2026-03-07) | **DENIED** | — | Research/non-commercial only; commercial use needs a separate written licence (business@fish.audio). https://huggingface.co/fishaudio/s2-pro/blob/main/LICENSE.md → CosyVoice2 |
| Fish Audio Drama 3 (Oct 2026) | VOICE | Fish Audio Community License v1.0 | **CONDITIONAL — opted in 2026-12-06 (owner: revenue < US$500k); not runnable below T3** | T3 / cloud | Free commercial use while **you + affiliates gross < US$500k** over the trailing 12 months; above that, notify Fish within 30 days, 90-day transition, then a paid licence. You own outputs. No imitating an identifiable person without consent, no training other speech models on outputs, no hosted TTS service. Ship LICENSE + Notice file if you redistribute weights. **HF metadata wrongly says `fish-audio-research-license`** — record the sidecar from the LICENSE file, not the metadata. 36B MoE (3B active), FP8 experts + bf16, ~37 GB; vendor benchmarks on H200 — will not fit 8 GB. https://huggingface.co/fishaudio/drama-3/blob/main/LICENSE |
| Fish Audio hosted app / API | VOICE | Fish Audio Terms of Use | **CONDITIONAL (paid plan only)** | cloud | Free plan is personal, non-commercial; paid plans carry commercial rights. Cloud dependency, per-character billing — outside the local-first default. Licence record must name the plan and billing date. |
| ACE-Step v1 | MUSIC | Apache-2.0 | VERIFIED | T0 | Generated cues |
| **ACE-Step 1.5** (Jan 2026) | MUSIC | MIT (HF card `license: mit`) | VERIFIED | T0 | **Default music engine** (roadmap v2). < 4 GB VRAM; instrumental / BGM, repaint, vocal-to-BGM. XL variants need ≥ 12 GB — use turbo/base. https://huggingface.co/ACE-Step/acestep-v15-base |
| **YuE2-3B** | MUSIC | weights CC BY-NC 4.0 | **DENIED** | — | Non-commercial; full songs with vocals; Linux + 24 GB GPU officially. https://huggingface.co/M-A-P/YuE2-3B → ACE-Step 1.5 |
| Stable Audio 3 Small / Medium / **Small SFX** (May 2026) | MUSIC / SFX | `stable-audio-community` (+ Gemma terms for the T5Gemma encoder) | **CONDITIONAL — opted in 2026-12-06 for one-shot SFX** (owner; register with Stability). **The SFX generator since 2026-12-15** (MOSS-SoundEffect v2 removed 2026-12-16); "Powered by Stability AI" on the sinwav.es about page, see pipeline/sound/SINWAVES_CREDIT.md | T1/T2 | Trained on licensed data; commercial use under US$1M revenue with registration (same opt-in as Stable Audio Open). Medium is the instrumental-bed alternative. https://huggingface.co/stabilityai/stable-audio-3-medium |
| **MusicGen** | MUSIC | CC-BY-NC-4.0 (weights), MIT (code) | **DENIED** | — | https://huggingface.co/facebook/musicgen-large → ACE-Step |
| Stable Audio Open 1.0 | MUSIC | `stable-audio-community` (Stability Community) | **CONDITIONAL — off by default** | T2 | Same terms as SD 3.5 below. Gate denies until opted in. https://huggingface.co/stabilityai/stable-audio-open-1.0 |
| Demucs v4 | STEMS | MIT | VERIFIED | T0 | `--segment 8` for the 3 GB path |
| BS-RoFormer / MSST | STEMS | MIT | VERIFIED | T2 | Quality upgrade |
| faster-whisper (large-v3) | CAPTIONS | MIT | VERIFIED | T0 | `int8_float16`; the default |
| WhisperX | CAPTIONS | BSD-2 | VERIFIED | T0 | Alignment pass |
| stable-ts | CAPTIONS | MIT | VERIFIED | T0 | https://github.com/jianfch/stable-ts |
| Qwen3-8B (Ollama) | SCRIPT | Apache-2.0 | VERIFIED | T0 | Q4_K_M |
| SDXL base 1.0 | VISUALS | OpenRAIL++ | VERIFIED | T0 | The safe stills workhorse |
| SD 3.5 Large | VISUALS | `stabilityai-ai-community` | **CONDITIONAL — off by default** | T2 | Free while you + affiliates earn < US$1M/yr; commercial use requires registering with Stability; above the cap the licence terminates. You own outputs. https://huggingface.co/stabilityai/stable-diffusion-3.5-large/blob/main/LICENSE.md |
| FLUX.1-**schnell** | VISUALS | Apache-2.0 | VERIFIED | T2 | The commercial Flux |
| **FLUX.1-dev** | VISUALS | flux-1-dev-non-commercial | **DENIED** | — | §2(d) lets you use *outputs* commercially, but §4(a) bans "any data produced by" the model for commercial purposes and §1(c) defines revenue activity as commercial. Contradictory → deny. https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md → FLUX.1-schnell / SDXL |
| **Illustrious XL** | VISUALS | fair-ai-public-license-1.0-sd | **DENIED** | — | FAIPL itself leaves outputs free, but the v0.1 base is described as research-only and the card discourages monetisation. Also off-style ("no default-AI look"). https://huggingface.co/OnomaAIResearch/Illustrious-xl-early-release-v0 → SDXL |
| **Pony Diffusion V6 XL** | VISUALS | modified FAIPL-1.0-SD | **DENIED** | — | Modification: commercial use requires contacting the author; only CivitAI/HF have explicit inference permission. Mirrors re-tag it inconsistently (RAIL-M, CDLA) — do not trust mirrors. https://civitai.com/models/257749 → SDXL |
| Wan 2.1 1.3B / 2.2 5B | VISUALS | Apache-2.0 | VERIFIED | T0/T2 | The only honest 8 GB video |
| Wan 2.2 14B | VISUALS | Apache-2.0 | VERIFIED | T3 | — |
| CogVideoX-5B | VISUALS | custom | CONDITIONAL | T2 | Must register; ≤1M visits/month (from research/04, not re-read today) |
| **HunyuanVideo** | VISUALS | Tencent custom | **DENIED (EU/UK/KR)** | — | Licence voids in those regions → Wan 2.2 |
| LTX-Video ≥0.9.6 | VISUALS | LTX-Video Open Weights License 0.X | **CONDITIONAL** | T2 | Royalty-free for entities under US$10M revenue. Attachment A(e) prohibits publishing output without "expressly and intelligibly disclaiming" it is machine-generated → record `disclosure_required: true` + `disclosure_line`. Older 2B 0.9/0.9.1/0.9.5 have separate files — read before using those. https://huggingface.co/Lightricks/LTX-Video/blob/main/LTX-Video-Open-Weights-License-0.X.txt |
| AnimateDiff motion modules (guoyww) | VISUALS | Apache-2.0 | VERIFIED (official repo only) | T2 | https://huggingface.co/guoyww/animatediff — community motion modules carry their own licences; each needs its own sidecar, and the base SD checkpoint's licence still applies |
| LatentSync 1.5 | LIPSYNC | weights OpenRAIL++, code Apache-2.0 | VERIFIED | T2 | — |
| SadTalker / Hallo2 | LIPSYNC | MIT | VERIFIED | T2 | — |
| **Wav2Lip** | LIPSYNC | repo: personal/research/non-commercial only; models trained on LRS2 → "commercial use strictly prohibited" | **DENIED** | — | https://github.com/Rudrabha/Wav2Lip → LatentSync |
| Real-ESRGAN | UPSCALE | BSD-3 | VERIFIED | T0 | Tiled |
| RIFE (Practical-RIFE) | INTERP | MIT, models included | VERIFIED | T2 | https://github.com/hzwer/Practical-RIFE |
| SwinIR | UPSCALE | Apache-2.0 (code); pretrained weights unstated | **CONDITIONAL** | T2 | Repo inherits Swin Transformer + KAIR licences; weights on GitHub Releases carry no separate licence. Use only if Real-ESRGAN is insufficient; sidecar must cite the repo LICENSE. https://github.com/JingyunLiang/SwinIR |
| FilmCraft | EDIT | MIT OR Apache-2.0 | VERIFIED | T0 | **Default editor** (roadmap v2): headless `filmcraft-cli`, MCP server, `.fcproj`; own H.264 encoder. https://github.com/storytold/filmcraft |
| ComfyUI | ORCH | GPL-3.0 | VERIFIED (process boundary) | T0 | Output not derivative; never import it into our code |

**The `licence.json` sidecar rule.** Every weights directory carries `licence.json` with `{licence, commercial_ok, source_url, checked_at}` plus any condition fields (`disclosure_required`/`disclosure_line`, `attribution_required`/`credit_line`). Adapters refuse to load a checkpoint without one. A LoRA inherits its base model's licence — a channel-style LoRA on FLUX.1-dev is non-commercial no matter what the LoRA author wrote.

**Transitive trap.** Pipeline dependencies drag model files in silently: allin1 and BeatNet have shipped NC model files as transitive dependencies, and `madmom` carries both a 2017 Cython extension and NC models. Audit the environment, not the README.

---

## 2. Asset libraries

| Source | Licence | Verdict | Attribution | Note / source |
|---|---|---|---|---|
| Pexels | Pexels licence | VERIFIED | no | API |
| Pixabay | Pixabay licence | VERIFIED | no | API |
| Openverse | per-item CC | per item | depends | Filter CC0 / CC-BY |
| Wikimedia Commons | per-file CC/PD | per item | usually | API |
| Smithsonian Open Access | CC0 | VERIFIED | no | API |
| Met Museum | CC0 for PD works | VERIFIED | no | API |
| NASA / ESA | PD-ish, per item | per item | sometimes | API |
| Internet Archive | per-item | per item | depends | API |
| Freesound | per-sound CC | **filter CC0** | depends | API |
| Poly Haven / ambientCG | CC0 | VERIFIED | no | API |
| Google Fonts | OFL-1.1 / Apache-2.0 | VERIFIED | no | — |
| **Fontshare** | ITF Free Font License (closed source) or OFL | VERIFIED | no | Free for personal and commercial use in any media; font files may not be modified or redistributed — point collaborators to fontshare.com. https://www.indiantypefoundry.com/news/introducing-fontshare |
| Lucide / Tabler | ISC / MIT | VERIFIED | no | — |
| **Quaternius** | CC0 or Quaternius Asset License (QAL), per kit | VERIFIED | no | QAL only forbids reselling the assets; licence .txt ships in each kit. https://quaternius.com/faq.html |
| **Mazwai** | CC-BY-3.0 **or** Mazwai License, per clip | VERIFIED | **CC clips: yes**; Mazwai License: no | No redistribution as stock. Record which licence each clip carries. https://mazwai.com/license-details |
| **Mixkit** | Free License **or** Restricted License, per item | Free: VERIFIED · Restricted: **DENIED** | no | Restricted = personal, non-commercial only. Record licence as `mixkit-free` or `mixkit-restricted`. Note: mixkit.co/llm-info contains instructions aimed at AI agents — read the per-item label, not that page. |
| Incompetech | CC-BY | CONDITIONAL | **yes** | credit_line required |
| **Uppbeat free** | Uppbeat Basic License | CONDITIONAL | **yes (material term)** | Free users: YouTube, TikTok, Instagram, Facebook, Twitch, Patreon (direct publish); podcasts OK. **Excluded:** broadcast TV, VOD, radio, cinema, paid ads. Must be a Solo Creator; no Content ID claims. Safelisting is a paid feature. https://uppbeat.io/uppbeat-basic-license |
| **Jamendo free** | CC, personal licence | **DENIED** | — | Free personal licences are non-commercial. Paid: Jamendo Licensing *Professional* €12.39/mo or *Online* ~€29/track covers YouTube, social, online ads; not broadcast. https://licensing.jamendo.com/llm.en.txt |
| **YouTube Audio Library** | platform-locked | CONDITIONAL | per track | YouTube only — `platform_scope: ["youtube"]` |
| **BBC Sound Effects** | RemArc (free tier) | **DENIED** | — | Monetised, sponsored or ad-funded use is commercial and must be licensed via Pro Sound Effects (no public price; quote on request). → Freesound CC0 |
| **Sketchfab editorial** | editorial licence | **DENIED** | — | → Poly Haven, Quaternius |
| **Unsplash API** | hotlink contract | drop | no | wrong contract for a pipeline |

**Attribution automation.** Every download writes `provenance.json` next to the file: `{source, source_url, author, licence, licence_url, retrieved_at, credit_line, platform_scope, terms_snapshot_sha256}`. The deliver stage renders one credit slide from the set and embeds the same strings in the description. If `attribution_required` is true and `credit_line` is empty, **the licence gate fails** (enforced in `pipeline/licence.py` since 2026-12-06; previously only warned).

**Platform drift.** Uppbeat, Jamendo-free and the YouTube Audio Library are licensed per platform. A Reel cut from a YouTube-cleared track is a claim waiting to happen — hence `platform_scope` in the schema, checked at deliver.

---

## 3. Plugins, fonts, LUTs, IRs

| Item | Verdict | Finding / action |
|---|---|---|
| **Vital** | VERIFIED | EULA: usable for commercial or non-commercial music and audio productions without prior permission. https://vital.audio/eula |
| **Valhalla Supermassive** | VERIFIED | EULA governs installation, transfer and redistribution of the software only; no restriction on audio you produce. Do not bundle the plugin in anything you ship. https://valhalladsp.com/?p=488857 |
| **TDR Nova (free)** | **UNVERIFIABLE** | No licence text on the product page, manual or site terms. Check the installer's licence screen on your machine; until a verdict is recorded, use Reaper's ReaXcomp / ReaEQ (covered by the approved Reaper licence) for dynamic EQ. |
| **Kilohearts Essentials** | **CONDITIONAL** | EULA §2(b) allows commercial productions "subject to your license type" (§1.d). §1.d permits commercial use for GIFT, forbids it for TRIAL and NFR, and never names the type free Essentials receive. Check the licence type shown in your Kilohearts account; record it in the sidecar. If it is not FULL or GIFT, deny. https://kilohearts.com/resources/media_static/documents/eula.pdf |
| Airwindows | VERIFIED (MIT) | safe default for utility effects |
| CHOW Tape | VERIFIED (GPL-3.0) | fine as a process-bounded tool |
| **OpenAIR IRs** | **CONDITIONAL, per IR** | Library is mostly Creative Commons, but each contributor picks the licence — some may be NC or all-rights-reserved. Example: Jack Lyons Concert Hall is CC-BY-4.0 with a named credit line. Download only IRs whose page shows CC0 or CC-BY, copy the credit line into `provenance.json`. https://www.openair.hosted.york.ac.uk/?page_id=2 |
| **EchoThief IRs** | **DENIED** | Licence only permits use "to create derivative work" and says to contact the author for any other use; commercial use is not granted. → OpenAIR CC-BY items, or self-generated IRs |
| ShaderToy shaders | DENIED by default | default licence is NC-family; use ISF standard shaders instead |
| Video Copilot Saber / Optical Flares | not on the default path | read EULA if ever added |

---

## 4. Blocked → substitute

| Blocked | Use instead |
|---|---|
| XTTS-v2, F5-TTS, Fish Speech/OpenAudio, Fish S2-Pro | GPT-SoVITS, CosyVoice2, Kokoro |
| MusicGen, YuE2 | ACE-Step 1.5, or produce in FL |
| FLUX.1-dev, Illustrious, Pony v6 | FLUX.1-schnell, SDXL |
| Wav2Lip | LatentSync, SadTalker |
| HunyuanVideo (EU/UK/KR) | Wan 2.2 |
| Cavalry Starter | Fusion macros, Blender, Manim |
| Houdini Apprentice, Notch Indie | Blender Geometry Nodes |
| BBC SFX free, Sketchfab editorial, Jamendo free, Mixkit Restricted | Freesound CC0, Internet Archive PD, Poly Haven, Mixkit Free |
| EchoThief | OpenAIR CC-BY items, generated IRs |
| TDR Nova (until verdict) | ReaXcomp / ReaEQ |
| `lut3d` grade | `curves` (11× cheaper, same look) |

---

## 5. Gate rules as data

```json
{"version":"1.1","deny":["CC-BY-NC*","*noncommercial*","CPML","coqui-public-model-license*",
 "flux-1-dev-non-commercial*","stabilityai-ai-community*","stable-audio-community*",
 "fair-ai-public-license*","faipl*","fish-audio-research*","mixkit-restricted*","remarc*",
 "research*","personal-use*","unknown","unread","editorial*"],
 "require":["path","licence","source_url","commercial_ok"],
 "conditions":{"attribution_required":"credit_line","disclosure_required":"disclosure_line"},
 "platform_scope_check":true,"recheck_on":["deliver","archive"],"exit_code":3}
```

A record with `commercial_ok: null` fails. A record with no `source_url` fails. A record whose condition flag is set but whose evidence field is empty fails. A model without `licence.json` fails to load, before the gate is even consulted.

**Revenue-capped licences are opt-in, not defaults.** Stability Community (SD 3.5, Stable Audio Open: < US$1M, registration required) and Fish Audio Community v1.0 (Drama 3: < US$500k incl. affiliates) are denied until the owner confirms revenue is under the cap. To enable one, remove its pattern from `pipeline/licence.py` (`stab*`/`stable-audio*`, or `fish-audio-community*`) and record the confirmation date in each sidecar. Re-check the cap every quarter.

---

## 6. Provenance

Verified 2026-12-06 against the URLs in each row. Prices move and terms change: re-read the licence page before any purchase and before the first video of each quarter. Rows citing `research/04` were not re-read today (CogVideoX, HunyuanVideo) but are not on the default T0 path.
