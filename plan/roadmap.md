# Roadmap v2 — automated micro-learning factory

**Version 2.1 · 2026-12-06 · supersedes `architecture.md` §9 (build order) and HANDOFF P2–P10.**
**v2.1:** adds the social-media requirements from `plan/social-media-playbook.md` (Claude Doc: https://claude.ai/artifact/5bHwPDtT5RMpBPZ261eEEp). Items marked 🆕 come from it.
Reference machine: RTX 3070 8 GB, Ryzen 7 5800X, 32 GB RAM, Windows 11.

## 1. What the finished system does

You give a **topic**. With no further input (approval gates exist but are off by default):

1. **Plan:** the agent splits the topic into micro-lessons (one idea each).
2. **Script:** writes each lesson in every selected language (EN + ES now), following **your scripting-guidelines document**.
3. **Voice:** Fish Audio **Drama 3**, one narrator across languages.
4. **Music:** background bed from the configured engine (default **ACE-Step 1.5**).
5. **Animation:** **Manim** by default, or another configured engine (Blender, Motion Canvas, …).
6. **FX:** audio and video effects taken from the **library folder** first, then **found online** with licence provenance, then **generated** with the configured tool.
7. **Edit:** an editable timeline built in **FilmCraft** (or the configured editor), auto-edited.
8. **Export:** an MP4 for every language × format (vertical / horizontal, short / long), keeping the editor project for manual or AI re-editing.

All of it is driven from a **local GUI**: chat with the agent, choose options, watch progress, preview every output.

## 2. Decisions taken (2026-12-06)

| Decision | Choice | Why |
|---|---|---|
| Brain | **Claude** (Claude Code / Agent SDK, running on the Windows PC) for planning and scripts; **local LLM** (Qwen3 via Ollama) as offline fallback | Best scripts; Claude on Windows can also run the pipeline natively, with no click-relay |
| Voice | Fish Audio **Drama 3** Q3_K_S GGUF via audio.cpp, CUDA + CPU experts | Working since 2026-12-06; Community License v1.0 opted in (revenue < US$500k) |
| Music default | **ACE-Step 1.5** (MIT, < 4 GB VRAM, instrumental / BGM) | Commercial-safe, fits 8 GB next to nothing else |
| Music alternatives | Stable Audio 3 Small/Medium (Community License, < US$1M, registration: opt-in); **YuE2 blocked** (weights CC BY-NC 4.0; songs with vocals; 24 GB Linux) | |
| Editor | **FilmCraft** (MIT/Apache-2.0; Windows builds; headless `filmcraft-cli`, MCP server, `.fcproj` projects, own H.264 encoder) | Agent-drivable editor whose project stays editable by hand |
| Formats | Config: `vertical`, `horizontal` or both; `short` (30–60 s) and/or `long` (topic compilation) | |
| Review | **Fully automatic** by default; gates configurable (`after_plan`, `after_script`, `before_export`) | |
| Languages | `en`, `es` now; adding one = a config entry + translated script | |

## 2b. What social media requires (v2.1)

The playbook found that the pipeline makes videos well but lacked what gets them **seen**, keeps them **monetisable** and makes them **improve**. Gaps and where they now live:

| Gap | Priority | Milestone |
|---|---|---|
| Anti-repetition layer (YouTube "generic or repetitive" demonetises the whole channel) | P0 | M2 + M3 |
| Hook engine: first 1–2 s, payoff by ~10 s, no intro cards | P0 | M2 + M3 |
| Fact-check gate (second model + computed maths + sources) | P0 | M2 |
| Visible owner input (creator note, topic curation) | P0 | M6 |
| Per-platform duration profiles (TikTok ≥ 60 s, Reels/Shorts ≤ 180 s) | P1 | M1 config |
| Packaging: titles, descriptions, hashtags, thumbnails, covers, SRT | P1 | M5 |
| Disclosure and audience flags | P1 | M8 |
| API audits (YouTube, TikTok) started early; publish-ready packages meanwhile | P1 | now → M8 |
| Analytics feedback loop | P1 | **M9 (new)** |
| Bilingual distribution (YouTube multi-audio; per-language TikTok/IG) | P1 | M5 + M8 |
| Long-form earlier (YPP 2027 = watch hours) | P2 | M3–M5 |
| Channel identity, community replies, revenue beyond ads, launch plan | P1–P2 | owner + M8 |

## 3. Architecture

```
GUI (local web app)  ── chat · options · queue · previews
        │
Agent layer  ── Claude (primary) / Ollama (fallback) ── tools = pipeline commands only
        │
Orchestrator (pipeline/orchestrate.py) ── job graph, content-hash cache, resumable, GPU lock
        │
Stage adapters (one contract each, engines chosen in config)
  plan → script → voice → music → visuals → fx → timeline → edit/export → qa → archive
        │
Engines: Drama 3 · ACE-Step · Manim · FilmCraft · FFmpeg · …     Library: library/ (+ licence sidecars)
```

**Rules that keep it automatic and safe**

- Every stage reads and writes JSON contracts plus files; no stage knows which engine produced its input.
- Every artefact is keyed by a hash of its inputs, so re-runs redo only what changed (as `voice-manifest.json` does today).
- One GPU job at a time on 8 GB. Drama 3 alone peaks ~7.6 GB, so the scheduler batches by model: all voice, then all music, then renders (mostly CPU).
- The licence gate runs before export and before archive; a failing asset stops that lesson, not the batch.
- The agent calls pipeline commands; it does not get a general shell through the GUI.

### Config sketch (`config/pipeline.json`)

```json
{
  "languages": ["en", "es"],
  "formats": {"orientation": ["vertical"], "duration": ["short"], "short_s": [30, 60]},
  "guidelines": "config/scripting-guidelines.md",
  "brain": {"primary": "claude", "fallback": "ollama:qwen3:8b"},
  "engines": {
    "voice": "drama3", "music": "ace-step-1.5", "visuals": "manim",
    "fx_sources": ["library", "web", "generate"], "editor": "filmcraft"
  },
  "review_gates": [],
  "library": "library/",
  "licence": {"opt_in": ["fish-audio-community-1.0"]}
}
```

### Data contracts per topic

```
topics/<topic>/
  topic.json            topic, audience, languages, formats
  plan.json             lessons[] with id, objective, key visual idea, target length
  lessons/<id>/
    script.<lang>.json  narration segments + on-screen beats + ui strings (current schema)
    voice/<lang>/       sNN.wav + voice-manifest.json
    music/              bed.wav + cue sheet
    visuals/<lang>/<format>/   renders
    fx/                 chosen SFX / overlays + provenance.json
    timeline.<lang>.<format>.json   engine-neutral edit list
    edit/<lang>.<format>.fcproj     FilmCraft project (kept for manual/AI editing)
    out/<id>-<lang>-<format>.mp4    exports + report.json
  licences.json         every asset, verdict, source
```

## 4. Milestones

Each milestone ends with something runnable from one command (later, one GUI button).

### M0 — First automated Short ✅ (2026-12-06)
`projects/fourier-30s`: Drama 3 voice (EN+ES), timing fit, Manim render, mix, licence check from `MAKE fourier-30s.bat`.

### M1 — Pipeline core ✅ (2026-12-06)
**Status:** `pipeline/vc.py` + `pipeline/core/` (config, content-hash cache, GPU lock, stages voice → timing → visuals → assemble → deliver → licence, per-stage logs, `out/report.json`). Fourier migrated to `topics/fourier/`. Channel narrators in `library/voices/<lang>/`. Run: `BUILD fourier.bat` (or `vc.bat build topics\fourier`). **Done criterion met 2026-12-06 23:43:** EN + ES rebuilt from config in 0.7 min with voice cached; Spanish now from a native narrator. Equations share `library/tex-cache`; MiKTeX installed for new ones.
Deferred: audio.cpp server mode. Batch mode already loads Drama 3 once per lesson × language; revisit when lessons per run grow (M7).

- `config/pipeline.json` + engine registry; stage contracts in `pipeline/schemas/`.
- Port the fourier runner into `orchestrate.py` stages: `voice`, `visuals`, `assemble`, `deliver`.
- Content-hash cache for every stage; resumable runs; GPU lock; per-stage logs and `report.json`.
- **audio.cpp server mode** for Drama 3 (`audiocpp_server`): load the model once per batch instead of once per call (today ~95 s load vs ~11 s per line).
- 🆕 `formats.platform_profiles` (shorts, reels, tiktok, youtube_long) and a `distribution` block in config; validators use them.
- **Done when** `orchestrate.py run topics/fourier` rebuilds the Fourier Short in both languages from config.

### M2 — Brain: topic → lessons → scripts
**Status (2026-12-07): M2 feature-complete, waiting for a real-model run on the PC.** Added: series and pillars (`config/series.json`, Sinwave: waves, filters, dynamics, space, digital, theory); search demand from YouTube suggestions (`brain/research.py`, cached, offline-safe); scored backlog (`vc backlog`, `vc new --next`, GUI "Ideas people search for"); computed maths checks (`brain/facts.py`: every derived number recomputed, `facts.json` per lesson); channel glossary EN->ES (`config/glossary.json`, `brain/glossary.py`: passed to the Spanish writer, checked, new terms proposed in topic.json). Tested with a scripted model. Done-when still to prove: one topic, 5 lessons x EN+ES passing without edits.
**Earlier (2026-12-06): first version built, untested against a real model.** `vc plan "<topic>"` → `topics/<slug>/plan.json` (lessons + variation per lesson); `vc write topics/<slug>` → `script.<lang>.json` per lesson: writer (3 hooks, length budget from the platform window), rule validator with up to 3 revisions, fact-check by a second model (`review.en.json`, sources), native Spanish writer; `vc check` runs the rules alone. Code: `pipeline/brain/`. Backends in order: Claude Code CLI on the PC → Anthropic SDK (only if a key is already in the environment) → Ollama. Still to do: computed maths checks, searchable-topic research, glossary building, GUI hooks.
- Ingest **your scripting-guidelines document** into a checklist the writer and a reviewer pass both use.
- Planner: topic → `plan.json` (micro-lessons with one objective each).
- Writer: per lesson, `script.en.json` then each other language (written natively, not word-for-word; glossary for terms).
- Validators: schema, words-per-second vs target length, guideline checklist (LLM reviewer), banned claims.
- Claude primary; Ollama fallback when offline or over budget.
- 🆕 **Hooks:** 3 hook variants per lesson, scored; the opening line states the surprise, result or question.
- 🆕 **Fact-check pass** by a second model; numeric/maths claims computed and stored in `facts.json` for the scene; sources list per lesson.
- 🆕 **Variation picker:** chooses hook style, layout, accent, pacing, music mood per lesson; never repeats the last combination per account; similarity check vs recent uploads.
- 🆕 Planner favours searchable questions (search suggestions, comments) over syllabus order; series and pillars from config.
- **Done when** one topic yields ≥ 5 lessons × 2 languages that pass validation without edits.

### M3 — Visuals that generalise
**Status (2026-12-07, afternoon): done-when met in test.** Five unrelated topics (sine wave, major chord, compressor, photosynthesis, compound interest) rendered from beats alone, no scene code. Added: `keyboard` (piano keys lit for theory) and `diagram` (boxes + arrows, stacks vertically on phones) beats; `manim` free-form fallback, allow-listed code checked before it runs (`visuals/freeform.py`); layout pre-check (`visuals/preflight.py`, Manim dry run, a few seconds) feeding the writer's revision loop. Still open: map and code beats (not needed for Sinwave yet), frame checks on the final render beyond QA's black/freeze checks.
**Earlier (2026-12-07): beat DSL v1 built and render-tested (Linux, Manim 0.22.1).** `pipeline/visuals/lesson_scene.py` renders 10 beat types (statement, equation, plot, sum_of, bars, compare, steps, number, timeline, keep) in brand colours, with burned captions, variation (accent, pacing, layout) and a fallback when a beat fails. `pipeline/visuals/beats.py` checks beats inside the writer's revision loop (types, fields, safe expressions). Lessons without their own `scene.py` use it automatically. Still to do: render-and-inspect loop (frame checks), horizontal layout polish, more beats (diagram, map, code), free-form Manim fallback.
- A **visual-beat DSL** the writer emits (e.g. `plot(f)`, `decompose(f, parts)`, `equation(tex)`, `compare(a, b)`, `timeline(...)`), compiled to Manim from a template library.
- Free-form fallback: the agent writes Manim code, renders, grabs frames, checks them (layout, safe areas, overflow), fixes, up to N tries.
- Layout presets per format (9:16, 16:9) and per language (text length).
- 🆕 Hook-first scenes (open mid-action, key visual by ~10 s), burned-in captions on vertical, loop-friendly last frame, several layout/motion presets for variation.
- 🆕 Long-form: stitch related lessons into 8–15 min chapters (16:9) earlier rather than later.
- Engine slot for Blender / Motion Canvas later (old P2 plates live here).
- **Done when** 5 unrelated topics render with no hand-written scene code.

### M4 — Audio: voice, music, FX
**Status (2026-12-07): built, waiting for the first full run on the PC.** Voice check: faster-whisper hears every line after Drama 3; a take below 0.85 word match is re-voiced with a new seed (up to 2 retakes), the best take is kept, lines that never pass flag the spot-check (`voice-check.json`). Music: ACE-Step 1.5 installed and tested (20 s bed). FX: library index with tags and licences (`vc library index|find`, `library/index.json`), script cues (`"sfx"` per segment) on top of beat transitions, library first then built-in one-shots, CC-BY credits added to descriptions. Not built: Stable Audio SFX generation (needs Stability registration; opt-in).
- Voice: Drama 3 server, narrator anchor per channel, per-language checks (ASR word-error vs script; regenerate bad takes).
- Music: **ACE-Step 1.5** instrumental beds sized to the lesson, sidechain-ducked under voice; Stable Audio 3 as opt-in engine.
- FX: `library/` first (all royalty-free, owner-declared in `library/LICENCE.json`), indexed by tags; then **one-shot generation with Stable Audio 3 Small SFX** (opted in; register with Stability); then web search with provenance (old P8).
- Voice per language: **one native narrator anchor per language** (`voice/<lang>/anchor.wav`); never clone across languages, which carries the source accent.
- Mix: −14 LUFS shorts / platform targets, true-peak ceiling (current `mux.py` logic).
- **Done when** a lesson gets voice + music + 3 SFX automatically and passes loudness and licence checks.

### M5 — Edit & export with FilmCraft
**Status (2026-12-07, 15:42): working on the PC with filmcraft-cli 0.21.1** (FILMCRAFT TEST.bat: new project, 1080x1920 sequence, import, V1 + audio stems placed by item id, markers, caption track, export 1080x1920 30 fps with audio). Done-when left: open a real lesson's edit/lesson.fcproj in FilmCraft by hand. Earlier note: **pipeline side built; FilmCraft command names wait for the one-time probe.** Assemble now also writes stems (voice, demos, sfx, music at the master's gain; they sum to the master within the limiter) and an engine-neutral `timeline.json`. New stage `edit`: timeline -> `edit/script.jsonl` -> `edit/lesson.fcproj` through filmcraft-cli (`engines/filmcraft.py`), never blocking delivery; FilmCraft export is opt-in (`engines.editor.filmcraft.export_with_filmcraft`). Command ids come from `FILMCRAFT PROBE.bat` -> `config/filmcraft-commands.json`. Package: non-primary languages get `<lesson>-<lang>.audio.m4a` for YouTube multi-language audio. Packaging generator: done in M8 phase A.
- `timeline.json` (engine-neutral) → `.fcproj` via `filmcraft-cli` (headless); captions, titles, transitions, music fades.
- Export every language × format with FilmCraft's H.264 encoder; FFmpeg assembler kept as fallback.
- Optional AI auto-edit pass through FilmCraft's MCP tools.
- 🆕 **Packaging generator:** per language × platform title, description (sources + disclosure line), 2–3 hashtags, SRT captions, cover frame, long-form thumbnail (brand system).
- 🆕 Spanish audio exported as a separate stem for YouTube multi-language audio.
- **Done when** each lesson leaves an `.fcproj` that opens in FilmCraft and MP4s that match it.

