# Craft: what makes an animated explainer good

Gathered 2026-12-11 from creator guides, caption and audio guides, and open-source agent skills for Manim.
Most numbers come from vendor blogs, not controlled studies: treat them as starting points and check them
against the channel's own analytics (`vc analytics`). Where this file and `config/scripting-guidelines.md`
disagree on tone or wording, the guidelines win.

## Story and structure

- **The first 3 seconds decide.** Open on the surprising fact, the result or the question, with the key
  picture already on screen. No greeting, no title card, no "in this video". Most viewers decide within the
  first 5-15 seconds. [fluxnote][designrush]
- **One idea per video**, told as question -> investigation -> answer. The last line is a takeaway the viewer
  could repeat. [manim_skill / Hermes manim-video]
- **The video must work with the sound off**: the pictures and subtitles carry the idea alone. [invideo]
- **Pictures must advance the idea.** Pretty images that don't explain anything lose viewers fast; every beat
  should show something the narration can't. [saturaai]

## Pacing

- **Change the picture every 2-4 seconds in shorts**, a little slower (4-6 s) in long-form. This is the
  technique creator guides rate highest; one analysis of 5,000 Shorts reports higher retention for a change
  every 2-3 s (method not published). A "change" can be a new beat, a new element arriving, a highlight, a
  camera move or a label, not necessarily a cut. [fluxnote][influencers-time]
- **But don't stack motion.** Kinetic effects on every cut cause fatigue and raise cognitive load; the goal
  is faster understanding, not more movement. Change framing or subject rather than adding effects. [advids]
- **Breathe after the key reveal**: hold the important picture 2-3 seconds with nothing new arriving.
  Mix fast and slow sections. [Hermes manim-video]
- **Match animation length to the rhythm**: an entrance that takes 1.2 s under a 0.5 s cut rhythm feels
  broken. Short entrances (0.3-0.8 s) for labels, longer (1.5-2.5 s) only for the reveal. [influencers-time]
- Narration around 160-180 words per minute (2.7-3 words per second) is the norm for shorts; the pipeline
  targets 2.7. [fluxnote]

In this pipeline: one segment = one beat, so pacing is set by segment length. The validator allows at most 16
spoken words per segment in English (20 in Spanish); QA still flags any picture that stays still for long.

## Visual design (Manim and any motion tool)

From the open-source `manim-video` skill (Hermes Agent, MIT) and community Manim practice:
- **Geometry before algebra**: show the shape, then the formula; the formula then feels earned.
- **Opacity layering directs attention**: primary element at full opacity, context around 0.4, axes and grids
  around 0.15. Never everything at full brightness.
- **Transform, don't replace**: morph the old object into the new one (`ReplacementTransform`,
  `TransformMatchingTex`) so the eye follows the change. Fade out what is no longer needed.
- **One palette per video, one type scale**: title > heading > body > label, consistent across scenes. Use the
  channel palette (`config/pipeline.json` brand, `plan/brand-direction.md`) rather than inventing colours.
- **Vary layout and entrance** between scenes (not everything centred, not every element `Write`), but keep
  speed and palette constant.
- **Margins**: nothing closer than 0.5 units to the frame edge in Manim; in vertical video keep the bottom
  20 % and the right edge for the platform's buttons and the subtitles. [opus][blitzcut]
- Timing table that works as a default:

| Moment | Animation | Hold after |
|---|---|---|
| Title or first idea | 1.0-1.5 s | 0.5-1 s |
| Key equation or reveal | 2.0-2.5 s | 2-3 s |
| Transform | 1.5 s | 1.5 s |
| Supporting label | 0.5-0.8 s | 0.5 s |
| Clean-up fade | 0.3-0.5 s | 0.3 s |

## Text on screen and subtitles

- Subtitles document speech; animated text is for emphasis. Emphasise selectively: highlighting every line
  means nothing stands out. [designrush][opus]
- Bold sans-serif, white with a thin dark outline, short chunks (2-5 words or one line of up to 42
  characters). Around 60-75 px text height at 1080x1920. [blitzcut][kapwing]
- Placement: lower-middle of the safe area, above the bottom ~20 % of the screen that Shorts, Reels and
  TikTok cover with titles and buttons. Test on a phone. [blitzcut][capcut]
- On-screen labels never repeat the narration word for word.
- Word-timed subtitles need faster-whisper (`vc health` shows whether it is installed).

## Audio

- Music sits 18-24 dB under the voice while someone speaks; duck it 6-12 dB with a 30-80 ms attack and a
  250-700 ms release. The pipeline mixes music at -20 dB relative and ducks it. [overseeros][storyblocks][capcut]
- Master around -14 LUFS integrated with true peak at or below -1.5 dBFS for YouTube and shorts; -14 is a
  common target, not a platform requirement. [vidpros][overseeros]
- Sound effects mark a reveal or a number landing: at most one per segment and a few per video, never under
  an audio demo.
- In audio lessons the viewer must hear the effect: short demos (2-5 s), dry then processed.

## Self-review (borrowed from browser-use/video-use, MIT)

The model can't watch a video, but it can read one: text (the script, timing, QA notes) plus a handful of
frames at decision points. After every render, look at a contact sheet of frames (one every 2 s) and at the
frames around each segment change; fix and re-render at most three times before reporting.

## Sources

- [fluxnote: faceless shorts retention tips 2026](https://fluxnote.io/guides/faceless-shorts-retention-tips-2026)
- [saturaai: 2D explainer videos for YouTube automation](https://saturaai.com/blog/2d-explainer-videos-for-youtube-automation-workflow-that-actually-scales-ijov6b)
- [invideo: faceless life-hack videos](https://info.invideo.io/whats-the-best-ai-for-creating-faceless-life-hack-videos-for)
- [designrush: typography animation and retention](https://www.designrush.com/best-designs/video/trends/8-25-seconds-to-impress-typography-animation-examples-that-maximize-viewer-retention)
- [advids: the cognitive load paradox](https://advids.co/insights/the-cognitive-load-paradox-why-engaging-animation-reduces-comprehension-and-how-to-fix-it)
- [influencers-time: kinetic typography for short-form](https://www.influencers-time.com/boost-short-form-video-views-with-kinetic-typography/)
- [Hermes Agent manim-video skill (MIT)](https://hermes-agent.nousresearch.com/docs/user-guide/skills/bundled/creative/creative-manim-video)
- [adithya-s-k/manim_skill (MIT)](https://docsearch.algolia.com/mcp/docs/repo/adithya-s-k/manim_skill)
- [browser-use/video-use (MIT)](https://github.com/browser-use/video-use)
- [3Blue1Brown: Manim demo with Ben Sparks](https://www.3blue1brown.com/lessons/manim-demo/)
- [opus.pro: Shorts caption best practices 2026](https://www.opus.pro/blog/youtube-shorts-caption-subtitle-best-practices)
- [blitzcut: caption size and placement for Shorts](https://blitzcutai.com/blog/best-caption-size-youtube-shorts-2026)
- [kapwing: social media caption styles](https://www.kapwing.com/resources/social-media-captions-styles-a-complete-guide/)
- [capcut: audio ducking](https://www.capcut.com/create/audio-ducking-for-clear-dialogue-in-video)
- [overseeros: background music under voiceover](https://www.overseeros.com/blog/background-music-volume-under-voiceover)
- [storyblocks: balancing audio](https://www.storyblocks.com/resources/tutorials/how-to-balance-audio-premiere-pro)
- [vidpros: music too loud](https://vidpros.com/fix-background-music-too-loud-video/)
