# Bugs and problem solving

Format and rules: `README.md`. For each: symptom, cause, fix, where the fix and its test live. Keep solved
entries; they stop the next agent from solving the same thing twice. Newest first.

## Open

### An interrupted `vc write` job carried on as `vc resume`, which also builds
- Date: 2026-12-22
- Status: done (branch `feat/topic-scheduler`)
- Owner: Claude (Claude Code)
- Symptom: none seen yet; found while adding scripts-only batches. `server.carry_on` turned every interrupted
  `new`/`build`/`write`/`resume` job into `vc resume`, so a write-only job cut off by closing the GUI (or by the
  Claude limit, through `after_quota`) would have voiced and rendered its topic too.
- Fix: a `vc write` job, and a `vc new --scripts-only` batch whose plan exists, carry on as `vc write topics/<slug>`
  with the same lessons and languages. Test: `tests/test_topic_scheduler.py::test_a_cut_off_batch_carries_on_writing_never_building`.

### ComfyUI kept the GPU after drawing a picture
- Date: 2026-12-21
- Status: done
- Owner: Claude (Claude Code)
- Symptom: after one Ideogram 4.6 picture, ComfyUI held 5.6 GB of the 8 GB card, so the next voice, music or
  render stage would have run short.
- Fix: `engines/comfyui.py` `run()` calls ComfyUI's `/free` after every local picture (1 GB left afterwards).
  Test: `tests/test_quality_gates.py`.

### Topic 1 rebuilt with no visible gain: old scripts pass the 3D style gate
- Date: 2026-12-21
- Status: open (fix proposed in PENDING.md)
- Owner: Claude, after Joseph's yes
- Symptom: Joseph: "the video quality has not gone up". The five EN videos are text cards, icons and flat graphs.
- Cause: the EN scripts are from before the style picker (committed 2026-12-17) and were reused. They record no
  `animation_style`, so `visual_report.style_of` returns None and only the text share is checked, not the 40 % of 3D
  beats. Of 219 EN segments, 11 are Blender scenes and 1 is in the 3D style. The check is the same in main.
- Also: the code was main at 60131d0 plus a local ACE-Step edit, run from the main checkout, not from the
  `quirky-albattani-521ffb` worktree.

### A picture that was not found is drawn as text and nothing reports it
- Date: 2026-12-21
- Status: open (fix proposed in PENDING.md)
- Owner: Claude, after Joseph's yes
- Symptom: lesson 01 shows "Speaker cone" and "Space" as plain words; the build says 0 fallbacks and
  `vc visuals-report` lists those beats as "animated".
- Cause: `b_image` in `visuals/lesson_scene.py` (also used by `b_illustration`) calls `b_statement` without
  `note_fallback` when there is no picture and no icon. Topic 1 EN has 3 image beats and 8 illustration beats; no
  picture was found or drawn for any of them.

