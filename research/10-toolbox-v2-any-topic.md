# 10 — Toolbox v2: any topic, richer pictures, topic guides

**Run date:** 2026-12-12 · **Status:** research only, nothing built or installed · **Asked by:** Joseph, after
reviewing *círculo de inversión* and *what is bitcoin* (Claude-written, 13/14 segments animated).
Builds on `01-motion.md` (motion tools) and `06-assets.md` (asset licences); read those for licence details.

## What Joseph said

1. Círculo de inversión was hard to follow. Keeping the keyboard on screen through the whole explanation would
   have helped him stay focused.
2. Bitcoin had a good script, but it kept tying bitcoin to music. Videos must be **topic-agnostic**: music,
   investing, economy, audio engineering, cars, history and more. They don't all have to be educational.
3. Bitcoin had no bitcoin-specific pictures, only simple diagrams and graphs. We need to combine tools (Blender,
   EffectCraft and others), open source and paid.
4. He wants a GUI section to fine-tune by topic: type a general topic, the AI drafts a prompt guide, and he can
   edit it or write his own.

## Why the videos came out this way (found in the code)

- **Forced music angle.** `pipeline/brain/prompts.py:39` tells the planner: "every lesson must fit ... the
  channel's subject (sound, music and audio for this channel)". `config/series.json` sets the default audience to
  "curious beginners in music production and audio", and `config/pipeline.json` `channel._doc` says "audio &
  music education channel". Every topic inherits all three, so bitcoin was planned as "the waveform itself".
- **Only generic pictures.** The beat DSL (`visuals/beats.py`) has diagram, plot, compare, timeline, steps,
  statement and free `manim`. It has no beat for an icon, logo, image, 3D object or clip, so even a perfect
  script can only draw boxes, arrows and curves. Bitcoin's "blocks" were labelled rectangles.
- **Nothing stays on screen.** Each segment clears the stage and draws its own beat. There is no way to keep one
  object (a keyboard, a coin, a ledger) in place while segments change around it. That is the focus problem
  Joseph noticed.

## 1. Tools already on this PC

| Tool (version) | Headless driver | Useful for video | How the pipeline would call it |
|---|---|---|---|
| **EffectCraft** 0.23.0 | `effectcraft-cli` (run / render / `mcp`) | Kinetic titles (8 text presets), lower thirds, 308 effects, 3D text, glTF models, **imports Lottie and After Effects (.aep) projects**, exports Lottie | Commands JSON → `.ecproj` → `render --format prores --channels rgba` → an alpha clip over the lesson. Recipe in `.claude/skills/make-animated-video/references/tools.md` |
| **VectorCraft** 0.23.0 | `vectorcraft-cli run --cmd ... --export x.svg` / `mcp --headless` | Make, clean up or recolour SVG icons and illustrations; batch export | Make an SVG once, cache it in `library/visuals/`, load it in Manim as `SVGMobject` so it can animate (draw-on, morph, move) |
| **FigCraft** 0.17.0 | `figcraft-cli` (opens .figcraft, .penpot, .fig, .sketch, .svg) | Layouts and illustrations from Penpot/Figma files; export SVG/PNG | Same as VectorCraft: export SVG/PNG to the asset library |
| **DesignCraft** 0.19.0 | `designcraft-cli run --cmd ... --export` | Page and poster layouts (title cards, end cards, thumbnails) | Export PNG/SVG stills |
| **PhotoCraft** 0.23.1 | `photocraft-cli convert ...` | Raster cleanup: cut-outs, colour, format conversion (PSD, EXR, WebP) | Prepare photos and ComfyUI stills before they become `image` beats |
| **DeckCraft** 0.17.0 | `deckcraft-cli render` / `render-transition` | Slide frames and transition frames | Low value; Manim and EffectCraft already cover this |
| **FilmCraft** 0.21.1 | `filmcraft-cli` | Editor; the edit stage already writes `.fcproj` | Place alpha clips on V2 for a manual finish (already used) |
| **Craft Anything** 0.6.0 | `craft-anything-cli mcp` | An MCP server across the Craft apps, for agents | Agent-side only. The pipeline's brain never gets tools (CLAUDE.md rule) |
| **ComfyUI** (Desktop, ComfyUI v0.48.2) | HTTP API `:8188` (not running now) | Stills (`config/comfy/core_t2i_api.json`); custom nodes for LTX-Video and MiniMax-H3 video are installed | `pipeline/engines/comfyui.py`. **No local model weights found** in `D:\Comfyui\ComfyUI\ComfyUI\models`, so check which models it really uses before planning on it |
| **Manim** 0.22.1 | `tools\.venv` | The current renderer for every beat | Unchanged; becomes the base layer |
| **OBS Studio** 33.0.3 | – | Screen capture for software tutorials | Out of scope here |
| Not relevant to video | | CADCraft, GridCraft, LightCraft (raw photos), MailCraft, PdfCraft, SoundCraft (audio editing), WordCraft | – |
| **Blender** | not installed | – | – |

