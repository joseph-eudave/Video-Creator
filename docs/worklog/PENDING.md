# Pending work

Format and rules: `README.md`. Newest first within a section.

## Running now

Nothing. The Topic 1 render finished on 2026-12-19 (see Done). `.zwork/gpu.lock` in the main checkout was left
behind by a process that has ended (pid 18716); the GPU is free.

## Waiting on the owner (Joseph)

### Topics, tests and output/sound-is-a-wave are in the Recycle Bin (main checkout)
- Date: 2026-12-20
- Status: waiting on owner
- Owner: Joseph
- Detail: in `D:\projects\Video-Creator` (main), `topics\` (all topics, with their builds), `tests\` and
  `output\sound-is-a-wave\` were moved to the Recycle Bin on 2026-12-20 at 17:12 and 17:20; `git status` shows
  295 tracked files deleted. Not done by the sound library session, and nothing was restored. If it was not
  meant, restore them from the Recycle Bin (right-click, Restore). The lesson 01 build was copied (not moved)
  from the Recycle Bin into the `feat/sfx-library` worktree for the sound sample.

### Sound library: listen to the lesson 01 sample, then merge `feat/sfx-library`
- Date: 2026-12-20
- Status: waiting on owner
- Owner: Joseph
- Detail: sample in `output\sound-is-a-wave\` of the main checkout and `.zwork/review/sfx-library/` (phone
  copy). Every effect in it is a recorded library sound (Stable Audio only for tags the library lacks). PR
  stacked on `fix/sfx-harsh-chime`. Optional by hand (agents may not fetch them): Sonniss GDC 2026 parts 1-4
  into `library\sfx\`, Kenney RPG Audio and Music Jingles zips into `library\sfx\raw\kenney\`, then
  `vc library import all`. Guide: `pipeline/sound/SFX_LIBRARY_GUIDE.md`. The old folder
  `D:\projects\sound-library\src` (21 MB, extracted copies made by the previous session) can be deleted.

### Topic 1: re-do the sound effects after the noise fix
- Date: 2026-12-20
- Status: waiting on owner (listen to the sample, merge `fix/sfx-noise`)
- Owner: Joseph to listen and merge; then Claude
- Detail: every whoosh and pop in the ten Topic 1 videos is white noise (BUGS.md, 2026-12-20). After the merge,
  rebuild each lesson and language from the `sfx` stage (`vc build topics\sound-is-a-wave --lang en --stage sfx`,
  then the later stages) so the 37 cached noise takes in `library/sfx/generated` are made again and the videos
  re-mixed. Do it when the ES render is finished (GPU). Also worth a look while listening: lesson 01 has 44
  whooshes in 238 s, one at each beat change.

### Watch Topic 1 (EN + ES) and try the Editor tab
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: all 10 videos are in `topics/sound-is-a-wave/out/` (`<lesson>-<lang>.mp4`, 16:9 copies `-h.mp4`),
  thumbnails `out/publish/<lesson>-<lang>/thumb_1.png`. 720p phone copies of lesson 01:
  `.zwork/review/topic1-01-en-720p-final.mp4` and `-es-`. Nothing is scheduled until he says yes. Lesson 2's
  "A4 = 440 Hz is a convention" line (BUGS.md) can now be done in the Editor tab once PR #15 is merged.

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

### Video editor (`feat/video-editor`, PR #14) and Editor tab (`feat/video-editor-tab`, PR #15)
- Date: 2026-12-18 (opened) / 2026-12-19 (last update)
- Status: waiting on review (PR #15 is stacked on PR #14: merge #14 first, then #15)
- Owner: Joseph merges
- Detail: PR #14: scene-by-scene render, narrator per video, redo one scene (+ the other language), FilmCraft
  clip swap. PR #15 on top: the swap tried in the real FilmCraft 0.21.1 (CLI and app) with two fixes (markers
  move, clip label follows the new file), 16:9 copies scene by scene, and the Editor tab (wavesurfer.js
  waveform, select, change script/voice/animation/effects in words, apply redoes only those scenes, Open in
  FilmCraft). Tests `tests/test_video_editor.py`; real-FilmCraft check `tools/filmcraft_swap_check.py`.

### Chime harshness fix (`fix/sfx-harsh-chime`)
- Date: 2026-12-20
- Status: waiting on review (PR open, stacked on PR #17)
- Owner: Joseph listens to `.zwork/review/sfx-harsh/` and merges after PR #17
- Detail: new chime prompts, a harshness check for generated takes, chime -3 dB in the mix (BUGS.md
  "Stable Audio chime sounds harsh"). If PR #17 is merged first, the branch is rebased on main. The Topic 1
  sfx re-do above should run after both merges so the chimes are made with the new prompts too.

### output/ folder for videos ready to upload (`feat/output-folder`)
- Date: 2026-12-19
- Status: waiting on review (PR #16, not merged)
- Owner: Claude (built), Joseph (merge)
- Detail: `pipeline/core/outbox.py` copies every finished video that passed its checks to
  `output/<topic>/<lesson>-<lang>.mp4` with `-h.mp4` and `-thumb.png`, and writes `READY.md`. Setting `output`
  (GUI Settings), `vc output [topic]`. Topic 1's 10 videos are already copied to
  `D:/projects/Video-Creator/output/sound-is-a-wave/`. Until the merge, git in the main checkout lists the
  thumbnails and READY.md in output/ as untracked: do not commit them. HANDOFF 2026-12-19 "output/".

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

### Topic 1 (sound-is-a-wave) EN + ES render, Claude brain only
- Date: 2026-12-19
- Status: done
- Owner: Claude (Claude Code)
- Detail: run `resume-20261219b` stopped (FAILED, 226.8 min) on the four EN lessons 01/02/03/05 at the visuals
  gate: scope/live beats fell back to text under OpenGL. Run `resume-20261219c` (log
  `topics/sound-is-a-wave/logs/resume-20261219c-en-es.log`) redid only those EN visuals and later stages and
  finished DONE in 82.6 min: 10/10 OK, 0 text fallbacks in `out/report.json`. Videos in `out/`, thumbnails in
  `out/publish/<lesson>-<lang>/thumb_1.png`.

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
