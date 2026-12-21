# Proposal: higher-quality, more diverse and sustainable educational videos

- Date: 2026-12-20
- Status: proposal for owner review; no implementation, install or purchase authorized.
- Research basis: 24 workflow references catalogued and summarized in `plan/research-open-source-ai-video-generators.md`; prompt-design sources below.

## Recommendation in one paragraph

Evolve the current pipeline into a **script-led, shot-directed video studio**. Keep its fact gates, language-native scripts, narration, Manim/Blender renderers, cached stages and packaging. Add an explicit visual direction layer between script and render: a storyboard/shot list with continuity bible, camera and composition choices, evidence links, motion/action, render route, and review state. Render low-cost storyboard previews first, approve/repair the shots, then render finals. Use generative video only where its motion/texture adds value and where a reviewed reference frame can anchor it. This uses the strongest repeated pattern in the reviewed workflows: shot decomposition and art direction first, then production, then per-shot review.

## What the 24 workflow sources teach us

The catalog includes local end-to-end studios (NVAI-open), real shot breakdowns (Zack-style tutorials and Odin Lee's Blender production), procedural/headless Blender skills (popsci-3d-explainer, Blender Procedural Animation Skill, Blender-Skills), agent/MCP authoring (comonteur, blender-ai-plugin), Blender plus generative video hybrids (cinestudio, Pallaidium), character/motion workflows (anim-studio, vid2anim, AnimStudio, mmdance), and previsualization/visual-story pipelines (screenplay-to-animatic, dotsstudio, explainer-3d-short). Their common production logic is more transferable than any single generator: plan each shot; anchor identity/style using reusable references; block the camera and action; generate/render short clips; align to voice; review thumbnails and final video.

The strongest fit is **not** copying any one external app as a dependency. Integrate the demonstrated production ideas into the existing repo: shot plans, reusable reference packs, camera variety, deterministic scene-spec rendering, optional AI inserts, per-shot review and provenance. Respect this repo's explicit Blender rule: create JSON scene specs and render them through `vc blender`; do not put model-written bpy code in the pipeline.

## Proposed product and pipeline design

### A. Treat the shot as a first-class unit

Add a shot/visual plan for every narration segment. Store at least: shot id; narration span/word cue; learning purpose; key concept; visible subjects/props; required facts; shot scale and angle; camera movement; action in 2-4 ordered beats; style tokens; palette/light; render route (`manim`, `blender_spec`, approved asset, optional `ai_insert`); continuity references; text/label overlay; expected duration; source/license ids; preview/final status. Keep it structured and schema-validated like current brain outputs.

The shot plan should distinguish **what must remain exact** (labels, diagrams, numbers, relationships, object parts, boundaries) from **what may vary artistically** (camera, staging, secondary motion, lighting, background). This prevents visual variety from changing the lesson.

### B. Add a continuity bible and visual asset registry

At topic level: reusable narrator/character design, approved views, clothing/materials, proportions, palette, recurring props, environment rules, typography and camera conventions. At lesson/shot level: references to those assets and permitted changes. Hash all inputs for reproducible cache invalidation. Track source, author, URL, license, attribution and commercial-use status for each model, rig, motion pack, sound and image. The registry should block render/export where required rights are missing, using the existing licence/package mechanisms.

Start with assets already approved in this repo. Do not introduce arbitrary generated characters or downloaded packs in the first implementation. Evaluate a simple stylized mascot/hand model and a small library of reusable poses/gestures as a separate reviewed content decision.

### C. Storyboard and animatic before final rendering

GUI storyboard board: one card per shot with a keyframe/contact sheet, narration excerpt, planned visual, expected duration, style, render path, validation/errors and review status. Controls: approve, regenerate preview, edit shot plan, hold, mark mismatch, compare against prior version. Generate a low-cost animatic with voice and rough visuals before expensive Blender/AI final renders. The existing `vc scene`, contact sheet/phone sheet and word timing provide foundations.

Validation gates: every segment has a visual that teaches its line; spoken/visual fact alignment; style floor and text cap; no unsupported labels; minimum shot-scale/camera diversity; continuity checks; no dead/still stretches; captions-safe composition; each shot has a legal provenance record. Add deterministic, network-free tests for plans, hashes, gates and package records; GPU render/review remains a manual or marked GPU step.

### D. Deliberate visual diversity, not random style changes

Build a shot grammar from the 24 sources: macro detail, clean side profile, top-down, wide establishing, orbit/reveal, tracking, cutaway, diagram/overlay, hands-on assembly, before/after, waveform/spectrum, character reaction, environmental insert. Give each shot one primary action and one camera move. Enforce a configurable diversity budget across the lesson (e.g. cap consecutive repeated scale/angle/render route), while maintaining one continuity bible. Use route selection rules: exact concept/math → deterministic Manim/Blender; object mechanism → assembly/Blender; human motion → licensed motion capture/rigged animation or AI insert; atmosphere → optional video diffusion; title/cards → deterministic overlay.

### E. AI video as a bounded optional lane

Use an adapter contract that accepts a reviewed anchor image, one shot prompt, duration, aspect, seed, workflow/model id and output constraints, and returns MP4 plus a provenance sidecar. First experiment: a few image-to-video inserts, not full lessons. Keep titles, labels, captions, diagram text and brand overlays in deterministic rendering. Use GPU lock and separate venv. Compare against Blender with a fixed benchmark and inspect flicker, object fidelity, continuity, compute time and cost-to-usable-shot. Never count a clip as good because it generated successfully.

### F. Quality workflow

Maintain separate review rubrics for educational correctness and production craft. Required pass criteria: scientific/factual accuracy; narration-picture match; clear one-shot visual idea; readable phone composition; continuity; motion and timing; audio intelligibility/mix; caption correctness/safe area; language naturalness; asset/license provenance. Automated QA flags candidates; human watch/listen approval remains the release gate. Capture per-shot rejection reasons so prompt/template improvements can be measured rather than guessed.

### G. Profitability and business viability

Optimize **cost per approved minute**, not cost per generated clip or raw views. Track render time, model/storage cost, retries, percent accepted, owner review time, editing time, audio and asset costs, and final output per language/platform. Prioritize reusable topic guides, characters, environments, motions and voice assets. Build EN/ES as native versions from a shared factual source with local idiom checks, then create vertical and horizontal exports from common assets where safe. Keep publishing manual/approval gated as today.

Protect monetizability: review licenses for exact code, weights, LoRAs, base models, training-derived assets, character packs, fonts and sounds; preserve attribution and notices; check restrictions/revenue caps and excluded territories; retain evidence in the lesson package. Avoid commercial generators in a proposed dependency path unless the owner separately approves recurring spend. Avoid cloning Zack D Films' distinctive characters, scripts, branding or shot-for-shot work; use broad craft principles (fast clear staging, close cutaways, expressive gestures, coherent 3D lighting) to produce Sinwave-original work.

## Prompt research and recommended prompt architecture

There is no universally “best” prose prompt. The best prompt is a validated, model-specific instruction that preserves a clear brief, removes ambiguity, limits each generation to one job, uses examples/schema where appropriate, and is evaluated against an accepted set. Prompt the **planner** differently from the **renderer**. Structured planning benefits from explicit fields and examples; a diffusion video prompt should usually be one short shot description with concrete motion and camera instructions. Do not pass a long script as one video prompt.

### Script/planning prompt

Use explicit task, audience, learning objective, source/evidence boundary, format/length, voice, language, style constraints and output schema. Separate trusted facts/source excerpts from instructions. Ask for planning and writing as different calls; do not ask the writer to solve facts, pacing, storyboard, visuals and bilingual adaptation in one undifferentiated response. Give one strong and one failure example. Define measurable checks (word budget, segment cap, visual beat required, no invented fact). Use JSON schema to constrain structure; run fact check and script quality review independently. Treat revisions as targeted patches to failing segments, preserving approved segments and claims.

### Shot-planner prompt fields

For each narration segment, ask for: `purpose`, `claim_ids`, `spoken_span`, `visual_metaphor_or_mechanism`, `subject`, `action_sequence`, `shot_scale`, `view_angle`, `camera_move`, `background`, `lighting`, `palette`, `continuity_refs`, `exact_overlays`, `render_route`, `duration`, `known_risks`. Tell the model to show one main teaching idea, one primary action, one camera move; avoid duplicate narration text on screen; use no new factual objects or labels unless sourced. Specify which parts must match the script and which are flexible. Have a deterministic checker reject conflicts.

### Video-model prompt shape

For image-to-video: do not re-describe the still in detail. State the subject only enough to identify it, then specify the exact motion, timing progression, camera behavior and what remains stable. Use concrete verbs and visible outcomes, not abstract mood alone. Include one action sequence (`begins… then… ends…`) and at most one camera move. Use positive constraints (“background stays fixed”, “same blue enamel shell”) where supported. Keep words, logos and equations out of the generated pixels; composite exact overlays later. A compact template:

```text
[Shot scale and angle]. [Anchored subject] in [minimal setting].
The subject [one physical action, in temporal order]; [one subtle secondary motion if useful].
Camera [one direction and pace], keeping [composition/identity constraint].
[Two or three style/light/palette anchors]. End with [clear hold/reveal state].
```

For text-to-video, add subject, setting and material details not present in an anchor image. Do not stack contradictory camera verbs, several unrelated actions, many style labels, lengthy story prose or a negative-prompt shopping list. Generate one shot at a time, then cut in the editor. The Wan guide in its upstream repo supports task-specific prompt examples and explicit physical motion; third-party Wan guides are secondary and can conflict, so pin variant/mode and verify against the official README and current node implementation.

### Prompt evaluation loop

Create a frozen prompt benchmark from 12-20 representative shots: simple mechanism, waveform, comparison, portrait/character, hand/object interaction, macro, wide, and EN/ES. For each change compare: schema/check pass; factual/visual alignment; shot variety; clarity/readability; identity/prop consistency; motion completion; artifact rate; accepted-shot ratio; GPU/RAM/time. Keep current prompt as baseline, change one factor at a time, assess blind where possible, and retain examples of good/bad renders. Use `vc eval` for script brain changes; add a visual rubric/contact-sheet score set for shot planning instead of assuming script eval measures visual quality.

## Prompt sources

- [Anthropic: prompt engineering overview](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview) and [be clear and direct](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/be-clear-and-direct): explicit instructions, context and examples.
- [OpenAI: prompt engineering](https://platform.openai.com/docs/guides/prompt-engineering): explicit instructions, structured outputs and iterative evaluation.
- [Wan 2.2 official repo](https://github.com/Wan-Video/Wan2.2): task-specific examples, including I2V and the 5B TI2V inference guide; it documents a 24 GB minimum for its listed 720p example, so do not assume 8 GB.
- [NVIDIA Research: Video Storyboarding](https://research.nvidia.com/labs/par/video_storyboarding/) and [paper](https://arxiv.org/abs/2412.07750): multi-shot character consistency and storyboard conditioning.
- [VideoDirectorGPT](https://southnlp.github.io/southnlp2024/papers/southnlp2024-oral-06.pdf): decomposition into a video plan with entities, layouts and consistency groups before generation.
- [DreamShot (2026)](https://arxiv.org/abs/2604.17195): personalized storyboard synthesis using video diffusion prior; research direction, not a ready dependency.
- [CoAgent (2025)](https://arxiv.org/abs/2512.22536): planner decomposition into shot-level entities, spatial relations and temporal cues.
- Secondary practical prompt references: [Square-Zero Wan 2.2 skill](https://github.com/Square-Zero-Labs/video-prompting-skill/blob/main/video-prompting/references/models/wan22/prompting.md), [Sogni Wan prompting notes](https://github.com/Sogni-AI/sogni-creative-agent-skill/blob/main/references/video-prompting.md). Validate their guidance against the model variant in use.

## Phased roadmap proposal

1. **Baseline and brief (one PR):** capture a selected reference video/shot and write an original Sinwave style/quality rubric; measure current rejection reasons, build time and visual diversity. Owner supplies accessible reference frames/desired examples.
2. **Shot plan and board (one PR):** schema, prompt, validator and GUI board; render storyboard/contact sheet and rough animatic from existing engines. No new model install.
3. **Continuity and visual grammar (one PR):** topic-level visual bible, shot vocabulary and route policy; use current deterministic assets and renderers.
4. **Review metrics and experiments (one PR):** shot-level review score and benchmark integration into `vc review`; measured before/after prompts and approved examples.
5. **Optional video adapter pilot (one PR after approval):** evaluate FramePack/another exact candidate under the existing GPU lock and license process; only ship if cost-per-approved-shot and visual QA beat current options.
6. **Monetization readiness (one PR):** package-level provenance report, cost dashboard and EN/ES quality/brand check. Preserve manual publish approval.

Do not start Phase 5 until Phase 1-2 identify real weak shots and the owner approves model download. Do not change defaults until benchmark and human review show a repeatable gain.