GPU: RTX 3070 Laptop, 8 GB. Node.js is installed (needed for Remotion or Motion Canvas, if chosen).

## 2. Candidate tools and asset sources (open source first)

Cost and 8 GB fit are as checked on 2026-12-12. Prices from third-party sites are marked unverified.

### A. Asset sources: topic-specific pictures with little work. Highest value per hour.

| Source | Good at | Licence | Cost | 8 GB fit | How the pipeline calls it |
|---|---|---|---|---|---|
| **Iconify** (aggregates 200+ open icon sets: Material, Tabler, Lucide, Phosphor...) | A clean icon for almost any noun: coin, bank, car, piston, castle, chart | Per set; most MIT, Apache or CC BY (record per set) | Free | n/a | New `icon` beat: `{"type":"icon","name":"mdi:bitcoin"}`. The SVG is fetched once into `library/icons/` with a `.licence.json`, then animated in Manim |
| **Simple Icons** (~3,450 brand logos, including Bitcoin and Ethereum) | Logos of real brands and products | CC0 for the artwork, but the trademark stays with the brand: editorial use only, never implying endorsement | Free | n/a | Same `icon` beat, with a "trademark" flag in its licence file |
| **Poly Haven / Quaternius / Kenney** | CC0 3D models (glTF), HDRIs and textures: coins, cars, buildings, props | CC0 (check Kenney per pack; one guide lists some as CC BY) | Free | n/a | Inputs for Blender or EffectCraft's glTF layers |
| **LottieFiles** free library | Ready-made animated icons and loops (money, rockets, a ticking clock...) | Lottie Simple License: commercial use allowed. Some files carry their own terms, so check each one | Free; premium on paid plans | n/a | EffectCraft `file.importLottie` → render with alpha → overlay. Store each file's licence page in `.licence.json` |
| **Wikimedia Commons / Openverse / Pexels / Pixabay** | Real photos and footage: historical figures, places, cars | Per item (see `06-assets.md` traps) | Free | n/a | `image` beat (Ken Burns pan and zoom) and later `broll` clips |
| Paid: **Envato** subscription | After Effects templates, Lottie, stock footage, music | Envato licence, broad commercial rights, per-project registration | About $16.50 a month (third-party figure, unverified; tiers changed in 2026) | n/a | Download by hand. EffectCraft imports `.aep` ("allowLosses"), so test a few templates before paying |

### B. Renderers and engines

