# Bugs and problem solving

Format and rules: `README.md`. For each: symptom, cause, fix, where the fix and its test live. Keep solved
entries; they stop the next agent from solving the same thing twice. Newest first.

## Open

### Vertical Blender overlay clips sit cut off at the left of 16:9 copies
- Date: 2026-12-19
- Status: open
- Owner: unassigned
- Symptom: in a 16:9 copy (`master-h.mp4`) a Blender scene overlay made for the vertical frame shows at the left
  edge, partly cut off (seen in `test-claude-room-acoustics-15s`, s02). Not new: the overlay step
  (`visuals/overlays.py`) places the same clip in both orientations. Fix: render or place overlays per orientation.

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
