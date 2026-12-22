# Features

Format and rules: `README.md`. Detail for each feature lives in `HANDOFF.md` and the module docs it points to.

## In progress / on a branch

### Topics scheduler: queue a batch of scripts per topic, with custom instructions and a start time
- Date: 2026-12-22
- Status: waiting on review (branch `feat/topic-scheduler`, PR to main; not merged)
- Owner: Claude (built), Joseph (merge)
- Detail: GUI tab **Topics**: pick a topic from the list (or type one), set scripts per batch, languages, guide,
  style, length and custom instructions (up to 1500 characters), start now or at a time, Preview or Queue. A batch is
  one GUI job `vc new ... --scripts-only --slug <topic>-batch-N`: plan + write + fact-check, nothing voiced or
  rendered. List: `config/topic-catalog.json` (Sinwave Topic 1 and 2 with their briefs in `config/topic-briefs/`,
  sine wave, Fourier, high-pass filter, plus "My topics" saved from the GUI) + every `topics/*/topic.json` + the
  `config/series.json` seeds; finance/health/legal/political topics are listed but refused. Queue: the GUI job queue
  gets a start time per job (`after` column, `Store.set_after`, `/api/job_after`); Queue & progress shows it.
  MCP `vc-review`: `topic_list`, `topic_batch` (preview by default), `topic_batches_waiting`,
  `get_step_card('topic_scheduler')`. Code `core/topic_schedule.py`; step card and guide
  `core/TOPIC_SCHEDULER_STEP_CARD.md`, `TOPIC_SCHEDULER_GUIDE.md`; tests `tests/test_topic_scheduler.py`.

### Retention and authenticity: owner input, cold open, series format, disclosure, making-of, analytics, long-first
- Date: 2026-12-21
- Status: done (PR #21, merged into main on 2026-12-21)
- Owner: Claude (built), Joseph (merge)
- Detail: from `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md`.
  1. Owner input per lesson (`core/owner_input.py`, `vc owner`, GUI review pane); publishing holds a lesson
     without it (`publishing.owner_input_required`).
  2. Joseph's cloned voice as narrator once he approves (`vc narrator --approve/--revoke`, writes
     pipeline.local.json only).
  3. Cold open: the first beat is on screen at frame 0 (`hooks.cold_open`), frame-0 autocheck
     (`first_frame_min_content`) and a sound-off rubric question; spoken hook limit 3 s everywhere.
  4. One format per series (`config/series.json` "format"); variation only picks accent and music mood;
     `brain/similarity.py` compares each plan with the last 20 published lessons (`vc similar`).
  5. Making-of record per exported video (`output/<topic>/making-of/`), About text and behind-the-scenes page
     in `docs/channel/`.
  6. Analytics: views at hour 6 and 24 (`vc analytics snapshot`), hits at 3x the channel median, plan hints.
  7. Long 16:9 lesson as the default (`youtube_mid`, preset `long-first`); packages record `youtube_format`;
     READY.md lists the Shorts to cut; `vc shorts <topic> --all-lessons`.
  8. AI-use box decided per video (`publish/disclosure.py`: cloned voice, realistic inserts, AI music as the
     focus); sensitive topics refused at planning.
  9. YouTube Shorts length follows the story (15 s to 3 min); TikTok keeps its 60 s minimum.

### output/: every final export lands there, whatever made it
- Date: 2026-12-20
- Status: done (merged into main on 2026-12-21)
- Owner: Claude (built), Joseph (merge)
- Detail: one shared function `outbox.place()`. Deliver stage copies the video at once (full builds,
  `--stage deliver`, Editor tab re-exports); end of build adds thumbnail, QA flags, package status; `vc compile`
  (`long-<lang>.mp4`), `vc shorts` (`shorts/`), `vc output <topic> --file` for hand-run/one-off/test renders, the
  legacy `projects/fourier-30s/mux.py`, MCP tool `export_video`. Nothing held back: READY.md says "do not upload
  yet", "look closely (flagged)" or "TEST render". Step card `pipeline/core/OUTPUT_STEP_CARD.md`, guide
  `OUTPUT_GUIDE.md`. Tests `tests/test_output_folder.py` (29).

### Web sources for local models
- Date: 2026-12-18
- Status: done (merged into main on 2026-12-21)
- Owner: Claude (built), Joseph (merge)
- Detail: `vc research`, `vc new --research` (ddgs or SearXNG), quotes checked against their page.

