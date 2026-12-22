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
- CI has no FFmpeg, the studio PCs do: a test that reaches `config.ffmpeg` must fake it. Before merging a branch CI has
  not run, also run the tests with FFmpeg off PATH (on 2026-12-21 main was red for three pushes over this).

## Decisions

### Topics scheduler reuses the GUI job queue (2026-12-22)
- What: a batch of scripts is one GUI job (`vc new --scripts-only`); the job table gets a per-job start time
  (`after`) instead of a second scheduler.
- Why: the GUI queue already runs one job at a time, survives a closed GUI, pauses on the Claude limit and lets the
  owner move, edit and cancel jobs; a start time is one column. Joseph asked whether it fits the queue: it does, as
  an extension, not a separate system.
- Rejected: the overnight queue (`core/batch.py`, `data/queue.json`): it always builds videos and cannot edit,
  cancel or pause on the limit. APScheduler / Huey / Celery: a second process and install for what one column does
  (Huey was already rejected for the job table, see `core/jobs.py`). MoneyPrinterTurbo and similar keyword-to-video
  tools: they write their own scripts, skipping our planner, fact-check and script rules.
- Also: custom instructions use the existing `--note` (topic `creator_note`), raised from 500 to 1500 characters
  for New topic too. Topics with briefs plan from the briefs file through `--from`, the "From an article" path.
- MCP `topic_batch` can queue jobs in the GUI table. HANDOFF (2026-12-07) rejected a queue that lets a *remote*
  session run Windows jobs; this tool is local (stdio, started on the PC) and only queues validated
  `vc new --scripts-only` jobs, never arbitrary commands. It previews by default.

### One narrator for every language
- Date: 2026-12-21
- Status: done
- Owner: Joseph (decision), Claude
- Decision: Joseph: "use the same voice for every language when selecting a voice". GUI Settings has one narrator list;
  `vc narrator --use` and the Editor's per-video voice also set every language (`core/narrators.py` `everywhere()`).
  A narrator's own take in a language is used where there is one. This replaces one narrator per language.
- Effect: a per-video voice change rebuilds every language of that lesson that was already built. The generated
  English and Spanish channel voices are two voices; choosing either one now uses it for both languages.

### Thumbnails and illustrations use the local Ideogram 4.6
- Date: 2026-12-21
- Status: done
- Owner: Joseph (decision), Claude
- Decision: Joseph uses the open weights in his own ComfyUI, not the paid Comfy.org node. Engine
  `ideogram-4.6-local`, workflow `config/comfy/ideogram46_local_api.json` (the official template).
- Licence: titled "Non-Commercial", but section 2(b) allows commercial use while yearly revenue, affiliates
  included, is under US$1M. Keep records that show it, and do not train competing models on the pictures.
- The first picture took 3 min 26 s on the RTX 3070, model loading included. The paid node stays available as
  `ideogram-4.6`.

### PC_Estudio's main checkout moved to 5cb0639
- Date: 2026-12-21
- Status: done
- Owner: Claude (Claude Code), on Joseph's request
- What: fast-forward from 60131d0. All uncommitted work was first saved on the local branch
  `backup/pc-estudio-before-main-20261221` (not pushed). Lesson 01's older ES script and review, and the ES glossary
  proposals in `topic.json`, now live only there; main's versions replaced them. The ACE-Step memory fix stays as an
  uncommitted edit until `fix/topic1-rebuild` is merged.
- Lesson 01 in main is the Phase 9 redo: it needs its Blender frames (Firebat, or a long render) before it can build.
- Worklog notes not in main yet: uncommitted edits in the `quirky-albattani-521ffb` worktree, and `feat/hpf-topic`.

### Resolving the seven conflicting branches: keep both sides, show the code merges first
- Date: 2026-12-21
- Status: decided
- Owner: Joseph ("Resolve the conflicts")
- What: worklog and HANDOFF conflicts keep the entries of both sides, minus those main had already closed. In
  `build.py` both settings stay. `outbox.py` and `vc.py` are resolved on `review/*` branches and merged only after
  Joseph has seen them (merged on his yes, 2026-12-21). This replaces "stopping at conflicts" below for these seven branches only.

### Move to PC_Estudio: merge order, and stopping at conflicts
- Date: 2026-12-21
- Status: decided
- Owner: Claude (Claude Code), within Joseph's request
- Why: `transfer/firebat` and PR #21 change the same lines, so only one could merge cleanly. PR #21 went first because
  Joseph named it. Joseph asked to stop at conflicts, so branches with one were left alone, including those where only
  the worklog collides. Rejected: keeping both sides without asking, as was done on 2026-12-20.
- Uncommitted work in `vc-wt-outall` went to its own branch, not `transfer/firebat`: it starts from an older main.

### Retention and authenticity: how the nine research suggestions were built
- Date: 2026-12-21
- Status: decided (built on `feat/retention-authenticity`, waiting on review)
- Owner: Claude, on Joseph's request to build all nine
- Spoken hook limit: 3 s in both places. The 2 s in pipeline.json was never checked; the script rules already
  checked 3 s, and the first second is carried by the picture now (cold open at frame 0). Rejected: 2 s, which
  would have failed most written hooks for no gain once the picture opens the video.
