# Voice cleaners for Video-Creator TTS: Resemble Enhance vs UniPASE vs ClearerVoice vs Stream.FM

Checked Dec 16, 2026 from each project's own repo, model card and paper. Nothing here was run on a GPU yet:
the cloud machine has no GPU and cannot reach Hugging Face, Google Drive or ModelScope, so speed and
VRAM numbers come from the test kit in this folder once it runs on Firebat.

## Short version

| | UniPASE | ClearerVoice MossFormer2_SE_48K | Resemble Enhance (current pick) | Stream.FM |
|---|---|---|---|---|
| What it is | Universal speech enhancement: rebuilds the voice from WavLM features (denoise, dropouts, bandwidth) | Discriminative denoiser, 48 kHz | Denoiser + flow-matching enhancer, 44.1 kHz | Streaming flow-matching enhancer, real-time |
| Code licence | MIT | Apache-2.0 | MIT | AGPL-3.0 |
| Weights licence | Apache-2.0 (Hugging Face card) | Apache-2.0 (Hugging Face card) | MIT (Hugging Face card) | Not stated (Google Drive) |
| OK for a monetised channel | Yes | Yes | Yes | Unclear: weights unlicensed; training set EARS is, as far as I know, non-commercial |
| Output rate | Same as input, up to 48 kHz (PostNet) | 48 kHz | 44.1 kHz | 16 kHz only |
| Fit for 44.1 kHz Drama 3 voice | Good | Good | Good | Poor: cuts everything above 8 kHz |
| Windows | Easy: torch + 2 small files from espnet | Easy: pip package | Hard: pulls DeepSpeed (already working on Firebat) | Medium: needs C++ build tools; script requires CUDA |
| Weights download | Hugging Face, 4 files | Auto on first run (Hugging Face) | Auto | Google Drive folder |
| Size / VRAM / speed on 8 GB | Not published (kit measures) | Not published (kit measures) | Ran on Firebat Dec 14 | Built for 32 ms latency; offline speed not published |
| Risk | Generative: can change words or voice slightly (authors claim low hallucination) | Can leave a thin or "processed" top end on clean input | Generative enhancer step can colour the voice | Band-limited output; streaming design not needed here |

## Published numbers

Only ClearerVoice publishes a table that includes Resemble Enhance (VoiceBank+DEMAND, 48 kHz test set, from its README):

| Model | PESQ | DNSMOS OVRL | DNSMOS SIG | DNSMOS BAK | SI-SDR |
|---|---|---|---|---|---|
| MossFormer2_SE_48K | 3.15 | 3.15 | 3.41 | 4.10 | 19.36 |
| DeepFilterNet | 3.03 | 3.10 | n/a in table | n/a in table | n/a in table |
| Resemble Enhance | 2.84 | 3.12 | 3.42 | 3.99 | 12.42 |

Read with care: ClearerVoice made this table, and PESQ/SI-SDR punish generative models like Resemble Enhance
for small timing and phase changes that people don't hear. On how it sounds (OVRL, SIG) the two are level.

UniPASE (IEEE TASLP 2026, arXiv 2604.14606) reports results on its own and URGENT challenge test sets, not
against Resemble Enhance; it is the backbone of the system that placed first on objective scores in URGENT 2026.
Stream.FM's repo publishes no scores.

## Which to try first

1. UniPASE: commercial-safe, keeps the full band, easiest install, and it targets exactly "make this voice clean and full".
   Check the word-change and speaker-similarity columns, since it rebuilds the voice.
2. ClearerVoice MossFormer2_SE_48K: commercial-safe, fast, best published scores; the safest "does no harm" option.
3. Stream.FM: only as a curiosity. 16 kHz output and an unclear weights licence make it a poor fit.

## Sources

- UniPASE: https://github.com/xiaobin-rong/unipase (commit 857b60a), model card Xiaobin-Rong/unipase on Hugging Face, arXiv 2604.14606
- ClearerVoice-Studio: https://github.com/modelscope/ClearerVoice-Studio (commit 6b3774d), model card alibabasglab/MossFormer2_SE_48K
- Stream.FM: https://github.com/sp-uhh/streamfm (commit ab2700c), configs (sampling_rate 16000), LICENSE (AGPL-3.0)
- Resemble Enhance: https://github.com/resemble-ai/resemble-enhance (commit 8e97814), model card ResembleAI/resemble-enhance (licence: mit)

Note: the repo's research/04-local-models.md says Resemble Enhance weights were "widely reported non-commercial (unverified)".
The Hugging Face model card says MIT, so that note can be corrected when the repo is next updated.
