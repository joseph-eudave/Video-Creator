# Features

Format and rules: `README.md`. Detail for each feature lives in `HANDOFF.md` and the module docs it points to.

## In progress / on a branch

### Editor tab: waveform selection, change script/voice/animation/effects in words
- Date: 2026-12-19
- Status: waiting on review (`feat/video-editor-tab`, PR #15, stacked on PR #14)
- Owner: Claude (built), Joseph (merge)
- Detail: GUI tab Editor + `vc edit ask` / `vc edit apply`. wavesurfer.js 8.1.2 (BSD-3-Clause) vendored in
  `pipeline/gui/static/vendor/`. Proposals in `lessons/<l>/edits/`; apply redoes only the changed scenes.
  Also in this PR: 16:9 copies scene by scene (`clips-h/`), FilmCraft swap fixes from the real-app test.

### Sound library: free recorded effects picked before Stable Audio
- Date: 2026-12-20
- Status: waiting on review (`feat/sfx-library`, stacked on `fix/sfx-harsh-chime`)
- Owner: Claude (built), Joseph (listen, merge)
- Detail: 742 CC0 / royalty-free sounds in `library/sfx/packs/` (Wyzowl SFX Kit, five Kenney packs, four
  OpenGameArt UI packs, OpenGameArt CC0 ambiences, Sonniss GDC 2026 part 5), each with a licence sidecar;
  `vc library sources | import | credits`; `library/sfx/CREDITS.md`. The sfx stage takes a fitting library sound
  first (length, harshness, no wrong-answer sounds), lines up its peak with the cut, and asks Stable Audio 3
  only for tags with nothing fitting (`audio.sfx.sources: library`). Code `pipeline/sound/sfximport.py`,
  `sfxlib.py`; tests `tests/test_sfx_library.py`; guide `pipeline/sound/SFX_LIBRARY_GUIDE.md`.

### output/: videos ready to upload
- Date: 2026-12-19
- Status: waiting on review (`feat/output-folder`, PR #16)
- Owner: Claude (built), Joseph (merge)
- Detail: `core/outbox.py`, called at the end of `build()`; `vc output`; GUI setting and "Ready to upload"
  button; `vc thumbs` refreshes the thumbnail copy. Tests `tests/test_output_folder.py`.

### Video editor: scene-by-scene render, redo one scene, FilmCraft clip swap
- Date: 2026-12-18 (opened) / 2026-12-19 (last update)
- Status: waiting on review (`feat/video-editor`, PR #14)
- Owner: Claude (built), Joseph (merge)
- Detail: `core/segclips.py`, `core/editor.py`, `vc edit`, scene board buttons, `engines/filmcraft.update_edited`.

### Web sources for local models
- Date: 2026-12-18
- Status: waiting on review (`feat/local-web-sources`)
- Owner: Claude (built), Joseph (merge)
- Detail: `vc research`, `vc new --research` (ddgs or SearXNG), quotes checked against their page.

### Hardware monitor per stage
- Date: 2026-12-11
- Status: waiting on review (PR #10 `feat/run-monitor`)
- Owner: Joseph (merge or close)
- Detail: GPU/CPU/RAM log joined with stage timings.

## Planned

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