- Cold open: the first scene's first animation (two for an anchor object) plays in one frame, so frame 0 shows
  the hook picture; checked by the share of non-background pixels at frame 0 (min 0.05; Topic 1 lesson 01 has
  0.024 today). Rejected: a separate thumbnail frame spliced in, which breaks the sync with the voice.
- Series format: hook style, layout and pacing are fixed per series in `config/series.json`; the variation
  picker only changes accent colour and music mood. Rejected: random layouts per video, which read as a
  template factory rather than a format people recognise.
- Similarity: word-vector cosine on one-sentence lesson summaries against the last 20 published, warn at 0.6.
  Rejected: embeddings (a model download and a GPU for a warning).
- Owner input blocks publishing, not building: a lesson renders without it, Postiz skips it. Rejected: blocking
  the build, which would stop the overnight queue.
- AI-use box: decided per video by `publish/disclosure.py` from facts the pipeline knows (narrator is a cloned
  real voice, realistic inserts, AI music as the focus); Postiz cannot set it, so READY.md and
  `docs/channel/youtube-studio-steps.md` tell Joseph. Finance, health, legal and political topics are refused at
  planning.
- Long-first: `youtube_mid` (3-6 min, 16:9) is the default profile; Shorts are cut from it with `vc shorts`.
  YouTube Shorts follow the story (15 s to 3 min); only TikTok keeps 60 s (Creator Rewards).

### Editor tab: wavesurfer.js, and the brain proposes before anything changes
- Date: 2026-12-19
- Status: decided (built in PR #15, waiting on review)
- Owner: Claude, on Joseph's plan for the editor
- Why: open source first. wavesurfer.js 8.1.2 (BSD-3-Clause, regions + timeline plugins) draws the waveform and
  the selection; peaks come from FFmpeg on our side so a 4-minute video is not decoded in the browser. Rejected:
  peaks.js (LGPL-3.0, heavier to vendor), a hand-made canvas waveform. A change in words gives a proposal
  (before/after per scene) that the owner applies; the script is never changed by the brain alone, and a
  proposal made before the script changed is refused. Voice keeps the owner's rule: one narrator per video,
  a single line can only be re-read.

### Sound library lives in library/sfx; library first, Stable Audio as fallback (2026-12-20)
- Joseph: "folder is in library". The sound library is the owner's `library/sfx` (synced between PCs, not in
  git), not a separate `{projects}/sound-library` as first drafted. Downloads in `library/sfx/raw/` (a Sonniss
  part may sit unzipped in `library/sfx/`), normalised copies in `library/sfx/packs/<source>/`.
- The sfx stage now defaults to `sources: library`: recorded sounds that fit a tag are used, Stable Audio 3
  makes takes only for a tag with none. Reason: recorded packs made for explainer videos sound cleaner and more
  consistent than generated takes (BUGS.md noise and harsh chime entries).
- Sources must allow commercial use on YouTube, TikTok and Instagram without per-use payment. Not fetched by an
  agent: Freesound (account), Pixabay (bot check), Mixkit (terms forbid scripted downloads), Sonniss parts 1-4
  (bot check), Kenney RPG Audio and Music Jingles (download link signed per click; the request was blocked).
  Rejected: CC-BY-SA packs (share-alike), BBC (non-commercial), YouTube Audio Library (YouTube only), Zapsplat
  and Uppbeat (accounts, credit or limits).

### Stable Audio 3 SFX: cfg 1.0, steer with prompt words, check for harshness
- Date: 2026-12-20
- Status: decided (pending Joseph's listen)
- Owner: Claude (Claude Code)
- Why: at cfg 1.0 the negative prompt does nothing, and higher cfg makes the distilled Small-SFX model clip, so
  tone is steered with pitch words in the prompt ("warm mid tone", not "bright"). A spectral harshness check
  catches the rest. Rejected: raising cfg to use negatives (clips at 1.5-3.0); always low-passing every take
  (dulls whooshes and clicks that are fine, and did not rescue the harsh chime); a fixed chime file (the
  owner wants fresh takes per lesson).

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

### Phase 9 tried by hand on one test before building it into the pipeline
- Date: 2026-12-20
- Status: decided (owner: "Phase 9 of roadmap v3, applied by hand to this test")
- Owner: Joseph
- Why: to see which Phase 9 pieces pay off before changing `build.py`. Outcome: the shot plan, animatic and
  Blender shot checks caught every picture problem before a full render; the script gate fixed length. The
  pieces live in the two test topics (`phase9.py`, `room_blender.py`, `continuity.json`, `shotplan.json`).
- Learned: for 15 s in Spanish at this voice, cap 10 words a segment; measure voiced length, not words. Take
  on-screen labels from the shot plan, not the brain. Short-cap Spanish loops oscillate on tone; a human or
  director pass on the final words is still needed (recorded in `script.es.json` `phase9.director_edit`).
  The local brain (qwen3.5-9b) passes the gates but its words are not publishable without a pass.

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