### M6 — GUI
**Status (2026-12-07): feature-complete, to be used on the first real topic.** Live stage progress per lesson x language (from stage stamps and logs, so builds started from .bat files show too); lesson detail panel: final mix, animation-only render and FilmCraft export players, every script line with its voice take, ASR score and retake, audio demos, music bed and the four stems, script/QA/fact-check/maths results, sources; click a stage to rerun it for that lesson and language (shift-click: its log); Open in FilmCraft. Earlier: chat assistant that turns a 'NEW TOPIC' line into a job, length presets, platform picker, backlog ideas, spot-check queue with thumbnails, Postiz buttons. Done-when to prove: one topic from the chat box to previewed MP4s without leaving the GUI.
- Local web app on the PC (backend: the orchestrator's API; frontend: chat + panels).
- Chat with the agent (Claude / local); options for languages, formats, engines, gates.
- **Recommended-length dropdown** from `config/pipeline.json` → `formats.gui_duration_presets`: Short ~60 s (40–90), Hook clip 20–40 s, Micro-lesson 3–6 min, Topic compilation 12–15 min (chapters ≤ 6 min, max 20). Each option shows its evidence source.
- 🆕 Platform profile picker (Shorts / Reels / TikTok / YouTube long) and a per-series **creator note** field; topic queue the owner curates.
- 🆕 **Spot-check queue:** videos chosen by `publishing.spot_check` wait for the owner's approve / fix / reject; approved ones move to the publish queue.
- Queue and live progress per lesson and stage; preview player for MP4s and intermediate artefacts (script, voice, music, frames); regenerate one stage of one lesson.
- **Done when** a topic goes from the chat box to previewed MP4s without leaving the GUI.

### M7 — Scale and QA
**Status (2026-12-07, evening): built.** Overnight queue (`vc batch add|run|list`, `data/queue.json`, second pass retries failures), `OVERNIGHT.bat` + `SCHEDULE OVERNIGHT.bat` (00:30 daily, stops by 07:30), transient errors retried after 30 s and 120 s, `data/metrics.jsonl` (stage times, retries, Claude tokens), GUI Overnight queue and Throughput cards. Every brain call now logs to `topics/<slug>/logs/write.log`.
- Batch topics; nightly runs; retries with backoff.
- Automatic QA gates: ASR vs script, loudness, black/frozen frames, caption safe areas, duration bounds, licence.
- Throughput metrics (lessons per hour on the 3070) and cost tracking for Claude usage.
- Old P7 (higher hardware tiers) folds in here: the same config on a bigger GPU or a rented one.

### M8 — Publishing (opt-in)
**Status (2026-12-07): phase A built.** Stage `package` writes `out/publish/<lesson>-<lang>/` (mp4, .srt, cover.jpg, title, description with sources + disclosure, hashtags, package.json with YouTube fields and flags); `out/publish/SPOT-CHECK.md` lists what to review (`publishing.spot_check`). The writer now also produces `packaging` (title, description, hashtags) per language.
- 🆕 Phase A (works now): **publish-ready packages** per video × platform (mp4, cover, title, description, hashtags, .srt, `flags.json`) in `out/publish/<platform>/`.
- 🆕 Phase B (after audits): YouTube Data API (`videos.insert`, multi-language audio, playlists, `publishAt`, `selfDeclaredMadeForKids`, `containsSyntheticMedia`), TikTok Content Posting API (AI label), Instagram Graph API (professional account).
- 🆕 Disclosure defaults: AI label on IG/TikTok, description disclosure line everywhere, YouTube synthetic flag only for imitated real people; auto-dubbing off.
- 🆕 Comment inbox in the GUI: drafted replies for owner approval; pinned-comment templates.
  **Comment inbox built (2026-12-07):** `vc inbox fetch|list|send`, GUI Comments card in Spot-check. Fetches new YouTube comments, the brain drafts a reply or marks it needs-you or skip; nothing is posted until you approve each reply. Needs `vc analytics auth`.

### M9 — Analytics loop 🆕
- Daily stats per video (YouTube Analytics API, TikTok and Instagram insights) into a local SQLite DB.
- Metrics: viewed vs swiped away, retention curve, AVD, % viewed, shares/saves/comments, traffic sources, search terms.
- Weekly summary feeds the brain (topics, hook styles, lengths, variation weights); GUI dashboard.
- **Done when** a weekly report changes the next week's plan without manual input.

**Status (2026-12-07): M9 built, waiting for published videos.** `vc analytics pull|report|auth`: Postiz post analytics for every connected platform plus, after `vc analytics auth`, YouTube retention (% viewed, view duration). Stored in `data/analytics.sqlite`. Weekly report (`data/reports/week-*.md`, GUI Analytics tab) scores each video against its platform median and moves series and variation weights half way toward the evidence (0.7 to 1.3, at least 3 videos). The backlog and the variation picker read `data/analytics-weights.json`, so next week's plan changes without manual input. `OVERNIGHT.bat` pulls nightly and reports on Mondays.

## 5. Old task list → new home

| Old | Now |
|---|---|
| P1 licence pass | done; extended with YuE2, ACE-Step 1.5, Stable Audio 3, FilmCraft |
| P2 Blender plates | M3 engine slot |
| P3 edit assembly | M5 (FilmCraft) |
| P4 marker hotkey / OBS | backlog — only for screen-recorded lessons |
| P5 ACE-Step | M4 (now ACE-Step **1.5**) |
| P6 first video | M0 done |
| P7 tier testing | M7 |
| P8 asset fetcher | M4 FX sources |
| P9 delivery | M5 export + M8 publishing |
| P10 skill install | M2 (agent tools) |

## 6. Owner inputs

| Item | Status |
|---|---|
| Scripting guidelines | **Done 2026-12-06:** `config/scripting-guidelines.md` (v1, simple; machine-checkable header) |
| Library folder | **Done:** `F:\projects\video creator\library\` with licence sidecars (`library/README.md`) |
| FX / music tools | **In config:** FL Studio (CLI render to verify), SoundCraft (scriptable, MIT/Apache), VST3/CLAP plugins with licence verdicts (`config/pipeline.json` → `tools`) |
| Brand kit | **Proposal:** `plan/brand-direction.md` (navy + amber, Inter / Atkinson Hyperlegible, motion and sound rules). Final name, logo, accent: owner, later |
| Social-media playbook | **Done 2026-12-06:** Claude Doc + `plan/social-media-playbook.md` |
| Channel identity | **Owner:** name, handles (EN + ES) on YouTube, TikTok, Instagram; avatar, banner |
| API audits | **Owner, start now:** Google Cloud project + YouTube API audit form; TikTok developer app + Content Posting audit; Instagram professional account |
| Stability registration | **Owner:** before the first published video with Stable Audio 3 SFX |
| Human role at publishing | **Decided 2026-12-06:** production fully automatic; owner curates topics and spot-checks before publishing (first 3 per series, 20 % sample, anything flagged) — `publishing.spot_check` |
| Lesson length | **Researched:** `plan/duration-research.md` → short ~60 s (40–90), micro 3–6 min, long chapters ≤ 6 min |

## 7. Risks

| Risk | Mitigation |
|---|---|
| 8 GB VRAM: models cannot co-reside | batch by model; unload between stages; ACE-Step < 4 GB |
| Drama 3 GGUF is a community port (untested on 8 GB by its authors) | ASR check per line; S1-mini/Kokoro as emergency fallback (non-commercial / commercial respectively) |
| LLM-written Manim breaks or looks wrong | DSL + templates first; render-and-inspect loop second |
| FilmCraft is young (0.17) | engine-neutral timeline; FFmpeg fallback exporter |
| Licence drift on any engine | gate at export and archive; quarterly re-read |
| Claude usage cost at volume | local fallback; cache everything by hash |
| 🆕 Channel demonetised as repetitive / mass-produced | variation picker, fact-check, visible owner input, sane cadence (1–2/day/platform) |
| 🆕 API uploads stuck private | publish-ready packages until audits pass |
| 🆕 YPP thresholds rise 2027-02-01 | long-form earlier; pool ES views via multi-language audio |

<!-- overnight-2026-12-07 -->
### Status update 2026-12-07 (overnight)
- M3: live audio visualizers, citation line, layout inspection, horizontal layout fixes.
- M4: audio demos (recipes), music bed (ACE-Step adapter + procedural fallback, ducking, demo gaps), transition effects.
- M6: GUI v1 (`GUI.bat`); publishing through Postiz (`vc publish`); thumbnails through ComfyUI (`vc thumbs`).
- M7: QA stage v1 (ASR needs `faster-whisper`).
- Next: first real ACE-Step run on the PC; GUI chat through Claude CLI on the PC; FilmCraft export (M5); analytics (M9).