### Hardware monitor per stage
- Date: 2026-12-11
- Status: waiting on review (PR #10 `feat/run-monitor`)
- Owner: Joseph (merge or close)
- Detail: GPU/CPU/RAM log joined with stage timings.

### Phase 9 shot plan, animatic, continuity bible and shot checks (by hand, one test)
- Date: 2026-12-20
- Status: waiting on owner (test topics only; `test/room-acoustics-phase9` merged into main on 2026-12-21)
- Owner: Claude (built), Joseph (decide what moves into the pipeline)
- Detail: `topics/test-claude-room-acoustics-es-phase9/PHASE9.md`. Not in `pipeline/` yet; no tests added
  because no pipeline behaviour changed.
## Planned

### Authenticity and retention changes (from the Shorts / inauthentic-content research)
- Date: 2026-12-20
- Status: proposed; waiting on owner (pick which to build)
- Owner: Joseph (decision), then Claude
- Detail: nine ranked changes (owner input per lesson, own-voice narrator, first-frame hook, series format +
  content similarity check, proof-of-process record, analytics loop, long-form first, disclosure rule, Shorts
  length). List in `docs/worklog/PENDING.md`, reasons in
  `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md`.

### Shot-directed educational video studio
- Date: 2026-12-20
- Status: roadmap drafted; waiting on owner review
- Owner: Joseph
- Detail: Phase 9 in `plan/roadmap-v3.md` breaks this into seven PR-sized stages. Full proposal: `plan/proposal-educational-video-pipeline.md`. Model benchmarking remains separately gated on owner approval.

### Optional AI-generated video inserts
- Date: 2026-12-20
- Status: research complete; benchmark not started
- Owner: Joseph (download/install decision)
- Detail: see `plan/research-open-source-ai-video-generators.md` (24 workflow/tool/skill references added 2026-12-20). Candidate evaluation: FramePack first, Wan 2.2 TI2V-5B next; keep the current deterministic Blender/Manim render as the source for exact teaching visuals. Requires owner approval before any install or model download and a licence check for exact weights.

### Local-model parity: scene-by-scene writing, model profiles, retrieved examples
- Date: 2026-12-18
- Status: waiting on owner (go-ahead)
- Owner: Claude after Joseph's yes
- Detail: `plan/local-models-parity.md` on `eval/local-models-es`.

### Thumbnails with a local image model
- Date: 2026-12-19 (last update)
- Status: dropped for now (owner chose cover-frame thumbnails; see `PROCESS.md`)
- Owner: Joseph
- Detail: `publish/thumbs.py`, `engines/comfy_images.py`. Would also unlock the `illustration` beat.

### 3D from reference images in the pipeline
- Date: 2026-12-19
- Status: open
- Owner: Claude
- Detail: `tools/vc3d` exists (Sand3D models from real references); wire it into the video build.

### sinwav.es site
- Date: 2026-12-19
- Status: open, low priority (social media first)
- Owner: unassigned

## Built and merged to main (most recent first)

| Date | Feature | Where |
|---|---|---|
| 2026-12-20 | Hardware monitor per stage (GPU/CPU/RAM log joined with stage timings) | PR #10, merged 2026-12-20 |
| 2026-12-20 | `output/`: finished videos that passed their checks, ready to upload (`vc output`) | PR #16, merged 2026-12-20 |
| 2026-12-20 | Narrators: recorded voice per language, import or replace a take, 10 s samples in the GUI | PR #20, merged 2026-12-20 |
| 2026-12-20 | Sound library: free recorded effects in `library/sfx`, picked before Stable Audio | PR #19, merged 2026-12-20 |
| 2026-12-20 | Sound effects: harsh-take check, warm chime prompts, chime 3 dB lower | PR #18, merged 2026-12-20 |
| 2026-12-20 | Sound effects: Stable Audio 3 asked for whole seconds; noise takes refused | PR #17, merged 2026-12-20 |
| 2026-12-20 | Editor tab, 16:9 copies scene by scene, FilmCraft swap tried in the real app | PR #15, merged 2026-12-20 |
| 2026-12-20 | Video editor: scene-by-scene render, narrator per video, redo one scene, FilmCraft clip swap | PR #14, merged 2026-12-20 |
| 2026-12-19 | Publishing never sends a post twice after an unclear answer; one `vc publish` at a time (`--clear-pending`) | `bec1e86`, merged 2026-12-19 |
| 2026-12-19 | Worklog for agents (`docs/worklog/`) | `docs/worklog`, merged 2026-12-19 |
| 2026-12-19 | Token-efficient output rules in CLAUDE.md | PR #13 |
| 2026-12-18 | Deterministic beat repairs for local-model 3D videos; GUI style kept through a queue edit | PR #12, `visuals/beats.py`, `visual_gate.py` |
| 2026-12-18 | Animation style picker (3D default, 2D, Manim); visuals stage stops instead of rendering text slides; `vc visuals-report` | `pipeline/visuals/STYLE_GUIDE.md` |
| 2026-12-18 | vc3d: 3D models from real reference images | `tools/vc3d` |
| 2026-12-18 | Voice cleaner comparison kit | `tools/voice-cleaners` |
| 2026-12-17 | Review loop, fact list gate, word cues, beat grid, house rules (MCP server `vc-review`) | `pipeline/review/` |
| 2026-12-17 | Toolbox v2: topic guides, anchor object, icons, photos, Blender, EffectCraft | PR #11 |
| 2026-12-16 | SFX from Stable Audio 3 Small-SFX, no repeated file in a video | `pipeline/sound/SFX_GUIDE.md` |
| 2026-12-14 | Voice clean stage (Resemble Enhance), queue pause on Claude plan limit, local-only mode, live panels on OpenGL, demo levels, GUI tunnel guard | HANDOFF 2026-12-14 |
| 2026-12-13 | HDRI lighting, Surge XT synth demos, `score` beat, TRELLIS.2 `vc trellis`, word-by-word captions, `illustration` beat, scene board, `vc new --from`, brand kit, long video to Shorts, progress popup, queue editing, `vc resume`, `assembly` beat | HANDOFF 2026-12-13 |
| 2026-12-12 | GPU voice, NVENC encode, OpenGL toggle, ffmpeg from PATH | `feat/gpu-voice-and-nvenc` |
| 2026-12-10 | Roadmap v3 phases 0-8: safety, config/CI, structured brain + eval, captions/landscape/long-form, voice fallback, OTIO export, GUI jobs, publishing privacy, two PCs | PR #1-#9, `plan/roadmap-v3.md` |