| Tool | Good at | Licence | Cost | 8 GB fit | How the pipeline calls it | Verdict |
|---|---|---|---|---|---|---|
| **Manim** (have) | Precise diagrams, maths, transforms, morphs between objects | MIT | Free | Yes | Base layer | Keep as the default |
| **EffectCraft** (have) | Titles, hook cards, effects, Lottie playback, 3D text | MIT/Apache | Free | Yes | Overlay clips with alpha | **Add now**: it is installed and the CLI is tested |
| **Blender** + bpy | Real 3D: a spinning coin, a car engine, a historical room, a 3D chart | GPL, output is yours | Free | Yes with EEVEE at 1080p; keep Cycles off; take `gpu.lock` | `blender -b shot.blend -P make_shot.py -- --out ...`, PNG sequence with alpha → ffmpeg. Shot templates kept per kind (object turntable, camera fly-through, 3D bars) | **Add second**: needs `winget install BlenderFoundation.Blender` (your yes) |
| **Wan 2.2 TI2V-5B** via ComfyUI | Short AI b-roll (2–5 s): a street, a trading floor, an old map | Apache 2.0 | Free | Only just: 480p with ComfyUI offload or a Q4 GGUF, several minutes per clip | ComfyUI API workflow → mp4 → `broll` slot | Optional, later. Slow, and quality varies; use for atmosphere, never for facts |
| **LTX-2** via ComfyUI | Faster AI video | LTX licence (check revenue terms) | Free | Hard on 8 GB: quantised versions plus lots of system RAM | Same | Skip on this PC |
| **Remotion** (React) | Data-driven templates, captions, Lottie, maps | Source-available: free for individuals and companies of up to 3 people, paid above that (sources disagree on the price) | Free for Joseph alone | Yes (CPU and browser) | `npx remotion render` | Not now: overlaps with Manim plus EffectCraft, and adds a second language stack |
| **Motion Canvas / Revideo** | Code-driven explainers (TypeScript) | MIT | Free | Yes | Revideo has headless `renderVideo()`; Motion Canvas needs its UI to render | Not now: same reason |
| **Cavalry** | Procedural motion design | Free for individuals since 2026, but command-line rendering is listed as an Enterprise feature | Free (GUI only) | Yes | No unattended render | Not for the pipeline |
| Paid AI video (Veo, Kling, MiniMax, Runway, also offered by the connected vidIQ connector) | Photoreal b-roll and hero shots | Per provider | Per clip; credits | Cloud | API → mp4 → `broll` | Only with a monthly cap you set, for hero shots |

## 3. How the pipeline would pick and combine tools per segment

**Layers, not one picture per segment.** Each segment is drawn in three layers, composited in `assemble`:

1. **Anchor layer (persistent).** A script-level `anchor` that stays on screen across a range of segments:
   `"anchors": [{"id": "keys", "kind": "icon|svg|image|3d", "src": "mdi:piano", "from": "s02", "to": "s07",
   "place": "top"}]`. Manim draws it once and keeps it. Beats that mention it (`"focus": "keys"`) highlight or
   zoom into it instead of clearing the stage. That gives Joseph the keyboard-stays-on-screen behaviour for the
   círculo de inversión. The brain is asked for at most one or two anchors per video: "the object the viewer
   should never lose".
2. **Beat layer (per segment).** The current DSL, plus three new beat types:
   - `icon` (Iconify or Simple Icons SVG, animated),
   - `image` (a photo or still with Ken Burns pan and zoom, plus labels),
   - `object` (a cached Blender or EffectCraft render of a named model).

   These follow the existing `add-visual-beat` skill, so every brain and model can use them, and the reply
   schema allows them only when `vc health` finds the tool.
3. **Overlay layer (optional clips).** EffectCraft titles, Lottie loops, Blender shots and b-roll, rendered with
   alpha and placed on `timeline.json` track V2 at the segment's start. `assemble` composites them with ffmpeg
   `overlay`. This is the missing "slot for a finished clip" noted in the make-animated-video skill.

**Who decides.** The writer keeps choosing beat types, as now. A short, cheap **director pass** after the script
(one brain call with a schema) then maps each segment to a tool with fixed budgets:
- at most one hero overlay every ~15 s,
- at most two heavy renders (Blender or AI video) per video,
- every concrete noun gets an icon or image before a box diagram does,
- the hook segment gets an EffectCraft title.

Rules first, the model only fills gaps. Each choice records `engine`, `version`, `licence` and `source` (per
`06-assets.md`), and each render is cached by its content hash like the other stages.

**Fallbacks stay.** If an engine is missing or a render fails, the segment drops to its Manim beat, then to the
key words (the fallback added in the last session), and QA says so.

## 4. GUI: Topic guides

A new **Topic guides** section in the GUI, between Settings and New topic:

- A list of guides: *Music*, *Audio engineering*, *Investing*, *Economy*, *Cars*, *History*, plus any Joseph adds.
  Each is a Markdown file in `config/topic-guides/<id>.md`, so it is shared through git like
  `scripting-guidelines.md`. Each guide has:
  - Audience
  - Tone and pace (for example educational or storytelling)
  - Allowed analogies and banned ones ("no music analogies unless the topic is music")
  - Visual vocabulary: anchors, icons, colours and which tools to prefer
  - Fact sources to trust
  - Things to avoid
- **Generate:** Joseph types a general topic ("cars", "Roman history"). The brain drafts a guide (one call with
  a schema, so a local model works too), and it opens in an editor to review. Nothing is saved until he clicks
  Save. **New** gives a blank template for writing one himself.
