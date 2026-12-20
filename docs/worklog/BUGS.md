# Bugs and problem solving

Format and rules: `README.md`. For each: symptom, cause, fix, where the fix and its test live. Keep solved
entries; they stop the next agent from solving the same thing twice. Newest first.

## Open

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
