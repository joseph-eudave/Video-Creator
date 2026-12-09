# Delivery specs

Confidence is marked per row. `VERIFIED` was read on the platform's own page during this build; `CONSENSUS` is industry practice that nobody re-read; treat those as defaults to confirm, not as gospel.

## 1. Video

| Platform | Aspect | Resolution | FPS | Codec | Bitrate (SDR) | Confidence |
|---|---|---|---|---|---|---|
| YouTube 16:9 | 16:9 | 1920×1080 / 3840×2160 | 24–60 | H.264 High | 1080p 8–12 Mbps, 4K 35–45 Mbps | VERIFIED |
| YouTube 4K | 16:9 | 3840×2160 | 24–60 | H.265 acceptable | 35–45 Mbps | VERIFIED |
| Shorts | 9:16 | 1080×1920 | 30–60 | H.264 | 10–12 Mbps | CONSENSUS |
| TikTok | 9:16 | 1080×1920 | 30 | H.264 | 8–12 Mbps | CONSENSUS |
| Reels | 9:16 | 1080×1920 | 30 | H.264 | 8–10 Mbps | CONSENSUS |
| LinkedIn | 1:1 / 16:9 | 1080×1080 / 1920×1080 | 30 | H.264 | 10 Mbps | CONSENSUS |
| X | 16:9 | 1280×720 / 1920×1080 | 30–60 | H.264 | 6–10 Mbps | CONSENSUS |

Rules that survive every platform: H.264 High profile, yuv420p, closed GOP 2 s, `-movflags +faststart`, audio AAC-LC 48 kHz stereo at 384 kbps (YouTube accepts 48 kHz; sample-rate mismatch is the most common silent rejection).

**Encode ladder on this machine (measured):** `h264_nvenc` p5 at 5.3× realtime 4K versus `x264 veryfast` at 0.5× — 4K without NVENC is a 10× tax. `hevc_nvenc` p5 measured 4.7×. There is no AV1 encoder on Ampere; use AV1 only on Ada/Blackwell or CPU (slow).

## 2. Audio

| Target | Integrated | True peak |
|---|---|---|
| YouTube | −14 LUFS | ≤ −1 dBTP |
| TikTok / Reels / Shorts | −14 LUFS | ≤ −1 dBTP |
| Apple / podcast | −16 LUFS | ≤ −1 dBTP |

YouTube normalises loud uploads down, so louder is not better — it is just quieter and flatter. Two-pass `loudnorm` with `print_format=json`, then verify with `ebur128=peak=true`. Dialogue sits 6–9 LU above the music bed.

## 3. Captions

| Format | Use |
|---|---|
| SRT | Universal fallback, platform upload |
| VTT | Web players, chapter-aware styling |
| ASS | Burn-in with typography control, karaoke effects |

Burned captions for Shorts/Reels (most views are silent), sidecar for YouTube long form (searchable, translatable). Safe area: keep burned text inside the middle 80% vertically on 9:16 — platform UI eats the bottom 15% and the top 10%.

## 4. Thumbnails and chapters

- Thumbnail 1280×720, ≤2 MB, one idea, one face or one waveform, text ≥ 90 px tall at that size.
- Chapters: first at 00:00, minimum three, each ≥10 s, titles from `markers.json` step labels so the tutorial's steps and the video's chapters are the same list.
- Description: objectives, chapters, credits from `provenance.json`, one line of gear/software used.

## 5. Per-platform transform from one master

```
master (ProRes 4444 or high-bitrate H.264, 16:9)
 ├─ youtube:  scale 1920:1080 → H.264 12M → AAC 384k → +srt +chapters
 ├─ shorts:   crop/reframe 9:16 → 1080×1920 → burn ASS → 10M
 ├─ tiktok:   same 9:16 → 10M → burn ASS (no sidecar support)
 └─ reels:    same 9:16 → 8M  → burn ASS
```

**Smart reframe, not centre crop.** Resolve's smart reframe or a subject-tracking crop; a centre crop of a 16:9 screen recording cuts off the very panel being taught.

## 6. Delivery manifest

```json
{"version":"1.0","source":"mix/master.wav","outputs":[
 {"platform":"youtube","path":"deliver/yt-16x9.mp4","w":1920,"h":1080,"fps":30,
  "v_bitrate":"12M","audio":"aac 48k 384k","lufs":-14.0,"tp_dbfs":-1.2,
  "captions":"deliver/yt.en.srt","chapters":"deliver/yt.chapters.txt"}]}
```

Delivery fails (exit 4) if any output is outside its row: wrong resolution, wrong loudness, missing captions where the platform requires a burn, or a true peak above −1 dBTP.

## 7. Archive

Every deliver run writes `archive/index.json`: content hashes, the licence records of every input, the seed of every render, and the tool versions. Re-running `licence check` against the archive is what catches a licence that changed after publication — the one failure you cannot fix by re-uploading.
