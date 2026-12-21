# Pending work

Format and rules: `README.md`. Newest first within a section.

## Running now

### Topic 1 (sound-is-a-wave) EN + ES render, Claude brain only
- Date: 2026-12-19
- Status: in progress
- Owner: Claude (Claude Code)
- Detail: `topics/sound-is-a-wave`, five lessons, English and Spanish. The brain is Claude only (no local model).
  ES scripts and reviews are being written into each lesson folder (`script.es.json`, `review.es.json`). The EN
  videos were built on 2026-12-14 and sent as 720p review copies (`.zwork/review/topic1-0*`). Known open point:
  lesson 2 still never says A4 = 440 Hz is a convention. Do not start another GPU job on this PC while it runs
  (`.zwork/gpu.lock`, `.zwork/gpu.who`).

## Waiting on the owner (Joseph)

### Spot-check the videos before anything is scheduled
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: nothing gets scheduled or posted until Joseph has watched the Topic 1 videos (EN and ES). Agents must
  not call `vc publish` without `--dry-run` until he says yes. 2026-12-19: all 10 are in
  `output/sound-is-a-wave/` (with 16:9 copies and thumbnails); `READY.md` there marks 8 as "look closely".

### Postiz: Cloudflare tunnel token, account, API key, platform sign-ins
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: Postiz already runs in Docker on this PC. Still to do, all by Joseph: paste the Cloudflare tunnel token
  (`SETUP POSTIZ.bat`, tunnel `postiz` -> `postiz.sinwav.es`), create the Postiz account, copy the Public API key
  into `POSTIZ_API_KEY`, and sign in YouTube, TikTok and Instagram in Postiz. Steps: `plan/postiz-cloudflare-setup.md`.
  Also: turn on auto-renew for sinwav.es at Regery (expires 2027-12-01).

### Local-model parity plan (scene-by-scene writing)
- Date: 2026-12-18
- Status: waiting on owner (go-ahead)
- Owner: Joseph to approve, then Claude
- Detail: ranked plan in `plan/local-models-parity.md` (branch `eval/local-models-es`). Top item: code owns the
  script structure; the model writes 2-3 segments per call against a word budget, and a revision returns only the
  failing segments. Then per-model profiles and retrieved examples of good segments. Do not start before he says go.

### Older owner checks from HANDOFF.md "Next"
- Date: 2026-12-10 / 2026-12-15
- Status: waiting on owner
- Owner: Joseph
- Detail: run `python -m pytest` and one short build on Windows; optional Qwen3-TTS fallback venv; open one
  `edit/lesson.otio` in Kdenlive; GUI Cancel test (no ffmpeg/Manim left in Task Manager); second-PC setup from
  `plan/two-pcs.md`; `vc eval --lang en es` baseline (roadmap Phase 2). Set `publishing.privacy` to public only
  when he wants videos live.

## Waiting on review / merge (agents never merge to main)

