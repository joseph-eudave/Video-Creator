# Process and decisions

Format and rules: `README.md`. How we work, and why each decision was made. Add the options that were rejected,
so nobody re-opens a settled question without new evidence. Newest first within a section.

## How we work

- Small branches, one item each; agents open PRs only when asked and never merge to main. Joseph merges.
- Open source first: before building anything, search for a maintained open-source project that does it, and
  record why it was or was not used. Every new model, library or asset gets a licence check that allows a
  monetised channel (skill `licence-check`).
- Every behaviour change has a test in `tests/` that needs no GPU, network or Claude login.
- Nothing is published, installed or paid for without Joseph's yes. `vc publish --dry-run` while developing.
- Two PCs (Firebat and a second one) sync through GitHub; models and library audio through Syncthing
  (`plan/two-pcs.md`). Unload LM Studio before GPU renders (8 GB VRAM, tight disks).
- End of session: update this worklog and `HANDOFF.md`.

## Decisions

### Every final video goes to output/, nothing held back; READY.md says what is safe to upload
- Date: 2026-12-20
- Status: decided
- Owner: Joseph ("newly exported video outputs, the ones ready to publish, should be on the main output folder")
- What: every writer of a final video calls `core/outbox.py` (`place`). A video whose checks failed is copied too,
  with "do not upload yet: <reason>" in READY.md; QA flags stay ("look closely"); test topics (`test-*`, `bl1-*`,
  topic.json `"test": true`) and `--test` files say "TEST render, not for upload". 720p phone copies stay in
  `out/phone/` (review copies, not final videos).
- Why: a gate that held videos back is why today's re-exports and test renders never showed up in output/.
  Rejected: a folder watcher (another process to keep alive on two PCs), copying only on a full build with the
  package stage (misses `--stage deliver`, Editor re-exports, compile, shorts and hand-run renders), a separate
  test folder (owner asked for output/<topic>/ for tests too).

### output/ is a copy; the working files stay in topics/<topic>/out/
- Date: 2026-12-19
- Status: decided (in the owner's plan for `feat/output-folder`)
- Owner: Joseph
- What: finished videos that passed their checks are copied to `output/<topic>/` (vertical, 16:9, thumbnail);
  nothing is moved, so Postiz, the GUI and `package.json` state keep working unchanged.
- "Passed its checks" = every stage ran (script approved when asked), every platform length check ok, a publish
  package exists. QA and script flags do not block the copy (QA never blocks delivery); READY.md marks those
  videos "look closely" so the spot-check still catches them. Rejected: moving the files (breaks every reader of
  out/), copying on QA pass only (would keep every flagged video out while it still awaits the owner's own
  check), a new build stage (its content-hash stamp would skip the copy when the folder setting changes).
- The video copied is the delivered one (brand kit applied when set), not the package's plain master.

### Thumbnails: cover frame + title overlay, no image model
- Date: 2026-12-19
- Status: decided
- Owner: Joseph ("keep frames")
- Why: no extra download on full disks; the cover frame with our overlay already works without ComfyUI.
  Rejected for now: Ming-Image 0.2 GGUF (~13 GB) + ComfyUI-GGUF nodes. Re-open only if thumbnails underperform.

### Claude is the brain for now; local models later
- Date: 2026-12-19
- Status: decided
- Owner: Joseph
- Why: Claude (Claude Code CLI on Joseph's plan, `claude -p --tools ""`) passes far more gates than the local
  models: baseline eval 5/15 hard gates vs 0/15, length in window 13/15 vs 0/15, 2.1 vs 10.8 revision rounds
  (`evals/baseline-v1`, `plan/local-models-parity.md`). Local models (LM Studio) come back once the parity plan
  closes the gap. Topic 1 is being rendered with Claude only.

### Resemble Enhance stays the voice cleaner
- Date: 2026-12-19
- Status: decided
- Owner: Joseph
- Why: in the 30 dB hiss test ClearVoice SE48 scored DNSMOS 3.45 against Resemble's 3.40. The difference is too
  small to switch an engine that already runs in the `clean` stage. Rejected: ClearVoice SE48 (not enough gain),
  UniPASE (keeps the voice but barely cleans), Stream.FM (16 kHz output only). Report:
  `D:/voice-cleaners/out/report.md`.

### Stable Audio 3 for sound effects
- Date: 2026-12-16
- Status: decided
- Owner: Joseph
- Why: Stable Audio 3 Small-SFX replaced MOSS-SoundEffect; fresh seeds per lesson, no repeated file in a video.
  Licence and credit in `pipeline/sound/SFX_GUIDE.md`.

### Sand3D models built from real reference images
- Date: 2026-12-19
- Status: decided
- Owner: Joseph
- Why: 3D models should look like the real object, so they are made from real reference photos (`tools/vc3d`),
  not invented from text.

### 3D is the default animation style
- Date: 2026-12-18
- Status: decided
- Owner: Joseph
- Why: local-model videos were mostly text slides. Each topic now picks a style (3D default, 2D, Manim) and the
  visuals stage stops rather than render text. `pipeline/visuals/STYLE_GUIDE.md`.

### Platforms and languages
- Date: 2026-12-19
- Status: decided
- Owner: Joseph
- What: YouTube in English with a Spanish audio track; TikTok in English and in Spanish; Instagram in English.
  Social media comes before the sinwav.es site.

### Spot-check before scheduling
- Date: 2026-12-19
- Status: decided
- Owner: Joseph
- What: nothing is scheduled in Postiz until Joseph has watched the videos.

### Earlier decisions (see HANDOFF.md and plan/)
- 2026-12-14: ACE Music V1 Flash as a music engine candidate (licence: commercial OK under US$500k/yr revenue).
- 2026-12-13: Claude CLI on the owner's plan is the default brain order (`claude-cli`, `lmstudio`, `ollama`);
  paid API orders must be picked. pycaps not used for captions (re-transcribes and re-encodes).
- 2026-12-10: roadmap v3 is the plan of record; no Docker yet; legacy `vp` pipeline kept; GUI settings per PC.
- 2026-12-07: Postiz self-hosted in Docker behind a Cloudflare Tunnel at postiz.sinwav.es.
