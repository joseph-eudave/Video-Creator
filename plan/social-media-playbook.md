# Social media playbook: reference for the pipeline

**Source of truth:** the Claude Doc "Social Media Playbook — Educational Video Factory"
https://claude.ai/artifact/5bHwPDtT5RMpBPZ261eEEp (researched 2026-12-06, with sources).
This file is the condensed, machine-facing version the pipeline and the agent read. When they disagree, the doc wins; update this file.

## Rules the pipeline must enforce

### Duration profiles per platform (formats.platform_profiles)
| Profile | Orientation | Length | Why |
|---|---|---|---|
| shorts | 9:16 | 40–90 s target, hard max 180 s | Shorts max 3 min; one complete idea |
| reels | 9:16 | 45–90 s target, hard max 180 s | Reels over 3 min are not recommended to non-followers |
| tiktok | 9:16 | 60–90 s, **hard min 60 s** | Creator Rewards only pays on videos of 1 min or more |
| youtube_long | 16:9 | 8–15 min | watch hours = the realistic YPP route from 2027-02-01 |

### Hook and structure (M2 + M3)
- First 1–2 s decide reach (viewed vs swiped away). Open mid-action on the key visual or the question. No title card, no logo intro.
- Key visual / payoff inside the first ~10 s.
- Burned-in captions on every vertical export (muted viewing).
- One complete idea per video; end on a frame that loops into the opening.
- The writer produces 3 hook variants; a scorer picks one.

### Anti-repetition (YouTube "generic or repetitive content" demonetises the whole channel)
- Variation axes chosen per video: hook style, layout preset, accent colour (within brand), pacing, music mood, transition set.
- No two consecutive uploads per account share the same combination; similarity check vs the last 20 uploads.
- Visible human input: per-series creator note, topic curation by the owner, owner-written lines.

### Accuracy (M2)
- Verification pass by a second model after scripting; unconfirmed claims are cut.
- Maths/science results computed (SymPy/NumPy) and shared with the Manim scene.
- 2–3 sources in every description. No AI "expert" personas.

### Disclosure and audience flags (M8)
- YouTube AI-use box (`containsSyntheticMedia`, 2026-12-21, `pipeline/publish/disclosure.py`): yes when the narrator is a clone of a real person's voice (Joseph's own included), a realistic AI picture or video insert is used, or AI music is the main focus; no for animation with a generated narrator. Postiz cannot set it: Joseph ticks it in Studio (`docs/channel/youtube-studio-steps.md`).
- A synthetic narrator never gives finance, health, legal or political advice (planning stops such topics).
- Instagram / TikTok: apply the AI label by default (realistic-sounding audio; IG cuts reach of undisclosed realistic AI since 2026-12-02).
- Every description carries the disclosure line ("Narration generated with a synthetic voice.").
- `selfDeclaredMadeForKids: false`; tone aimed at teens/adults. A kids line would need its own channel.
- YouTube auto-dubbing: OFF (native Spanish track is better).

### Distribution (EN + ES)
- YouTube: one channel, Spanish as a multi-language audio track (also on Shorts); export the ES audio stem separately.
- TikTok and Instagram: one account per language.

### Publishing (M8)
- YouTube Data API and TikTok Content Posting API force private uploads until the app passes an audit. Until then the pipeline outputs a **publish-ready package** per video × platform: mp4, cover, title, description, hashtags (2–3), captions .srt, flags json.
- Metadata: title, description (+sources, disclosure), tags, categoryId 27, defaultLanguage, defaultAudioLanguage, selfDeclaredMadeForKids, containsSyntheticMedia, playlist, publishAt.

### Analytics loop (M9)
- Daily per-video stats → local DB: viewed vs swiped, retention curve, AVD, % viewed, shares/saves/comments, traffic sources, search terms.
- Weekly summary fed to the brain: topic choice, hook style, length.

### Monetisation facts that drive priorities
- YPP until 2027-01-31: 1k subs + 4k h, or 10M Shorts views/90 d. From 2027-02-01: 8k h or 20M Shorts views; Shorts revenue needs a rolling 10M views/90 d.
- TikTok Creator Rewards: 18+, 10k followers, 100k views/30 d, original videos ≥ 1 min.
