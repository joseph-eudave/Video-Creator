# Features

Format and rules: `README.md`. Detail for each feature lives in `HANDOFF.md` and the module docs it points to.

## In progress / on a branch

### Web sources for local models
- Date: 2026-12-18
- Status: waiting on review (`feat/local-web-sources`)
- Owner: Claude (built), Joseph (merge)
- Detail: `vc research`, `vc new --research` (ddgs or SearXNG), quotes checked against their page.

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
