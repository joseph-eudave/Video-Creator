# Roadmap v3 (2026-12-10)

The full write-up with research and sources is the Claude Doc "Video-Creator roadmap v3"
(owner's claude.ai account). This file is the working checklist. Tick items as their PRs merge.
`plan/roadmap.md` (v2) is kept for history.

Ground rules: runs locally on the Windows PC (RTX 3070 8 GB, 32 GB RAM); look for a maintained open-source
tool before building one; check its licence (monetised channel); nothing publishes without the owner's yes.

## Phase 0: data loss and safety (PR #1)
- [x] Rebuilds keep review status, Postiz ids, thumbnails and licences in `package.json`
- [x] Hand-edited FilmCraft projects are kept in `edit/kept/` instead of deleted
- [x] Brain's `claude -p` call runs with no tools, no MCP, in an empty folder
- [x] GUI: worker survives a failed job; Host/Origin/token checks; ids validated
- [x] Free-form Manim expressions limited to a safe maths subset
- [ ] Free-form Manim scenes in a container with no network (needs Docker; deferred)

## Phase 1: foundation for working on it (PR #2)
- [x] One config loader everywhere (`thumbs.py`, `postiz.py` used to read the JSON directly)
- [x] GUI settings saved per PC in `pipeline.local.json`, so `sync.ps1` isn't blocked
- [x] `pyproject.toml`, ruff, pre-commit, GitHub Actions running the tests on Windows
- [x] `CLAUDE.md`, `.claude/` hooks, permissions, skills and review agents
- [x] Removed `pipeline/patches/` (already applied; rerunning would break build.py)

## Phase 2: brain quality (PR #3)
- [x] Structured output: JSON Schemas (`brain/schemas.py`) sent with `claude -p --json-schema` and to Ollama,
      every reply checked, one retry with the exact problems (plain schemas instead of Pydantic: no new dependency)
- [x] Fact-check in every language, rechecked after a revision; open flags mark the package for the spot-check
- [x] Golden set (`evals/golden.json`) and `vc eval` scoring with the pipeline's own checks
      (promptfoo/DeepEval later if LLM-judged scores are needed)
- [x] Glossary check for EN/ES terms (already in `brain/glossary.py`)
- [ ] Owner: run `vc eval --lang en es` once on the PC to get the first baseline

## Phase 3: formats (PR #4)
- [x] Horizontal copy from the same build (`landscape` stage: re-render in 16:9, reuse the finished mix)
- [x] `vc compile`: long-form video with YouTube chapters from a topic's lessons
- [x] Captions: short cues (2 x 42 characters) as .srt and .vtt, timed by faster-whisper word timestamps
      (already installed for QA) instead of WhisperX; no new dependency
- [x] Loudness target per platform (quietest selected target wins) for assemble and QA
- [ ] Postiz picks the horizontal file for horizontal platforms (Phase 7)

## Phase 4: audio
- [x] TTS fallback adapter (Qwen3-TTS or VoxCPM2) behind the Drama 3 interface: Qwen3-TTS (Apache-2.0), off until set up
- [x] Voice cache key includes sampling settings
- [x] ACE-Step adapter test; SFX engine with licence check (MOSS-SoundEffect, replaced by Stable Audio 3 Small-SFX on 2026-12-16)

## Phase 5: editing
- [x] OpenTimelineIO export so Kdenlive (26.04) can open the edit: edit/lesson.otio every build
- [x] `filmcraft-commands.json` documented and tested

## Phase 6: GUI and jobs
- [x] Jobs kept in SQLite (`core/jobs.py`), survive a GUI restart; jobs cut off by a restart show "interrupted"
- [x] Cancel stops the whole process tree: Windows Job Object (`core/proc.py`), process group on Linux/macOS
- [x] `vc batch run`: one run at a time (`data/queue.lock`); items left "running" go back to queued
- [x] Length presets decide the length (`vc new --preset`); platforms that can't take it are dropped; new
      `youtube_mid` profile for 3-6 min; the 12-15 min preset is a chaptered compilation (`long_form`)
- [x] Language chips: only languages with a narrator voice can be picked; the rest say how to make one
- [ ] Deferred: NiceGUI front end (the stdlib GUI stays until the owner has tested Phase 6 on Windows);
      Huey not used (no cancel of running tasks, needs its own consumer); chat that only fills the form

## Phase 7: publishing
- [x] Postiz rate from config (`publishing.postiz.rate_per_hour`, default 28); a 429 waits for Retry-After once
- [x] Privacy stated on every post (`publishing.privacy`): YouTube private, TikTok SELF_ONLY until the owner switches
- [x] TikTok duet/stitch/comment in config; YouTube gets the horizontal copy for youtube_mid/youtube_long
- [x] Thumbnails use the script's `thumbnail_prompt`/`thumbnail_text`; core-node ComfyUI template
      `config/comfy/core_t2i_api.json` (Ming/MiniMax workflows still exported by the owner)
- [x] Analytics: totals follow Postiz's `aggregation`; publish time compared as real instants; YouTube values
      no longer lost when Postiz has a later day
- [ ] Not needed: YouTube quota buckets (1 Jun 2026) touch videos.insert/search.list; uploads go through Postiz

## Phase 8: two PCs
- [x] No hard-coded `F:\` paths: `{projects}` token in config, scripts find themselves; old `F:/projects` paths
      still resolve; voice cache keys on the model's file name, not its folder
- [x] Per-PC library index in `.zwork/library-index.json` (old `library/index.json` read once, then untracked)
- [x] WinGet configuration (`config/winget/`); Syncthing for the library media and models (`plan/two-pcs.md`)
- [x] `tools/drama3/build_here.ps1`: newer MSVC refused only with CUDA older than 13.4; `-Force` to try anyway

## Phase 9: shot-directed educational video studio (proposal 2026-12-20)

Goal: improve teaching clarity, visual craft and variety, and measure sustainable production cost while keeping factual control, local-first operation, owner review and the current deterministic render paths. Supporting proposal: `plan/proposal-educational-video-pipeline.md`; workflow research: `plan/research-open-source-ai-video-generators.md`.

### 9.0 Baseline and creative brief (PR 1)
- [ ] Choose 2-3 accessible reference clips/frames and define an original Sinwave visual brief (do not copy creator characters, scripts, branding or shot-for-shot work)
- [ ] Score a representative existing lesson using the proposed craft/education review rubric; record shot duration/type, repeated compositions, QA defects, render time, retry count and review effort
- [ ] Define baseline cost-per-approved-minute, approved-shot rate and current EN/ES review measures from existing logs where possible
- [ ] Define quality floors, shot-diversity metrics and acceptance gates before changing prompts or defaults

### 9.1 Structured shot plan (PR 2)
- [ ] Add a schema-validated shot plan between script and render with narration/word span, claim ids, learning purpose, subject/action, framing, one camera move, continuity references, exact overlays, render route, duration and review state
- [ ] Separate immutable teaching facts/layout from flexible art direction in the schema and prompt
- [ ] Add deterministic checks for complete narration coverage, claim references, route compatibility, duration and exact overlay safety
- [ ] Add prompt fixtures and network-free tests; preserve existing scripts and beat DSL compatibility

### 9.2 Storyboard and animatic GUI (PR 3)
- [ ] Add a shot board with plan, narration excerpt, thumbnail/contact sheet, duration, route, validation errors and review status
- [ ] Support edit/approve/hold/repair and low-cost preview actions; use existing job store and process-tree cancellation
- [ ] Generate a rough voice-synced animatic from existing beat/scene renderers before expensive final rendering
- [ ] Keep GUI bound to localhost and use existing token/Host/Origin/ID validation

### 9.3 Continuity bible and visual grammar (PR 4)
- [ ] Add topic-level continuity data for palette, character/prop identity, materials, environments, typography and camera conventions
- [ ] Add a constrained shot vocabulary (scale, angle, movement and visual role) and per-lesson diversity checks
- [ ] Add licensed, provenance-tracked reusable character/prop/pose references only after licence review
- [ ] Ensure EN/ES variants share approved visual facts/continuity while allowing appropriate text layout and language-specific timing

### 9.4 Review and prompt evaluation (PR 5)
- [ ] Add shot-level scoring for factual alignment, clarity, composition, motion, continuity, caption-safe layout and language fit
- [ ] Record rejection reasons and before/after prompt benchmark results; extend `vc eval`/review reporting without mixing script and visual scores
- [ ] Add a frozen benchmark covering mechanism, waveform, comparison, character, hand interaction, macro and wide shots
- [ ] Keep owner watch/listen approval before any publish/schedule action

### 9.5 Optional AI video insert pilot (PR 6, gated)
- [ ] After owner authorizes download/install, measure disk/RAM/VRAM and exact artifact licenses, then benchmark FramePack and/or another approved candidate
- [ ] Use short reviewed anchor-image inserts only; never use generated pixels for exact math, labels, captions, diagrams or brand marks
- [ ] Add a separate-vendor venv/adapter, GPU lock, cache key, output validation and provenance sidecar only if benchmark beats existing render routes on cost per approved shot and QA
- [ ] Keep disabled by default; GPU tests marked; no model download, install or purchase before owner permission

### 9.6 Profitability and delivery readiness (PR 7)
- [ ] Track cost/time per accepted shot and approved minute, rejection/retry rate, storage and review effort
- [ ] Add package report of model/asset provenance, license/attribution state and generated-vs-deterministic route
- [ ] Measure EN/ES acceptance, watch-time/retention and platform results after owner-authorized publishing; do not optimize for volume alone
- [ ] Retain privacy defaults and manual owner approval for publishing

Exit criteria: at least one representative lesson improves against the 9.0 baseline on educational alignment and visual craft without increasing unresolved QA/licence issues; visual variety is measurable; preview/review catches defects before final render; all cost and provenance records are inspectable. No default generator changes until the owner approves the results.

## Open questions for the owner
See the Doc and Phase 9 proposal. For Phase 9, owner input is needed for accessible reference clips/frames and a style brief; AI model benchmarking needs separate install/download approval. Defaults taken so far: no Docker yet; legacy `vp` pipeline kept; GUI settings per PC.