### Two different spoken-hook limits in config
- Date: 2026-12-20 (opened) / 2026-12-21 (last update)
- Status: done (PR #21, merged into main on 2026-12-21)
- Owner: Claude
- Symptom: `config/scripting-guidelines.md` said `hook_max_s: 3` (what `brain/validate.py` checks) while
  `config/pipeline.json` `hooks.max_hook_s` said 2.0.
- Fix: both 3 s now. The first picture carries the first second (cold open at frame 0, checked by the frame-0
  autocheck), so the spoken hook keeps the 3 s the script rules already enforced. Test: `tests/test_first_frame.py`.

### yt-dlp blocked by YouTube's bot check
- Date: 2026-12-20
- Status: open (worked around)
- Owner: Joseph (only he can supply cookies)
- Symptom: `yt-dlp --skip-download --write-auto-subs` (2026.12.12, `{projects}/video-watch/.venv`) fails with
  "Sign in to confirm you're not a bot" for public videos on this PC.
- Workaround used: the public YouTube page in Claude's built-in browser (transcript panel, channel tabs).
  Switching player clients to get past the check was refused by the agent's permission check. Real fix, if
  yt-dlp is needed: Joseph's own cookies (`--cookies-from-browser`), his call.

### Stable Audio chime sounds harsh (clean but shrill)
- Date: 2026-12-20
- Status: waiting on review (branch `fix/sfx-harsh-chime`, stacked on `fix/sfx-noise` / PR #17)
- Owner: Claude (Claude Code); Joseph listens and merges
- Symptom: of the three test effects made from `fix/sfx-noise` (rise, chime, click), the chime sounded harsh to
  Joseph although it passed the noise and clipping checks.
- Cause: the take itself, from the prompt. 90 % of the chime's energy was above 8 kHz and one partial at
  12.6 kHz held 48 % on its own (centroid 11 kHz; the rise was 6.3 kHz, the click 4.2 kHz). Not aliasing,
  resampling, the trim or the fade: the model writes 44.1 kHz natively, the take had decayed to -67 dB before
  the 80 ms fade, and the onset had no click. The prompts "a single bright gentle chime" and "a soft glass bell
  ding that rings out" are a seed lottery: in 3 seeds each, 3 of 6 takes had 33-78 % of their energy above
  8 kHz. Settings: steps 8 and cfg 1.0 are right; at cfg 1.0 the negative prompt is skipped entirely
  (`stable_audio_3/models/dit.py`, guidance only when cfg != 1.0), and cfg 1.5-3.0 makes this distilled model
  clip (38-56 % of samples at cfg 3.0). A gentle low-pass alone does not rescue such a take (63 % above 8 kHz
  after a 7 kHz low-pass).
- Fix: new chime prompts ("a single soft bell chime, warm mid tone, gentle and clear, short ring" and "a gentle
  music box ding, soft and warm, one note"): 10 of 10 seeds near 2 kHz, under 1 % above 8 kHz. New check
  `sfxcheck.harsh` (energy share above 8 kHz over 45 %, over 15 % for `chime`; or one tone above 6 kHz with
  over 5 % of the energy), calibrated on 42 takes of every configured prompt with no false positives. A harsh
  take is made again with another seed; if all tries are only harsh, the last one gets `sfxcheck.soften` (7 kHz,
  12 dB per octave, zero phase) and is kept only if it then passes. Cached harsh takes are made again. Chimes
  sit 3 dB lower in the mix (`audio.sfx.tag_db`). Test: `tests/test_sfx_harsh.py`.
- Sample for Joseph: `.zwork/review/sfx-harsh/` (all at -20 LUFS): 1 before, 2 before with low-pass only, 3 and 4
  the new prompts, 0 all four in a row.

### Sound effects sound like harsh noise (Stable Audio 3 lengths)
- Date: 2026-12-20
- Status: waiting on review (branch `fix/sfx-noise`; Topic 1 still needs its sfx re-done after the merge)
- Owner: Claude (Claude Code); Joseph merges and listens
- Symptom: Joseph: "audio fx sound like a harsh noise". In the ten Topic 1 videos 416 of the 428 effects were
  bursts of white noise: every whoosh and every pop. Impacts and the riser were fine.
- Cause: generation, not the mix. Stable Audio 3 Small-SFX was trained with whole-second durations
  (`stable_audio_3/data/utils.py`: `seconds_total = ceil(samples / rate)`). Asked for 0.5, 0.6, 0.7, 0.75, 1.1,
  1.2, 1.25, 1.3, 1.8 or 2.2 s it returns white noise clamped at full scale (RMS -1.5 dBFS, crest 1.5 dB, 60-75 %
  of samples clipped, centroid ~9 kHz, flat envelope), whatever the prompt or seed. At 1, 2 and 3 s it returns
  the sound asked for (2.5 s worked in two tries). Our whoosh is 1.2 s and pop 0.6 s; impact 2.0 and rise 2.5 s
  happened to work. Steps (8), cfg (1.0) and the negative prompt were not the cause (the same settings work at
  whole seconds). The mix (`core/audio.py`) only loudness-matches each effect to voice -14 LU and does not change
  its spectrum: raw take, sfx stem and final video measured the same centroid and flatness; the variations
  (`sound/variety.py`) keep the source's sound. The limiter and AAC add nothing.
- Fix: `pipeline/sound/sfxcheck.py`: `sa3_sfx.py` asks for whole seconds (at least 1) and trims to the wanted
  length with an 80 ms fade; a take that is clipped (> 2 % samples at full scale) or loud flat noise is made
  again with another seed (3 tries), then reported failed. The sfx stage remakes cached noise takes in
  `library/sfx/generated` and never hands a broken take to the mix. Test: `tests/test_sfx_noise.py`.
  Checked on the GPU: all 14 configured prompts x 2 seeds came out clean, no retries.
- Sample for Joseph: `.zwork/review/sfx-fix/sfx-before-after-01-en.mp4` (25 s before, 25 s after) and the whole
  lesson 01 EN remixed `01-sound-is-a-pressure-wave-en-fixed-sfx.mp4` (only the effects changed).

### Vertical Blender overlay clips sit cut off at the left of 16:9 copies
- Date: 2026-12-19
- Status: open
- Owner: unassigned
- Symptom: in a 16:9 copy (`master-h.mp4`) a Blender scene overlay made for the vertical frame shows at the left
  edge, partly cut off (seen in `test-claude-room-acoustics-15s`, s02). Not new: the overlay step
  (`visuals/overlays.py`) places the same clip in both orientations. Fix: render or place overlays per orientation.

### Phase 9 test videos never reached output/
- Date: 2026-12-20
- Status: fixed, in main since 2026-12-21
- Owner: Claude (Claude Code)
- Symptom: the two room-acoustics Phase 9 tests were exported only to `topics/<topic>/out/`, not `output/`.
- Cause: PR #16 is not merged, so `vc build` in the main checkout had no output step; and #16 copied only at the
  end of a build that included the package stage and passed every check. Re-exports with `--stage deliver`,
  `vc compile`, `vc shorts` and hand-run scripts never reached `output/` at all.
- Fix: one shared function (`outbox.place`) called by every writer; the Deliver stage copies at once; nothing is
  held back, READY.md marks the reason. Test: `tests/test_output_folder.py`
  (`test_deliver_stage_puts_the_video_in_output_at_once`, `test_every_final_video_writer_calls_the_outbox`).

### Publish package holds the master without the brand kit
- Date: 2026-12-19
- Status: open (only matters once a brand kit is set; none is today)
- Owner: unassigned
- Symptom: `Package` copies `build/<lang>/master.mp4` (and `master-h.mp4`) into `out/publish/`, while `Deliver`
  writes the branded file (watermark, intro, outro) to `out/<lesson>-<lang>.mp4`. Postiz uploads the package copy,
  so a branded video would go out without its branding.
- Fix needed: have `Package` copy the delivered files. `output/` already takes the delivered file
  (`core/outbox.py`).

### Local brain drops on-screen labels and key claims in short scripts
- Date: 2026-12-20
- Status: open
- Owner: unassigned
- Symptom: in the Phase 9 room-acoustics test, qwen3.5-9b gave one label per segment instead of the plan's two,
  renamed a label ("onda larga"), wrote a wrong title ("suena grave" for "boomy") and dropped two claims, even
  with Claude's final script as a worked example. Gates on length and labels pass; the words need a Claude or
  human pass. Detail: `topics/test-claude-room-acoustics-es-phase9/PHASE9.md`.
- Workaround in the test: the gate copies labels from the shot plan (`phase9.py revise`).

### Local-model scripts end far too short
- Date: 2026-12-18
- Status: open (fix planned, waiting on owner's go-ahead)
- Owner: Claude
- Symptom: local scripts (qwen3.5-9b, NeoHorse-1-9B, Nanbeige4.3-3B) end at 9-16 % of the target length; every
  revision returns fewer, shorter segments. 9B models sometimes run past the 600 s reply timeout on a revision.
- Cause: one call writes or rewrites the whole script; small models shorten on each rewrite. The timeout may come
  from the big script schema used as a grammar (not proven).
- Fix: scene-by-scene writing, `plan/local-models-parity.md` item 1.

### Default length preset is under platform minimums
- Date: 2026-12-18
- Status: open
- Owner: unassigned
- Symptom: `topics/test-local3d-resonance-3` came out at 45 s, under TikTok's 60 s minimum.
- Fix needed: make the default preset meet the platforms' minimums.

### `vc write` does not unload LM Studio afterwards
- Date: 2026-12-18
- Status: open
- Owner: unassigned
- Detail: `vc new` and `vc resume` call `llm.release_lmstudio`; `vc write` does not. Workaround: `lms unload --all`.

### Disk full during renders (D: and C:)
- Date: 2026-12-18
- Status: open (managed by hand)
- Owner: Joseph / any agent
- Symptom: visuals stage `OSError 28` (D: at 0 bytes); C: at 0 MB while LM Studio held a 9B model and Blender ran.
- Cause: model weights, caches and LM Studio's memory use.
- Done so far: deleted unused MossFormer2_SR_48K weights (2 GB); pip cache purged, uv cache pruned; unloading LM
  Studio returned 23 GB. Rule: unload LM Studio before renders; check free space before big downloads.

### Lesson 2 of Topic 1 never says A4 = 440 Hz is a convention
- Date: 2026-12-14
- Status: open
- Owner: Claude
- Detail: `topics/sound-is-a-wave`, lesson 02. Add the line and re-voice only that segment.

## Solved

### 3D scenes came out tiny in 16:9, upside down, and the first frame was blank
- Date: 2026-12-21
- Status: solved
- Owner: Claude (Claude Code)
- Symptom: first pilot of the new pipeline: objects about 15 % of the frame wide in an empty picture, "speaker cone"
  printed across "push, pull, repeat", unreadable part labels, a ball missing at the start, nothing at frame 0.
- Cause: Blender clips were always 3:4 or square, also in a 16:9 lesson; the camera left room for any angle; models were
  turned twice (magnet up); a part with a "slide" stayed hidden until its slide; clips opened 0.5 s late with a fade;
  Freestyle outlined the small label letters.
- Second round (same pilot): the cold-open flag also applied to the scene's wait, so scene 1 lasted one frame and the
  picture ran 5.3 s ahead of the voice; clips ended 0.5 s early, a blank gap before every cut. The build now stops when
  a rendered scene is shorter than its narration (`segclips.check_length`), and clips hold their last picture.
- Fix: `core/build.py` `clip_px()`, `lesson_scene.clip_box()`, `assembly_spec.fit_box(yaws=)` and `NUDGE`,
  `blender_spec.clear_labels()` and `turn`, `blender_assembly.py` "words" collection, `overlays.py` "cold".
  Tests: `tests/test_assembly.py`, `tests/test_blender_scene.py`, `tests/test_toolbox_v2.py`.

### PR #15 CI: FilmCraft test fixture missing
- Date: 2026-12-20
- Status: done (merged with PR #15)
- Owner: Claude (Claude Code)
- Symptom: `test_swap_on_a_real_filmcraft_project_moves_later_clips_and_markers` failed on CI with
  FileNotFoundError for `tests/fixtures/filmcraft/scene-project-0.21.1.fcproj`; it passed on Firebat.
- Cause: `.gitignore` has `*.fcproj` (owner projects), so the fixture existed only on disk.
- Fix: `!tests/fixtures/filmcraft/*.fcproj` after that rule, and the fixture committed.

### FilmCraft swap left markers behind and kept the old clip label
- Date: 2026-12-19
- Status: done (`feat/video-editor-tab`, PR #15)
- Symptom: tried in the real FilmCraft 0.21.1: after a redone scene got longer, the clips after it moved but the
  sequence markers (per scene, and the owner's own) did not; in the app the swapped clip still showed the old
  file name.
- Cause: `editor.swap` only moved track items; FilmCraft keeps markers in `Sequence.markers` and a name on each
  timeline clip.
- Fix: markers after the change move with the clips; the clip name follows the new media unless the owner
  renamed it. Test on a project FilmCraft itself wrote: `tests/fixtures/filmcraft/scene-project-0.21.1.fcproj`.

### Library sound effects: noise slipped through, peak landed late, tests saw the real library
- Date: 2026-12-20
- Status: done (branch `feat/sfx-library`)
- Owner: Claude (Claude Code)
- Symptom: while building the sound library import, a full-scale hiss passed the broken-sound check; library
  whooshes would have played their peak about 0.4 s after the cut; a test in a temp folder counted the owner's
  real packs.
- Cause: the noise check ran after levelling to -18 dBFS (no longer "loud"); the sync point was stored in the
  sidecar but the sfx stage never used it; `sfxlib` read the sound library folder from this PC's
  `pipeline.local.json`. Also SYN in `sfxlib.py` had duplicate `riser` and `pops` keys.
- Fix: judge the download before levelling (`sfximport.import_source`); place each library sound so its
  `sync_s` lands on the cut or cue (`Sfx.run`, at most 1.5 s); `tests/conftest.py` pins the sound library to
  the test's own folder; duplicates removed. Tests: `tests/test_sfx_library.py`.

### Room test: labels unreadable, hidden or off screen; bright props under the title
- Date: 2026-12-20
- Status: done (in the test folder, not in the pipeline)
- Owner: Claude
- Symptom: Dec 19 room test had an unreadable act-2 label, labels that shrank to a dot, a mic stand filling the
  frame and a lamp under the title. During the redo: labels cut off in 9:16, a label hidden behind the desk,
  the bass wave crossing a label, labels rolled near the frame edge.
- Cause: labels placed in world space with no per-shot check; TRACK_TO constraint rolled labels off-centre.
- Fix: `room_blender.py` in `topics/test-claude-room-acoustics-es-phase9/lessons/01-por-que-tu-cuarto-retumba/`:
  labels sized and moved into the safe area per shot, COPY_ROTATION from the camera, and `check_shot()` (props
  distance, mic stand height, title band, label size, safe area at start/middle/end, occlusion by a 5x3 grid of
  rays that step past see-through objects, wave crossing). `render_room.py --check-only` runs it without
  rendering. Single-ray occlusion missed the desk (first hit was a transparent object); the grid fixed it.

### Short Spanish scripts run long: word count passes, voiced length does not
- Date: 2026-12-20
- Status: done (in the test folder)
- Owner: Claude
- Symptom: a 15 s plan gave 42 words (~17 s); after a fact-check revision the text grew again; 33 words voiced
  at 16.7 s; a colon in the hook added a pause and 0.5 s.
- Cause: revisions did not carry the word caps; the pipeline's rate estimate ignores the timing stage's gaps
  (about 2.1 s in three segments).
- Fix: `phase9.py` gate measures voiced length from `build/<lang>/timing.json`; caps (10 words a segment, 30 in
  all) and `must_say` go into every revision prompt. Pipeline rule checks (hook at most 3 s) run in the same gate.

### Visuals gate blocked clean re-renders with failures from an old run
- Date: 2026-12-19
- Status: done (`fix/visuals-gate-last-run`, merged into main on 2026-12-21)
- Owner: Claude
- Symptom: Topic 1 EN lessons 01/02/03/05 stopped at visuals with "N beat(s) could not be drawn and became text:
  ... Only values of type OpenGLVMobject ...", although the render that day drew every beat. ES passed.
- Cause: `visual_report.fallbacks()` reads `logs/fallbacks-*.json`; a clean render deletes that file, so it fell
  back to the whole `logs/visuals.log`, which is appended to on every run. The EN logs still held the 2026-12-14
  OpenGL failures (fixed that day). ES logs had only the new run.
- Fix: read only the lines after the last `==== <date>` header. Test:
  `tests/test_animation_style.py::test_only_the_last_run_in_the_visuals_log_counts`.

### Cover-frame thumbnail dropped words of a long title
- Date: 2026-12-19
- Status: done (`fix/visuals-gate-last-run`, merged into main on 2026-12-21)
- Owner: Claude
- Symptom: 04 ES thumbnail read "LA RIGIDEZ / VENCE A LA" (title "La rigidez vence a la densidad").
- Cause: `visuals/thumbnail.compose` wrapped at 14 characters and kept only the first two lines.
- Fix: widen the wrap until the title fits in two lines; the font already shrinks to fit. Test:
  `tests/test_thumbnail_overlay.py`. Topic 1 thumbnails were regenerated with it (`vc thumbs --force`).

### Own Manim scene with ImageMobject fails under the OpenGL renderer
- Date: 2026-12-19
- Status: done (`fix/own-scene-renderer`, merged into main on 2026-12-21)
- Owner: Claude
- Symptom: visuals stage of the room test failed with `AttributeError: ImageMobject object has no attribute
  'should_render'`.
- Cause: Firebat sets `engines.visuals.manim.renderer` to `opengl` in `pipeline.local.json`; the room scene plays
  Blender frames through `ImageMobject`, which only works on Cairo.
- Fix: a lesson plan can set `visuals.renderer` (`"cairo"` in the room test's `plan.json`); `_renderer(ctx, L)` in
  `pipeline/core/build.py`. Test: `tests/test_renderer.py::test_a_lesson_scene_can_pin_its_renderer`.

### Long Blender renders starve other GPU jobs
- Date: 2026-12-19
- Status: done (in the test lesson only)
- Owner: Claude
- Symptom: the room render (563 frames, about 5 s each) would hold `.zwork/gpu.lock` for about 45 minutes.
- Fix: `render_room.py --chunk 30` takes the lock for 30 frames at a time and leaves the GPU free for 6 s between
  chunks, so a waiting build stage gets it; `room_blender.py --frames A-B` renders one chunk. Empty placeholder
  frames left by a stopped render are deleted before a chunk. Worth moving into `engines/blender_shot.py` if more
  Blender scenes come.

### Local-model 3D videos rendered as text slides
- Date: 2026-12-18
- Status: done (PR #12)
- Symptom: Dec 17 topic rendered as text slides; Dec 18 stopped at the visuals gate.
- Cause: the model picked animated beats (assembly, scene, waveform, spectrum, scope) but failed small checks
  (one-part assembly, live beat with no demo, Python if/else in a plot expr, wrong scene words); three revisions
  did not fix them and the lossy repair turned each into a statement.
- Fix: deterministic repairs in `visuals/beats.py` (`assembly_as_scene`, `fix_expr`, `tidy_scene`,
  `tidy_assembly`, `parts_as_scene`, `live_as_scene`) and `visual_gate.promote`; errors tell the writer the fix.
  Test: `tests/test_local_model_visuals.py`.

### Voice cleaners would not run on Windows
- Date: 2026-12-18
- Status: done
- Cause and fix: Stream.FM venv lacked `torch-pesq` (+ `torchtyping`, `typeguard<3`); Resemble imports deepspeed
  (no Windows build), so `run_cleaner.py` registers an empty stand-in and maps PosixPath to WindowsPath for its
  checkpoint; `score.py` clips what it feeds DNSMOS. See `tools/voice-cleaners/README.md`.

### Every scope beat fell back to a statement under OpenGL
- Date: 2026-12-14
- Status: done
- Cause: plain `VMobject` refused by OpenGL's VGroup. Fix: `live._vm` makes an `OpenGLVMobject`; panels draw at
  their current scale (`live._k`). Test: `tests/test_live_opengl.py`.

### Overnight queue did not pause on the Claude plan limit
- Date: 2026-12-14
- Status: done
- Cause: the message "You've hit your 5-hour limit · resets 2:50am" did not match `llm.QUOTA_RE`.
- Fix: regex fixed; the queue re-queues the stopped job and waits for the reset (`core/quota.py`).
  Test: `tests/test_quota_pause.py`.

### Failed compression build with qwen3.5-9b
- Date: 2026-12-13
- Status: done
- Cause: demo segments named `s01_demo`; LM Studio replies ran to the 10-minute timeout.
- Fix: `schemas.mend` renumbers bad segment ids; replies capped (`brain.lmstudio_max_tokens` 4000, one cooler
  retry); a timeout is no longer reported as "unreachable"; `vc trellis` and `vc image` take `gpu.lock`.

### Older fixes
- 2026-12-10/11: captions and long-form compile bugs; OTIO clip never starts before its time; publishing never
  sends a post twice after an unclear answer (`bec1e86`, merged into main 2026-12-19); voice fallback and
  licence bugs. See `git log` and `HANDOFF.md`.