- **New topic form:** a "Guide" dropdown, pre-picked from the topic text and editable. `topic.json` stores
  `guide`. The planner and writer prompts include that guide in place of today's hard-coded "CHANNEL FOCUS:
  sound, music and audio" line and the music audience default. Music becomes just one guide.
- `vc new "..." --guide cars` does the same on the command line.

## 5. Ranked recommendation

| Rank | What | Why first | Effort | Cost |
|---|---|---|---|---|
| 1 | **Topic-agnostic brain + Topic guides (GUI and CLI)**: remove the hard-coded music focus, add guides | Fixes complaint 2 at its root and makes every later picture choice topic-aware | Medium (prompts, schema, GUI page, tests) | Free |
| 2 | **Anchor layer** in the Manim scene | Fixes the "hard to follow" problem directly; no new tools | Medium | Free |
| 3 | **`icon` and `image` beats** with Iconify, Simple Icons and Commons, licence files per asset | Bitcoin gets a ₿, coins, a bank, a miner rig; cars get engines and wheels. Cheap and reliable, works with local models | Small–medium | Free |
| 4 | **Overlay slot + EffectCraft** (titles, hook cards, Lottie loops) | The tool is installed and tested; makes hooks and key lines look produced | Medium | Free |
| 5 | **Blender shots** with CC0 models (a few templates: turntable, fly-through, 3D bars) | Real 3D hero moments per topic | Medium–large | Free; needs an install |
| 6 | **AI b-roll** (Wan 2.2 5B locally, or a paid API with a cap) | Atmosphere shots for history, cars, places | Medium; slow on 8 GB | Free locally, or credits |
| – | Remotion, Motion Canvas, Revideo, Cavalry, LTX-2 | Overlap with Manim + EffectCraft, no unattended render, or too heavy for 8 GB | – | – |

Paid tools worth trying only after 1–4: Envato (templates and stock, if the EffectCraft `.aep` import test
passes) and one paid AI-video API for hero shots, both with a monthly cap.

## Questions for Joseph before building

1. **Channels.** Stay one channel (Sinwave) covering every topic, or one channel per category (each guide with its
   own channel name, languages and profiles)? This decides whether a guide also carries branding.
2. **Paid budget.** Is there a monthly cap for paid assets and AI video, and should either be tried at all yet?
3. **Installs.** OK to install Blender (`winget install BlenderFoundation.Blender`) when we reach rank 5, and to
   download Wan 2.2 5B (several GB) for rank 6?
4. **Order.** Build ranks 1–3 as one round (brain + anchors + icons), then review a re-made bitcoin and
   círculo de inversión video before going further?

## Sources

- Remotion licence and pricing: https://www.remotion.dev/docs/license/pricing, https://www.remotion.dev/docs/license/faq
- Motion Canvas vs Revideo: https://www.remotion.dev/docs/compare/motion-canvas, https://www.pkgpulse.com/guides/remotion-vs-motion-canvas-vs-revideo-programmatic-video-2026, https://bestofjs.org/projects/revideo
- Wan 2.2 and LTX-2 on 8 GB: https://docs.comfy.org/tutorials/video/wan/wan2_2, https://blog.comfy.org/p/wan22-memory-optimization, https://www.nvidia.com/en-gb/geforce/news/rtx-ai-video-generation-guide, https://huggingface.co/Kijai/LTXV2_comfy/discussions/32
- LottieFiles licence: https://help.lottiefiles.com/animation-licensing-basics-, https://help.lottiefiles.com/commercial-use-guide, https://lottiefiles.com/free-animations/licence
- Envato: https://help.elements.envato.com/hc/en-us/articles/360000621663-About-Envato-Subscription, https://www.toolsurf.com/envato-elements-pricing-2026-official-plans-subscription-cost-2026-plans-features-best-deals-compared/
- Cavalry: https://cavalry.scenegroup.co/pricing, https://docs.cavalry.scenegroup.co/tech-info/licensing, https://80.lv/articles/motion-design-software-cavalry-is-now-free
- Icons: https://icon-sets.iconify.design/simple-icons/, https://www.github.com/cc0-icons/cc0-icons
- CC0 3D: https://polyhaven.com/about-contact, https://www.github.com/madjin/awesome-cc0, https://app.cinevva.com/guides/free-3d-model-sites