### Every final export lands in output/ (`feat/output-every-export`)
- Date: 2026-12-20
- Status: waiting on review (PR opened on 2026-12-20, not merged; based on PR #16's branch, merge #16 first)
- Owner: Claude (built), Joseph (merge)
- Detail: owner's ask: "newly exported video outputs, the ones ready to publish, should be on the main output
  folder". All writers of a final video go through `core/outbox.py`; see FEATURES. Today's two Phase 9 test videos
  were copied to `D:/projects/Video-Creator/output/test-claude-room-acoustics-es-phase9/` and
  `.../test-lmstudio-room-acoustics-es-phase9/` (marked TEST; the LM Studio one also "look closely"). The MCP test
  is skipped on Firebat (the `mcp` package is not installed in the system Python or `tools/.venv`).

### Main checkout's topics/ and output/ are in the Recycle Bin
- Date: 2026-12-20
- Status: waiting on owner
- Owner: Joseph
- Detail: at 17:11-17:12 every folder in `D:/projects/Video-Creator/topics/` (about 50 topics, Topic 1 and both
  Phase 9 tests included) and the files in `output/sound-is-a-wave/` were sent to the Windows Recycle Bin (a shell
  delete, not a script: pytest and `shutil` never use the Recycle Bin). Nobody restored them. If it was not on
  purpose, restore them from the Recycle Bin (select them, "Restore"); git still has the tracked script files,
  but the renders (`out/`, `build/`) exist only there. The Phase 9 copies in `output/` were read from the Recycle
  Bin without restoring anything.

### output/ folder for videos ready to upload (`feat/output-folder`)
- Date: 2026-12-19
- Status: waiting on review (PR #16, not merged)
- Owner: Claude (built), Joseph (merge)
- Detail: `pipeline/core/outbox.py` copies every finished video that passed its checks to
  `output/<topic>/<lesson>-<lang>.mp4` with `-h.mp4` and `-thumb.png`, and writes `READY.md`. Setting `output`
  (GUI Settings), `vc output [topic]`. Topic 1's 10 videos are already copied to
  `D:/projects/Video-Creator/output/sound-is-a-wave/`. Until the merge, git in the main checkout lists the
  thumbnails and READY.md in output/ as untracked: do not commit them. HANDOFF 2026-12-19 "output/".

### Video editor (`feat/video-editor`)
- Date: 2026-12-18
- Status: waiting on review (PR not opened yet)
- Owner: Claude to open the PR when asked; Joseph merges
- Detail: scene-by-scene render (`core/segclips.py`), narrator per video, redo one scene (+ the other language),
  FilmCraft clip swap that keeps hand edits. Tests `tests/test_video_editor.py`. Not tried with the real FilmCraft
  CLI. Landscape copies still render whole.

### Web sources for local models (`feat/local-web-sources`)
- Date: 2026-12-18
- Status: waiting on review (not merged)
- Owner: Joseph
- Detail: `vc research`, `vc new --research`, LM Studio `web-search` MCP (`tools/setup_lmstudio_web.ps1`).

### Local-model eval (`eval/local-models-es`)
- Date: 2026-12-18
- Status: waiting on review (not merged)
- Owner: Joseph
- Detail: NeoHorse-1-9B and Nanbeige4.3-3B eval, `plan/local-models-parity.md`, HANDOFF entry for 2026-12-18 evening.

### Old open PRs #2 to #10
- Date: 2026-12-19 (opened) / 2026-12-19 (last update)
- Status: waiting on owner (tidy up)
- Owner: Joseph
- Detail: PRs #2-#9 (phases 1-8) are still open on GitHub, but their work is now all in main (`bec1e86` was
  merged on 2026-12-19, see Done). Still not in main: PR #10 `feat/run-monitor` (hardware log per stage).
  Decide on #10; close #2-#9.

## Not started

### Spanish room-acoustics test inside a Blender studio room
- Date: 2026-12-19
- Status: open
- Owner: Claude
- Detail: Spanish test video about room acoustics with the scene set inside a Blender studio room. Earlier
  attempts: `topics/test-claude-room-acoustics-15s`, `topics/test-claude-room-acoustics-es-blender`. Skill:
  `.claude/skills/blender-animation/SKILL.md`. A Poly Haven HDRI `studio_small_08` is in `library/hdri/polyhaven/`.

### 3D models from reference images: apply the module
- Date: 2026-12-19
- Status: open
- Owner: Claude
- Detail: the vc3d module exists (`tools/vc3d`, commit d60748f) but is not yet applied in the video pipeline.

### Text-only / style-picker fix: apply
- Date: 2026-12-19
- Status: open
- Owner: Claude
- Detail: the style picker (3D default, 2D, Manim) and the visuals gate that stops text slides are merged
  (PR #12, `pipeline/visuals/STYLE_GUIDE.md`). The follow-up fix for text-only videos and the style picker,
  discussed in the main chat on 2026-12-19, is still to apply. Confirm scope with Joseph before starting, then
  check `vc visuals-report <topic>` on the next build.

### sinwav.es website
- Date: 2026-12-19
- Status: open (not a priority; social media first)
- Owner: unassigned
- Detail: channel site, also needed for the terms and privacy pages TikTok asks for. Wait until posting works.

### Unfinished roadmap items
- Date: 2026-12-10
- Status: open (deferred)
- Owner: unassigned
- Detail: free-form Manim scenes in a no-network container (needs Docker); NiceGUI front end; Postiz picks the
  horizontal file for horizontal platforms. See `plan/roadmap-v3.md`.

## Done

### Merge the worklog and the publish-once fix into main
- Date: 2026-12-19
- Status: done
- Owner: Claude (Claude Code), on Joseph's word "Merge both, keep frames"
- Detail: `docs/worklog` (6bb87af) and `bec1e86` from `feat/phase8-two-pcs` merged into main from a separate
  worktree (the main checkout was busy rendering). No conflicts; `python -m pytest -m "not gpu"`: 712 passed,
  11 skipped. The local `main` in `D:\projects\Video-Creator` was not moved: run `git pull` there once the
  renders finish and its uncommitted Topic 1 ES files are dealt with.

### Image model for thumbnails: keep cover frames, no Ming download
- Date: 2026-12-19
- Status: done (decided, see `PROCESS.md`)
- Owner: Joseph
- Detail: thumbnails stay the cover frame with our title overlay (`publish/thumbs.py` fallback when ComfyUI has
  no model). Ming-Image 0.2 GGUF (~13 GB) is not downloaded. The `illustration` beat stays without a model.
