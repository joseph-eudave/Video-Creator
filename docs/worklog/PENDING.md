# Pending work

Format and rules: `README.md`. Newest first within a section.

## Running now

(nothing)

## Waiting on the owner (Joseph)

### Watch the Topic 1 videos (sound-is-a-wave), EN and ES
- Date: 2026-12-19 (opened) / 2026-12-19 21:30 (last update)
- Status: waiting on owner
- Owner: Joseph
- Detail: all ten built on Firebat, 2026-12-19 (`DONE`, log `topics/sound-is-a-wave/logs/resume-20261219c-en-es.log`).
  Brain Claude only, Resemble voice clean on, `config/pipeline.local.json` unchanged. Videos:
  `topics/sound-is-a-wave/out/<lesson>-<en|es>.mp4` (1080x1920) and `<lesson>-<en|es>-h.mp4` (1920x1080); publish
  packages (video, captions .srt/.vtt, title, description, cover, `thumb_1.png`, ES `.audio.m4a` track) in
  `topics/sound-is-a-wave/out/publish/<lesson>-<lang>/`. Lengths 209-271 s. Thumbnails are cover frame + title
  overlay (`thumbnail_source: cover-frame`; ComfyUI has no image model). Known points for the watch: lesson 2 still
  never says A4 = 440 Hz is a convention; ES lesson 05 uses still bar beats where EN has a live scope/spectrum (its
  landscape file is smaller for that reason, picture checked); on several cover frames the title overlay sits over
  on-screen text of the frame (e.g. 02 ES "HZ" over "Hz"). Nothing scheduled in Postiz.
  Run history: Firebat rebooted at 16:00 during the lesson 05 ES voice clean; the first resume (16:15, log
  `resume-20261219b-en-es.log`) finished all ES and 04 EN but stopped EN 01/02/03/05 at the visuals gate because of
  a stale-log bug (see `BUGS.md`); the second resume after the fix re-rendered only those four EN visuals.

### Watch the Spanish room-acoustics test video
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: built 2026-12-19 17:51:
  `topics/test-claude-room-acoustics-es-blender/out/publish/01-por-que-tu-estudio-suena-a-caja-es/01-por-que-tu-estudio-suena-a-caja-es.mp4`
  (1080x1920, 18.7 s, title "Por qué tu cuarto pequeño retumba"). Claude wrote the script; every shot is the
  Blender studio room (`room_blender.py` in the lesson folder, frames in `build/es/room-frames`). Known flaws: it is
  18.7 s, not 15 s; in act 2 one small label ("graves irregulares en el centro del cuarto") is too small to read and
  the mic stand fills the foreground of the corner shot. Not scheduled anywhere.

### Spot-check the videos before anything is scheduled
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: nothing gets scheduled or posted until Joseph has watched the Topic 1 videos (EN and ES). Agents must
  not call `vc publish` without `--dry-run` until he says yes.

### Postiz: Cloudflare tunnel token, account, API key, platform sign-ins
- Date: 2026-12-19
- Status: waiting on owner
- Owner: Joseph
- Detail: Postiz already runs in Docker on this PC. Still to do, all by Joseph: paste the Cloudflare tunnel token
  (`SETUP POSTIZ.bat`, tunnel `postiz` -> `postiz.sinwav.es`), create the Postiz account, copy the Public API key
  into `POSTIZ_API_KEY`, and sign in YouTube, TikTok and Instagram in Postiz. Steps: `plan/postiz-cloudflare-setup.md`.
  Also: turn on auto-renew for sinwav.es at Regery (expires 2027-12-01).

### Image model for ComfyUI thumbnails (and the `illustration` beat)
- Date: 2026-12-19
- Status: waiting on owner (decision)
- Owner: Joseph
- Detail: thumbnails (`publish/thumbs.py`) and `vc image` need an image model in ComfyUI; none is installed. The
  candidate is Ming-Image 0.2 as GGUF (about 13 GB) plus the ComfyUI-GGUF custom nodes. Joseph has not decided.
  Disk is tight on both D: and C: (see `BUGS.md`), so check free space before downloading.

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

### Visuals gate stale log + thumbnail title cut (`fix/visuals-gate-last-run`)
- Date: 2026-12-19
- Status: waiting on review (local branch on Firebat, not pushed, no PR)
- Owner: Joseph merges (Claude pushes / opens the PR when asked)
- Detail: `6d90915` visuals gate reads only the last run in `visuals.log`; `6d6d9ab` thumbnail overlay keeps every
  word of a long title. Tests: `tests/test_animation_style.py::test_only_the_last_run_in_the_visuals_log_counts`,
  `tests/test_thumbnail_overlay.py`. Full `python -m pytest` and ruff pass. Until merged, main still has both bugs:
  any lesson whose `visuals.log` holds an old failed run will stop at the gate after a clean re-render.

### Own scene can pin the Manim renderer (`fix/own-scene-renderer`)
- Date: 2026-12-19
- Status: waiting on review (pushed, no PR)
- Owner: Joseph merges
- Detail: commit ceb92a4. `visuals.renderer` in a lesson plan wins over `engines.visuals.manim.renderer`.
  Test in `tests/test_renderer.py`. The same change is uncommitted in the main checkout on Firebat (needed to
  build the room test); it matches the branch, so it drops out once the branch is merged.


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
- Date: 2026-12-19
- Status: waiting on owner (tidy up)
- Owner: Joseph
- Detail: PRs #2-#9 (phases 1-8) are still open on GitHub, but their work reached main through later merges. Not
  in main yet: `bec1e86` on `feat/phase8-two-pcs` ("never send a post twice after an unclear answer; one vc
  publish at a time") and PR #10 `feat/run-monitor` (hardware log per stage). Decide: merge those two, close the rest.

## Not started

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
(none moved here yet)
