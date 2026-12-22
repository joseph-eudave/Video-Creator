# HANDOFF — video creator pipeline

## Topics scheduler (2026-12-22, cloud session, branch feat/topic-scheduler)
- GUI tab Topics: pick a topic, custom instructions, scripts per batch, languages, start now or at a time; queues
  one GUI job `vc new ... --scripts-only` (plan + write, no build) into the normal job queue. The queue now
  understands a start time per job. List pre-filled from `config/topic-catalog.json` (Sinwave Topic 1 and 2 with
  briefs, sine wave, Fourier, high-pass filter), topic folders on the PC and the series seeds.
- Agents: MCP `vc-review` tools `topic_list`, `topic_batch`, `topic_batches_waiting`, step card `topic_scheduler`.
- Built from GitHub main (a35a4fc); PC_Estudio's unpushed commits were not visible. Tests pass in the cloud; GUI
  routes checked against a running server. Detail: `docs/worklog/FEATURES.md`, `PROCESS.md`, `PENDING.md`.

## New pipeline on PC_Estudio: pilot of the 3D Topic 1 (2026-12-21)
- Merged locally: setup-pc-estudio, topic1-rebuild, code2image, plus the picture gates, Sand3D objects in scenes and the
  local Ideogram 4.6 for thumbnails and illustrations. Main here is ahead of GitHub; Joseph approved the look of the
  horizontal and vertical Spanish tests on 2026-12-21, pushing still needs his yes.
- ACE Music V1 Flash (`{projects}/ACE-Music-V1-Flash`) and voice cleanup (`{projects}/resemble-enhance`) are installed,
  tested and on for this PC. The first ACE run compiles for about 5 minutes; that is cached afterwards.
- State and next step: `docs/worklog/PENDING.md`, first entry under "Waiting on the owner".

## Audit: what PC_Estudio renders with (2026-12-21)
- The Topic 1 rebuild used main at 60131d0 (42 commits behind) and scripts from before the 3D style picker. The old
  scripts are the main reason the picture did not improve; the update alone will not change it.
- The main checkout is now at 5cb0639. Nothing was re-rendered. Fixes to approve: `docs/worklog/PENDING.md`, first
  entry under "Waiting on the owner". Causes: `docs/worklog/BUGS.md`.

## Moved from Firebat to PC_Estudio (2026-12-21)
- PC_Estudio is the main PC. Main has PR #21, the visuals-gate and thumbnail-title fixes and the Topic 1 lesson 01 redo.
- Files to copy by hand and the steps: `plan/pc-estudio-transfer.md`.
- The seven branches that conflicted with main are all merged. A video in `output/` may now have failed a check:
  `output/<topic>/READY.md` says which ones are safe to upload.

## Retention and authenticity: the nine research suggestions (2026-12-21, branch feat/retention-authenticity)
- Joseph asked to build all nine suggestions of `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md`
  in a worktree (`D:\projects\vc-wt-retention`), with tests, and open a PR without merging. The main checkout was
  not touched (its uncommitted edits and deletions are Joseph's).
- Commits, one per item: cold open at frame 0 + frame-0 autocheck + hook limit 3 s; owner input per lesson
  (`vc owner`, publishing holds lessons without it); one format per series + similarity with the last 20
  (`vc similar`); AI-use box per video (`publish/disclosure.py`) + Studio steps; Joseph's cloned voice behind
  `vc narrator --approve joseph`; making-of record per video + About text; analytics checkpoints at hour 6 and
  24 + hits; long 16:9 default (`youtube_mid`, preset `long-first`) with Shorts cut from it and Shorts length
  following the story (TikTok keeps 60 s).
- Tests: `python -m pytest -m "not gpu"` 872 passed, 11 skipped; ruff clean. New test files:
  test_first_frame, test_owner_input, test_series_format, test_disclosure, test_making_of, test_analytics_hits,
  test_long_first (and additions to test_narrators). Existing Postiz tests got a fixture that marks owner input
  as given.
- Not done: no render (the GPU work is Topic 1's sfx redo first). Topic 1 lesson 01 has 0.024 content at frame 0
  and will fail the new frame-0 check until rebuilt with the cold open.
- Owner steps after the merge: docs/worklog/PENDING.md (approve voice, owner inputs, About section, AI-use box,
  analytics on, Shorts cuts).

## Shorts retention and inauthentic-content research (2026-12-20)
- Read two YouTube videos and their channels (Tested for Creators: 3,098 AI-cartoon Shorts study; Lumenstick
  Studio: why animation channels get demonetized) and checked their claims against YouTube's monetization
  policy page, the 2027 YPP blog post and the GenAI disclosure page. Note:
  `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md`.
- Main points: substance must differ per video, every video needs a narrative arc, the creator's own insight
  and voice must be visible; the first frame (sound off) decides the 1K-view jail; posting time does not matter;
  Shorts revenue needs 10M qualified views per 90 days from 2027-02-01, so long-form is the money route.
- Nine ranked suggestions are in `docs/worklog/PENDING.md` for Joseph to decide. No pipeline code changed.
- yt-dlp hit YouTube's bot check; pages were read in the built-in browser instead (BUGS.md).

## MiniMax H3 performance research (2026-12-20)
- Saved 31 papers, official model/workflow references and community leads with a comparative proposal in `plan/research-minimax-h3-performance.md`.
- Owner confirmed portrait 1080x1920 and landscape 1920x1080, 32 GB RAM, preference for free commercial-use assets, no identity preservation requirement, and separate text compositing. H3 commercial rights are territory/revenue conditional, so the free-weight preference needs a license check.
- Owner also confirmed 24 fps, 30-40 second through 10-minute outputs, with model audio and other sources mixed in post. Long outputs should be chained bounded segments with continuity references and reviewed joins; the official template supports about 15 seconds per generation.
- Initial recommendation: native ComfyUI H3 + official INT8 ConvRot as dense quality baseline; prioritize Sol-Attn and SLA tests, with VEDA still unverified on Ampere. Test H3 latent temporal upscale and LTX-2.5 refinement; treat VDN-H3 and distilled paths as separate experiments. No models or nodes installed.
- Owner's proposed fast starting point is now in the benchmark plan: Turbo v4 step-600 EMA LoRA strength 1.0, 8 steps, Euler/Beta; test Spectrum alone and paired with Turbo. Public Reddit reports on Spectrum vary, and published speed timings are not RTX 3070 benchmarks. W4A8 needs a confirmed Windows/Ampere kernel path. No connected Reddit AI/Grok tool was available; public Reddit search was used.
- Pending: confirm duration/fps/audio and benchmark timing after current GPU work; pin revisions and license-check exact assets before adoption. See `docs/worklog/PENDING.md`.

## Educational video studio proposal and prompt research (2026-12-20)
- Proposal: `plan/proposal-educational-video-pipeline.md`. Maps the 24 workflow/tool/skill sources into a first-class shot plan, continuity bible, storyboard/contact-sheet and animatic GUI, deliberate visual grammar, optional bounded AI inserts, per-shot review, license provenance and cost-per-approved-minute tracking.
- Roadmap: Phase 9 of `plan/roadmap-v3.md`, split into seven PR-sized stages: baseline/style brief; structured shot plan; storyboard/animatic GUI; continuity/visual grammar; review and prompt evaluation; gated AI insert pilot; profitability/delivery readiness. Exit criteria require measured improvement against baseline before defaults change.
- Prompt recommendation: separate fact/script planning from shot planning and model-specific render prompts; use schemas, evidence boundaries, single-action shots, a clear camera move, stable visual anchors and benchmarked examples. Research references include official Anthropic/OpenAI prompt docs, Wan 2.2, NVIDIA Video Storyboarding, VideoDirectorGPT, DreamShot and CoAgent.
- Waiting on Joseph to review proposal and provide accessible example frames/clips plus priority dimensions. No implementation or model download was started.

## Open-source AI video generator research (2026-12-20)
- Compared video and character-animation models for optional Sinwave inserts on Windows/RTX 3070 8 GB. Full report and sources: `plan/research-open-source-ai-video-generators.md`.
- Recommendation: evaluate FramePack first for image-to-video (official repo states 6 GB minimum, but >30 GB model download and slow local renders); benchmark Wan 2.2 TI2V-5B next if its exact workflow fits 8 GB. Keep Blender/Manim for precise educational scenes. No software or weights downloaded; wait until Topic 1 GPU work completes and Joseph approves. Exact weights need licence review.
- The two supplied YouTube Shorts could not be inspected by the research tools, so visual style matching is provisional.

## All open PRs merged into main (2026-12-20)
- Merged #14, #15, #17, #18, #19, #20, #16 and #10, in that order (stacked PRs retargeted to main after their
  base). #15 needed the FilmCraft fixture committed (`.gitignore` skipped `*.fcproj`). Conflicts were in the
  worklog and HANDOFF (kept both), `pipeline/vc.py` command table (kept `output` and `edit`) and the GUI settings
  (`server.py`, `index.html`: kept both `output` and `narrators`). Main: 806 passed, 11 skipped (`-m "not gpu"`).
- Not merged: #2-#9, superseded (their work is already in main; see worklog PENDING.md). Close them.
- The main checkout `D:\projects\Video-Creator` keeps Joseph's uncommitted deletions of `topics/`, `tests/` and
  `projects/fourier-30s/` (on purpose). Next: re-do Topic 1's sfx stage with the merged fixes once the GPU is free.

## Sound library: free recorded effects first, Stable Audio as fallback (2026-12-20, branch feat/sfx-library)
- Joseph: "folder is in library. download sound fx for youtube explainer educational videos". The sound library is
  `library/sfx` (synced, not in git): downloads in `raw/`, normalised copies with licence sidecars in
  `packs/<source>/`, `CREDITS.md`. 742 sounds: Wyzowl SFX Kit (CC0, made for videos), Kenney Interface / UI /
  Impact / Digital / Casino (CC0), OpenGameArt UI packs and soft ambiences (CC0), Sonniss GDC 2026 part 5 (the
  owner's download, read in place).
- `vc library sources | import <name>|all | credits`; `pipeline/sound/sfximport.py` normalises (48 kHz, silence
  trimmed, loudest 150 ms at -18 dBFS, peaks <= -1 dBFS), leaves out broken files and stores harshness numbers
  and the sync point. `sfxlib.py` indexes packs (never the raw downloads) and ranks by name match, then source
  priority. The sfx stage defaults to `sources: library`, puts each library sound's peak on the cut or cue, and
  runs Stable Audio 3 only for tags with no fitting library sound.
- Not fetched (listed in `sfx_sources.json` "skipped"): Sonniss parts 1-4, Kenney RPG Audio and Music Jingles,
  Freesound, Pixabay, Mixkit. Guide: `pipeline/sound/SFX_LIBRARY_GUIDE.md`. Tests: `tests/test_sfx_library.py`.
- Found on the way: the main checkout's `topics\`, `tests\` and `output\sound-is-a-wave\` are in the Recycle
  Bin (moved 17:12 and 17:20); not restored (docs/worklog/PENDING.md).

## Chime sounded harsh: prompt, harshness check, softer mix (2026-12-20, branch fix/sfx-harsh-chime)
- The test chime from `fix/sfx-noise` passed the noise checks but sounded harsh: 90 % of its energy above 8 kHz,
  a 12.6 kHz partial with 48 % (rise 6.3 kHz centroid, click 4.2 kHz). Cause is the prompt ("bright" chimes land
  at 8-13 kHz on some seeds), not resampling, trim, fade or the mix. At cfg 1.0 the negative prompt is ignored
  (`dit.py`); cfg 1.5-3.0 clips. New chime prompts stay near 2 kHz on 10 of 10 seeds.
- Code: `sfxcheck.harsh` / `harsh_file` / `soften`; `sa3_sfx.py` retries harsh takes, softens as a last resort
  (`tag` in each job); `Sfx.generate_takes` remakes cached harsh takes; `audio.sfx.tag_db` (chime -3 dB).
  Test `tests/test_sfx_harsh.py`. Full suite 726 passed, 11 skipped; ruff clean. Listen: `.zwork/review/sfx-harsh/`.
  Experiment scripts and 100+ test takes stayed in the session scratchpad (not kept).

## Sound effects were white noise: Stable Audio 3 lengths (2026-12-20, branch fix/sfx-noise)
- Joseph heard the effects as harsh noise. Measured: 416 of 428 effects in the ten Topic 1 videos were clipped
  white noise (all whooshes at 1.2 s and pops at 0.6 s). Sweeps of the real model showed it depends only on the
  length asked for: whole seconds work, 0.5-1.3, 1.8, 2.2 s give noise. The model was trained on whole-second
  `seconds_total`. Mixing, variations, limiter and AAC do not change the sound (raw, stem and final match).
- Fix: `pipeline/sound/sfxcheck.py`, `pipeline/engines/sa3_sfx.py` (whole seconds, trim + fade, noise check and
  retry), `Sfx.generate_takes` (remakes cached noise takes, skips broken ones). Test `tests/test_sfx_noise.py`.
  Full suite: 718 passed, 11 skipped. Sample: `.zwork/review/sfx-fix/`. Topic 1 needs its sfx stage re-run
  after the merge (PENDING.md).

## Editor tab, 16:9 scene by scene, FilmCraft swap tried for real (2026-12-19, branch feat/video-editor-tab)

Stacked on `feat/video-editor` (PR #14); merge that first.
- FilmCraft 0.21.1 (`C:\Program Files\ArtCraft\FilmCraft`): a scene-by-scene project built by the edit stage,
  an owner marker added through FilmCraft, s02 redone 1 s longer, then swapped. Frames rendered by
  `filmcraft-cli render` show the new clip and the later clips moved; the app opens the project. Two fixes:
  sequence markers now move with the clips, and the clip label follows the new file. Re-run the check with
  `tools/filmcraft_swap_check.py <repo> <empty folder>` (needs FilmCraft).
- 16:9 copies: `Landscape` uses `Visuals.by_segment` (clips in `build/<lang>/clips-h/`, `render-h.mp4`). Tried on
  a copy of `test-claude-room-acoustics-15s`: 3 clips, then 1 of 3 after removing one. Pre-existing: vertical
  Blender overlays sit cut off at the left of 16:9 copies (worklog BUGS.md).
- Editor tab (GUI): waveform from FFmpeg peaks drawn with wavesurfer.js 8.1.2 (vendored, BSD-3-Clause), scene
  regions, drag or click to select, a change in words with aspects script/voice/animation/effects. The brain
  proposes (`editor.propose`, kept in `lessons/<l>/edits/`); Apply queues `vc edit apply`, which writes the
  scenes, re-reads lines, rewrites the other language if ticked and rebuilds. Tried live on a copy of Topic 1
  lesson 02 (claude-cli answered in 4 s; apply with `--no-build` wrote the script and history).
- Topic 1 render: run c finished 10/10 OK with 0 text fallbacks (run b had stopped on OpenGL scope fallbacks).

## Every final export lands in output/ (2026-12-20, branch feat/output-every-export, on top of PR #16)
- Owner's ask: "newly exported video outputs, the ones ready to publish, should be on the main output folder,
  please update everything so this is what happens". Today's two Phase 9 tests had only reached `out/`.
- One shared function, `outbox.place()` (`pipeline/core/outbox.py`), writes `output/<topic>/<name>`, records it in
  `ready.json` and rewrites `READY.md`. Callers: Deliver stage (at once, so full builds, `vc build --stage deliver`
  and Editor tab / `vc edit` re-exports land there), end of `build()` (thumbnail, QA flags, package status, no
  longer only with the package stage), `vc compile` (`long-<lang>.mp4` + chapters), `vc shorts` (`shorts/`),
  `vc output <topic> --file <video> [--lesson --lang] [--test] [--name] [--note]` for hand-run, one-off and test
  renders, `vc output` with no topic for every topic with a delivered video, the legacy
  `projects/fourier-30s/mux.py`, and the MCP tool `export_video` (vc-review server, step `export`).
- Nothing is held back. READY.md columns: Checks ("passed", "do not upload yet: <reason>", "TEST render, not for
  upload"), QA ("look closely (flagged)"), Spot-check, Made by (source and time). Test topics: `test-*`, `bl1-*`
  (setting `output.test_prefixes`) or `"test": true` in topic.json. 720p phone copies stay in `out/phone/`.
- Not routed (not final videos): vc3d teardown clips (3D asset previews), review sheets, animatics, scene clips.
- Agent docs: CLAUDE.md, AGENTS.md, skills make-animated-video and run-topic-e2e, `output/README.md`, new step card
  `pipeline/core/OUTPUT_STEP_CARD.md` and guide `OUTPUT_GUIDE.md` (served by the MCP server).
- Tests: `tests/test_output_folder.py` (29, the MCP one skips without the `mcp` package). Full suite green, ruff clean.
- Done on Firebat: the two Phase 9 videos are in `D:/projects/Video-Creator/output/test-claude-room-acoustics-es-phase9/`
  and `.../test-lmstudio-room-acoustics-es-phase9/` with cover thumbnails and READY.md (both TEST; LM Studio one
  flagged). Nothing scheduled in Postiz.
- Found: at 17:11-17:12 the main checkout's `topics/` folders and `output/sound-is-a-wave/` files were sent to the
  Windows Recycle Bin by someone else (shell delete). The Phase 9 files were read from there; nothing was restored.
  See `docs/worklog/PENDING.md`.

## output/: videos ready to upload (2026-12-19, branch feat/output-folder)
- Owner's ask: "Let's make an output folder inside video creator folder where all the videos ready to upload are
  stored, and change the routing so future videos are sent there when finished."
- `pipeline/core/outbox.py`: at the end of `build()` (only when the package stage was part of the build) every
  lesson/language that ran all its stages, passed every platform length check in deliver.json and has a publish
  package is copied to `output/<topic>/<lesson>-<lang>.mp4`, `-h.mp4` (16:9) and `-thumb.png` (cover frame
  `-thumb.jpg` until thumbnails exist), plus `READY.md` (title, spot-check status, "look closely" when the package
  needs attention). The video is the delivered file (`out/<lesson>-<lang>.mp4`, with the brand kit when one is set),
  else the package copy. Copies go through a `.part` name and are skipped when the target is already current.
- Working files are not moved: `topics/<topic>/out/` and `out/publish/` stay as they were, so Postiz, the GUI,
  `vc thumbs` and the analytics keep reading them. Postiz needed no change (it uploads from the packages).
- Setting `output` in `config/pipeline.json` (`enabled: true`, `folder: "output"`; `{projects}/...` or absolute
  paths work). GUI Settings has the folder and an on/off switch (written to pipeline.local.json); each topic gets a
  "Ready to upload" folder button and each video a "in output/, ready to upload" line. `vc output [topic]` copies
  topics built earlier. `vc thumbs` refreshes the thumbnail of a video already in output/ (never adds a video).
- `output/` is git-ignored except `output/README.md`. Tests: `tests/test_output_folder.py` (15).
  `python -m pytest -m "not gpu"`: 727 passed, 11 skipped.
- Topic 1 (`sound-is-a-wave`, 5 lessons x EN/ES) copied into `D:/projects/Video-Creator/output/sound-is-a-wave/`
  with this code: 10 videos, 10 16:9 copies, 10 thumbnails. 8 of 10 are marked "look closely (flagged)" in
  READY.md (package needs_attention: script review flags or QA, e.g. 02 ES failed QA). Nothing was scheduled.
- Until this branch is merged, the main checkout's `.gitignore` does not cover `output/`: git there lists the
  thumbnails and READY.md as untracked (the .mp4 files are ignored already). Do not commit them.

## Room acoustics 15 s test redone with Phase 9, Claude vs LM Studio (2026-12-20, branch test/room-acoustics-phase9)
- Owner asked to redo the Dec 19 Spanish room test with roadmap-v3 Phase 9 applied by hand, fixing the 15 s
  length, the small act-2 label and the mic stand, then repeat it with LM Studio as the brain and compare.
- New topics (the Dec 19 one is untouched): `topics/test-claude-room-acoustics-es-phase9` and
  `topics/test-lmstudio-room-acoustics-es-phase9`. Same shot plan (`lessons/<id>/shotplan.json`), bible
  (`continuity.json`), Blender code (`room_blender.py`, `render_room.py --stills/--check-only`) and gate
  (`phase9.py check|revise`); `judge.py` reviews both with the Claude reviewer. Write-up and numbers: `PHASE9.md`.
- Results: Claude 15.15 s voiced, 6 shots with cuts, labels readable, all shot checks pass, judge finds no wrong
  claims (tone notes remain; final Spanish words were a recorded director edit). LM Studio (qwen3.5-9b): 11.8 s,
  passes all gates and looks the same, but the judge finds 8 problems (wrong title word, two claims lost).
- Rendering: Blender frames are not in the visuals stage cache key; after a re-render run
  `vc build <topic> --lang es --stage music sfx visuals assemble landscape edit deliver qa licence package --force`.
- Nothing merged, nothing scheduled in Postiz. Next: owner watches both phone copies (`out/phone/`), then
  decide which Phase 9 pieces go into `pipeline/`.

## Editor, web sources, local-model eval (2026-12-18, evening; branches not merged)
- PR #13 `chore/token-efficient-rules` opened (CLAUDE.md only).
- `feat/video-editor` (stacked on `fix/local-model-3d-visuals`): visuals render scene by scene
  (`core/segclips.py`, clips in `build/<lang>/clips/`, keyed per segment, joined into render.mp4); narrator for the
  whole video (`voice.json` in the lesson, voices in `library/voices/<lang>/<name>.wav` + `.txt`); redo one scene,
  with "+ Spanish too" (`core/editor.redo_in`, schema NATIVE_SEGMENT); FilmCraft projects hold one clip per scene and
  a hand-edited one keeps its edits, only redone clips/stems swapped (`engines/filmcraft.update_edited`). `vc edit`,
  scene board buttons. Tests: `tests/test_video_editor.py`. Not yet tried: a FilmCraft swap with the real CLI.
  Landscape (16:9) copies still render whole.
- `feat/local-web-sources`: `vc research`, `vc new --research` (ddgs MIT, or SearXNG via `research.web.searxng_url`;
  pages fenced and numbered, quotes checked). LM Studio got a `web-search` MCP server (ddgs) in
  `~/.lmstudio/mcp.json` (`tools/setup_lmstudio_web.ps1`; switch it on in LM Studio > Integrations). Live check:
  NeoHorse-1-9B answered the compound-interest formula from 4 pages, 3 citations, all quotes found on their page.
- `eval/local-models-es`: NeoHorse-1-9B and Nanbeige4.3-3B (Apache-2.0, Q4_K_M, in `~/.lmstudio/models`) next to
  qwen3.5-9b on one Spanish lesson brief. Results and the ranked plan: `plan/local-models-parity.md`. Biggest gap:
  whole-script writing/revision (scripts shrink to 9-16 % of target; 9B replies run past 600 s).
- Disk: C: went to 0 MB while LM Studio held a 9B model and Blender ran; unloading the models brought back 23 GB.
  Unload LM Studio (`lms unload --all`) before renders. pip cache purged and uv cache pruned this session.

## Topic 1 EN + ES finished after the Firebat reboot (2026-12-19, branch fix/visuals-gate-last-run)
- Firebat rebooted at 16:00 during the lesson 05 ES voice clean. `vc resume topics\sound-is-a-wave --lang en es`
  kept every finished step. First resume: all ES and 04 EN OK; EN 01/02/03/05 stopped at the visuals gate on
  failures that were only in the 2026-12-14 part of their appended `visuals.log` (fix: gate reads the last run
  only). Second resume re-rendered those four EN visuals: 10/10 OK in 82.6 min. Config unchanged.
- Thumbnails: `vc thumbs --topic sound-is-a-wave` (cover frame + title, no ComfyUI image model). The overlay cut
  long titles to two 14-character lines; fixed and regenerated with `--force`.
- Both fixes, with tests, are on local branch `fix/visuals-gate-last-run` (not pushed). Nothing sent to Postiz.
  Details and paths: `docs/worklog/PENDING.md`, `docs/worklog/BUGS.md`.

## Local-model 3D videos, Stable Audio 3 on Firebat, voice cleaners (2026-12-18, branch fix/local-model-3d-visuals)
- Yesterday's LM Studio runs (job logs `.zwork/jobs/20261217-150057-d9a3.log`, `20261218-005553-31b6.log`): the
  model DID pick animated beats (assembly, scene, waveform, spectrum, scope); they failed small checks (one-part
  assembly, live beat with no demo, plot expr with Python if/else or with its x range inside, wrong scene words),
  three revisions did not fix them, and the lossy repair turned each into a statement. The Dec 17 topic rendered as
  text slides; the Dec 18 one stopped at the new visuals gate. Fix: deterministic repairs in `visuals/beats.py`
  (`assembly_as_scene`, `fix_expr`, `tidy_scene`, `tidy_assembly`, `parts_as_scene`, `live_as_scene`) and
  `visual_gate.promote`; errors tell the writer the fix; the fallback note says why. Guide: STYLE_GUIDE.md.
  Tests: `tests/test_local_model_visuals.py`.
- Stable Audio 3 Small-SFX installed on Firebat (`D:/projects/stable-audio-3`, venv `.venv`, torch 2.7.1+cu128),
  HF was already logged in; the sfx stage generated takes in a real build. No MOSS-SoundEffect files were on
  Firebat (only ComfyUI MOSS image nodes, unrelated).
- Voice cleaner comparison: kit copied to `D:/voice-cleaners`, set up with `setup_shared.ps1` (Python 3.12, one
  shared torch from the Stable Audio venv; see tools/voice-cleaners/README.md). Ran on 8 takes from `topics`
  (raw + 30 dB hiss): report `D:/voice-cleaners/out/report.md`, blind page `out/blind/listen.html`. Fixes it
  needed: Stream.FM venv lacked `torch-pesq` (+ `torchtyping`, `typeguard<3`); Resemble imports deepspeed (training
  only, no Windows build) so `run_cleaner.py` registers an empty stand-in, and maps PosixPath to WindowsPath for its
  Linux-saved checkpoint; `score.py` clips what it feeds DNSMOS (Stream.FM overshoots +-1).
  Hiss 30 dB, means: ClearVoice SE48 best on every MOS (DNSMOS 3.45, DistillMOS 4.61, floor -64 dB, spk 0.99),
  fast (RTF 0.08, ~4.3 GB). UniPASE keeps the voice best (spk 0.99, WER 0.01) but barely cleans. Resemble changes
  words (WER ~0.04). Stream.FM outputs 16 kHz only (bandwidth 8 kHz), so it is out. Listen before choosing.
- Disk: D: on Firebat hit 0 bytes free during a render (visuals stage OSError 28). Freed 2 GB by deleting the
  unused MossFormer2_SR_48K weights (only `clearvoice_gan16_sr48` needs them; setup re-downloads). Still tight.
- The test video (`topics/test-local3d-resonance-3`, qwen3.5-9b via LM Studio): 11/11 segments animated, 0 text.
  Its 45 s is under TikTok's 60 s minimum: the default length preset is shorter than the platforms' minimums.
  `vc write` does not unload LM Studio afterwards (`vc new`/`resume` do).

## Animation styles and the text-slide guard (2026-12-18)
- New topics pick an animation style: 3D (default), 2D or Manim (GUI select next to Length, `--style` on `vc new`
  and `vc plan`, more styles in `engines.visuals.styles`). Guide: `pipeline/visuals/STYLE_GUIDE.md`.
- Why: local-model videos were mostly text slides. The writer now gets the style's beats and example, the schema
  requires a visual of an allowed type, and the visuals stage stops instead of rendering text: before Manim when
  the script breaks its style, after it when any beat fell back to text (`engines.visuals.max_fallbacks`, 0).
- `vc visuals-report <topic>` shows per segment what was planned, what fell back to text and who wrote it.

## Now (2026-12-10)
- Roadmap v3 is the plan of record: `plan/roadmap-v3.md` (checklist). Older sections below are history.
- PR #1 `fix/phase0-data-loss-and-safety`: rebuilds keep review/publish state, hand-edited FilmCraft
  projects kept, brain gets no tools, GUI guard, safe expressions. 31 tests (`python -m pytest`).
- PR #2 `chore/phase1-foundation` (stacked on PR #1): one config loader, GUI settings per PC, pyproject,
  ruff, pre-commit, CI on Windows, CLAUDE.md and `.claude/` setup. `pipeline/patches/` removed.
- PR #3 `feat/phase2-brain-structured`: every LLM call has a JSON schema (`brain/schemas.py`), fact-check
  re-review after a revision, `vc eval` with `evals/golden.json`.
- PR #4 `feat/phase3-formats`: word-timed .srt/.vtt captions, optional 16:9 copy (`landscape` stage),
  `vc compile` for long-form with chapters.
- Phase 4 PR `feat/phase4-audio`: voice cache key holds the sampling (first build after merge re-voices every
  lesson once), Qwen3-TTS fallback voice (Apache-2.0, off until its venv exists: setup lines at the top of
  `pipeline/engines/qwen3_tts.py`). Its MOSS-SoundEffect SFX engine was replaced by Stable Audio 3 (2026-12-16).
  Each Drama 3 line now hears the two lines before it (`engines.voice.drama3.context`, audio.cpp
  `previous_takes_file` in one `--request-sequence` session) so the tone carries over; the first build after
  merge re-voices every lesson once. To check on the Windows PC: one lesson by ear, and
  `build/<lang>/logs/drama3-cli.log` for "max_tokens reduced" or "generation budget reached".
- Phase 5 PR `feat/phase5-editing`: every build writes `edit/lesson.otio` for Kdenlive (stems or clips
  layout); FilmCraft command ids moved to `config/filmcraft-commands.json`.
- Phase 6 PR `feat/phase6-gui-jobs`: GUI jobs in `.zwork/jobs/jobs.db`, cancel kills the whole process tree
  (Windows Job Object), one batch run at a time, length presets set the length (`vc new --preset micro`),
  language chips only for languages with a narrator voice.
  Only one GUI per PC (`.zwork/jobs/gui.lock`); a second start opens the first one. Publish jobs keep
  running if the GUI closes. Batch and GUI locks are OS file locks, so a crash never leaves them stuck.
- Phase 7 PR `feat/phase7-publishing`: every post states its privacy (private / SELF_ONLY by default),
  Postiz rate from config, horizontal YouTube upload, thumbnail prompts from the script, analytics totals fixed.
- Phase 8 PR `feat/phase8-two-pcs`: no drive letters in config or scripts (`{projects}` token), per-PC library
  index in `.zwork/`, WinGet configuration in `config/winget/`, Syncthing for library audio and models
  (`plan/two-pcs.md`). Roadmap v3 checklist complete.

## 2026-12-13 — branch fix/local-brain-visuals (uncommitted): report picks + four approved features
- Poly Haven HDRI lighting for Blender 3D scenes (`light` word in the scene beat; auto "studio" for metal, glass,
  soft and model items). CC0, cached in `library/hdri/polyhaven/` with licence sidecar.
- Synth demos: `{"type":"synth","patch":"warm pad",...}` plays Surge XT (GPL-3) through pedalboard in one worker
  per lesson (`sound/plugins.py`, `sound/vst_render.py`); saw-wave fallback when Surge is missing.
- `score` beat: MusicXML -> MuseScore 4 (GPL-3) PNG laid over the render (`engines/notation.py`).
- `vc trellis image.png`: TRELLIS.2 image -> GLB through ComfyUI native nodes. 512: 66 s, peak 7.96 GB on the
  3070. 1024 is not usable on 8 GB (14 min for the first upsample step while LM Studio also held VRAM).
- Word-by-word burned captions (`captions.burned.style "words"`, the default now): the word being said lights in
  the accent colour, timed by the narrator's takes (faster-whisper) -> `build/<lang>/words.json`. pycaps was
  checked and not used (it re-transcribes, renders in Playwright and re-encodes the video). Also fixed: a cue
  swapped mid-wait was drawn under the next one (both styles).
- `illustration` beat + `vc image "prompt"`: pictures of ideas from the thumbnails' ComfyUI image workflow
  (`engines/comfy_images.py`, `engines.images`), same licence gate, cached in `library/images/generated/`.
  Not tried for real: no image model is installed in ComfyUI on this PC (export the Ming workflow first).
- Scene board in the GUI lesson drawer: edit one scene's line, on-screen words and beat JSON; "Preview this
  scene" renders that segment alone (`vc scene topics\x --lesson L --lang en --segment s03`, ~10 s); "Remake the
  video" approves and rebuilds the lesson (only changed lines are re-voiced). Lessons with their own scene.py
  can't be previewed.
- Article/URL/PDF -> video: `vc new --from <url|pdf|txt>` (also `vc plan --from`, `vc source <ref>` to look, and
  the GUI New topic field). trafilatura (Apache-2.0) + pypdf (BSD-3); text kept in `topics/<t>/source.txt`,
  fenced as data in the plan, write and fact-check prompts; the source is credited first in each script.

- GUI Delete button per video (list only, or delete its files from disk: build, voice, out and publish folders
  of that lesson x language only; tick-to-confirm). Tested on fake projects only.
- Failed compression build (2026-12-13): (1) qwen3.5-9b named demo segments `s01_demo`; `schemas.mend` now
  renumbers bad/duplicate segment ids instead of failing; (2) LM Studio calls ran to the 10-min timeout (once
  while a TRELLIS test held the GPU, once a runaway reply): replies are capped (`brain.lmstudio_max_tokens`
  4000, one cooler retry) and a timeout is no longer reported as "unreachable"; `vc trellis` / `vc image` take
  `gpu.lock`. Rebuilt with `vc resume`: all three ES videos OK, but the local model's scripts are thin (10-35 s,
  nearly all `statement` beats; their checks fail but don't stop the build). Rewrite them with Claude.
- `vc resume topic` + GUI "Resume" on failed jobs and "Resume from failed step" per video: writes only the
  missing scripts, then builds without --force (the stamps skip everything already made).
- Ideogram 4.6 in ComfyUI (`engines.images.engine "ideogram-4.6"`, partner node, paid): needs
  `COMFY_ORG_API_KEY` in the environment and caps at `max_paid_per_run` (3); no paid image made yet. Licence:
  Ideogram ToS gives the output to the user; Comfy lists the commercial licence for local ComfyUI as "Pending".
- Brain = Claude CLI on the owner's plan: Settings > Brain "Claude (CLI, your Claude plan)" order
  (`claude-cli`, `lmstudio`, `ollama`) is the default; the paid API orders must be picked. `claude -p` runs with
  the API-key variables removed (`llm.cli_env`). Each GUI job shows which brain answered. This PC's
  `pipeline.local.json` was switched to it (old copy: `.zwork/pipeline.local.json.before-cli-2026-12-13`).
- `assembly` beat (3D toon assembly, `engines/assembly_spec.py` + `engines/blender_assembly.py`): parts drop,
  snap, slide, explode, swap material; orbit/macro/push_in/pull_out; glow/spark/current; caption words timed to
  narration words; stills check (out of frame -> camera pulls back) before the full render. ~1.4 s a frame at
  720x960 with Freestyle outlines. Topic guide line `3D style: toon|flat` sets the default look (no guide has it
  yet). Samples: `topics/how-a-dynamic-mic-works` (assembly), `topics/how-the-cassette-went-portable` (photo,
  Poly Haven models, EffectCraft title, icons), both hand-written scripts.
- Speech enhancement test (not in the pipeline): `D:/projects/speech-enhance-test/compare/RESULTS.md`.
  Resemble Enhance restores the highs (6.8 GB VRAM); DeepFilterNet/ClearerVoice only denoise.
- Brand kit (`core/brand.py`, GUI Settings > Brand kit, `tests/test_brand.py`): `config/brand/brand.json` +
  files in `library/brand/` (uploads; a replaced file goes to `.zwork/brand-kept/`). Colours and fonts reach
  `lesson_scene.py` through `VC_BRAND` (Visuals/Landscape params, so a change re-renders); watermark (logo, corner,
  opacity, size, inside the vertical safe area), intro and outro are added by Deliver (`brand.apply`, hashes in
  its params). The default kit is the current look and changes nothing. No open-source kit tool exists to reuse.
- Long video to Shorts (`core/shorts.py`, `vc shorts <video|topic> [--lesson] [--count] [--mode fit|crop]`, GUI
  "Make Shorts" per video and per compiled long video, `tests/test_shorts.py`, config `shorts`): faster-whisper
  words -> sentences -> brain picks sentence ranges (schema `SHORTS`; fallback by position) -> ffmpeg cut, 9:16
  (fit = whole frame over a blurred fill; crop) -> ASS word captions (only for a horizontal source by default) ->
  brand watermark. Checked AI-Youtube-Shorts-Generator (MIT; paid MuAPI / OpenAI keys, face crop) and FunClip
  (MIT; FunASR stack, paid/g4f LLM, no reframe): not used as deps; the highlight prompt shape and score dedupe
  are borrowed with credit in the module docstring. Output: next to the video in `shorts/<name>/`, or
  `topics/<slug>/out/shorts/<lesson|long>/<lang>/`; the GUI Delete takes a video's Shorts too.
- Progress popup (GUI "Details & log" on Now running, or double-click a job; `/api/job_detail`,
  `tests/test_progress_popup.py`): each stage with its time (`progress.stage_timeline`), the running stage's own
  log (voice model, Manim, Blender, ffmpeg output), the whole job log, the queue (running, waiting #n, finished,
  with Cancel) and who holds the GPU. `gpulock` now also writes `.zwork/gpu.who` (the lock's bytes are unreadable
  while held). The GUI queue was already real (SQLite, one job at a time); builds started from a terminal or by
  Claude are outside it and only share the GPU lock: the popup names them.
- Queue (`core/jobs.py`, `tests/test_job_queue.py`): a `pos` column (added to an old table on open) orders
  waiting jobs; `move` (up/down/top/bottom) and `edit_queued` work only while a job waits. On start-up
  `recover(carry_on=server.carry_on)` queues a job cut off by closing the GUI first in line: build/new/write/
  resume -> `vc resume` on its topic with its lessons and languages (finished stages kept); Shorts and a `vc new`
  without a plan run again as they were; installs and publishing are never re-run. GUI: popup queue has up,
  down, run next, Edit (new-topic fields re-checked by `check_new_topic`; build jobs: lessons, languages and,
  before the script exists, the lesson's brief in plan.json, old plan kept in `.zwork/plan-kept/`).
- Sinwave Topic 1 (`topics/sound-is-a-wave`, EN, youtube_mid, series waves, guide music): plan hand-written from
  the owner's brief (promise, facts with numbers verbatim, avoid list, sources per lesson; lengths 210/180/270/
  240/180 s); queued as five GUI jobs `vc resume ... --lesson <id> --lang en` (2026-12-14).

## 2026-12-14 — same branch (uncommitted)

- **Voice cleanup** (`clean` stage after `voice`): Resemble Enhance denoiser only (MIT code + weights), picked from
  the TTS-hiss test (`D:/projects/speech-enhance-test/compare/RESULTS.md`). `audio.voice_clean` (enabled, strength
  0-1 blend, device cpu|cuda, python per PC). Off by default; GUI Settings has On/Off + strength. Raw takes kept;
  pace reads `build/<lang>/voice-clean`. Engine: `pipeline/engines/voice_clean.py`. Tests: `tests/test_voice_clean.py`.
- **ACE Music V1 Flash** wired as music engine `ace-music-flash` (`build.acemusic_command`, `fit_bed_command`,
  `music_licence`). Licence: community licence, commercial OK under US$500k/yr revenue, no training on outputs.
  Not the default until the install on Firebat renders a test track; then ACE-Step 1.5 (models + env) is deleted
  (owner's request). Tests: `tests/test_acemusic.py`.
- **Queue pauses on the Claude plan limit** (`core/quota.py`, `server.after_quota`): the stopped job is queued again
  first and the worker waits until the printed reset time; popup shows "Queue paused" + Start now. The overnight
  message ("You've hit your 5-hour limit · resets 2:50am") didn't match `llm.QUOTA_RE`; fixed. Tests: `tests/test_quota_pause.py`.
- **3D assembly framing**: shots fit a box (width and height apart) instead of a ball round the diagonal, so exploded
  parts fill the frame; a close shot also frames every part that moves or changes during it; macro/pull-out end at
  the fit, never inside it; the stills check wants a close shot's parts 95 % inside. Needs a GPU re-render of
  `topics/how-a-dynamic-mic-works` to confirm.
- Topic 1 (`topics/sound-is-a-wave`): all 5 lessons built, checked against their fact sheets and sent to the owner
  as 720p review copies (`.zwork/review/topic1-0*`). Lesson 4 s43 now states helium ~927 m/s (bars air 331 vs
  helium 927; old script kept as `script.en.before-helium-fix.json`). Lesson 2 still never says A4 = 440 Hz is a convention.
- **Live panels (waveform/scope/spectrum)**: `live._vm` makes an `OpenGLVMobject` under `--renderer=opengl` (plain
  `VMobject` was refused by OpenGL's VGroup, so every scope beat failed to a statement). Every update now draws at
  the panel's current scale (`live._k`), so a panel shrunk by a two-panel layout no longer spills past its frame.
  Tests: `tests/test_live_opengl.py`.
- **Demo levels**: a recipe with a `gain` step keeps its absolute level (`recipe.keeps_level`, meta `level: absolute`);
  `audio.mix` moves all such demos by one shared gain, and `lesson_scene._clip` scales the drawn wave by
  `recipe.display_gain`, so "+6 dB" sounds and looks twice as tall. Tests: `tests/test_demo_levels.py`.
- **Local-only mode**: `vc --local ...` (or `VC_LOCAL_ONLY=1`) keeps every brain role on LM Studio/Ollama and turns
  off paid image engines (`config.local_only`); a re-queued job keeps `--local`. After writing, `vc new`/`resume`
  unload the LM Studio models this run loaded (`llm.release_lmstudio`) so voice/Blender get the VRAM.
  Small-model guards: the planner keeps at most the lessons asked for; a revision that drops whole segments
  without being asked gets them back (`writer.keep_unasked_cuts`; shorter sentences are kept); assembly parts
  with no id get one (`beats.repair`); `vc new --scene-style 2d|2.5d|3d` sets the topic default for scene beats
  that name no style (`writer.scene_style_default`). The owner's `--note` now reaches the writer too.
  Tests: `tests/test_local_only.py`.
- **Baseline eval** (`evals/baseline-v1/run.py`, results in `evals/baseline-v1/results/summary.md`): Bionic
  (LM Studio qwen3.5-9b) vs Claude on 12 briefs. Claude passes far more gates; Bionic needs ~5x the revision
  rounds and leans on statement beats. Level 4 (renders) still to fill in.
- **GUI tunnel guard**: `gui.remote_hosts` (in `pipeline.local.json`) lists hostnames that may reach the GUI only
  with Cloudflare Access's `Cf-Access-Jwt-Assertion` header (`server.request_allowed`). Tunnel at
  studio.sinwav.es not set up yet: needs `cloudflared` (install waiting on a Windows prompt) and the owner's
  Cloudflare sign-in; the Access policy must be live before the hostname routes to the GUI.

## Next
1. Owner: on the Windows PC, run `python -m pytest` and one short build of a new lesson to confirm `claude -p --tools ""` works with the subscription login.
2. Owner, optional: set up the Qwen3-TTS venv, then `engines.voice.fallback = "qwen3-tts"`.
   Sound effects (2026-12-15): Stable Audio 3 Small-SFX is the generator (MOSS removed);
   setup, licence and credit in `pipeline/sound/SFX_GUIDE.md` (accept the terms on Hugging Face and log in once).
3. Owner: open one lesson's `build/<lang>/edit/lesson.otio` in Kdenlive (File > Import > OpenTimelineIO).
4. Owner: in the GUI, start a build and press Cancel; Task Manager should show no ffmpeg/Manim/PowerShell left.
   Then start `vc gui` a second time: it should only open the browser on the first GUI.
5. Owner: when you want videos to go live, set `publishing.privacy` to public / PUBLIC_TO_EVERYONE in
   `config/pipeline.local.json` (or per video in package.json "privacy"). Check with `vc publish --dry-run`.
6. Owner, second PC: follow `plan/two-pcs.md` (winget configure, Syncthing for `library` and `models`).

## Gotchas
- `tools/sync.ps1` stops on uncommitted edits: keep per-PC settings in `config/pipeline.local.json`.
- `--bare` on `claude -p` needs an API key; use `--tools ""` instead.
- Voice fallback re-voices the whole lesson (never two voices in one video); retakes stay on the engine used.
  Both engines key their lines in `voice/<lang>/voice-manifest.json`, so each re-voices any line the other
  made; nothing is deleted before the fallback is known to start.
- A `--request-sequence` call to audio.cpp takes no request options from the command line (it rejects
  them): sampling goes in each request of the JSON.
- Never `os.kill(pid, 0)` on Windows to test a pid: it ends the process. Use `core.proc.pid_alive`.

---

**Written 2026-12-06 · resume from this file alone.**
Read time: 8 minutes. Everything below is verified against the workspace as it stands, not against intention.

> **One thing first:** the two background workflow runs (`dwfrun-cbcadf23…`, `dwfrun-fed3e172…`) were killed by their token ceiling and then the workflow engine itself was removed by an update. **They cannot be resumed, inspected or answered.** Their scripts survive in `flows/` as archive only. Do not look for that engine's tools. If a workflow is wanted again, the request must be re-sent with the workflow button in the composer.

> **Current state (2026-12-07, 22:45) — read this before anything below.** Channel **Sinwave** (sinwav.es, EN + ES). Milestones M1–M9 are built; the commands are `vc.bat` / `pipeline/vc.py` (`new --next`, `build`, `batch`, `backlog`, `library`, `publish`, `thumbs`, `analytics`, `inbox`), GUI in `GUI.bat`. Status per milestone: `plan/roadmap.md` §4. Postiz and Cloudflare: `plan/postiz-cloudflare-setup.md`. Each deploy keeps the previous files in `.zwork/backup-*/before.tgz`. First real topic `topics/what-is-a-sine-wave`: **done 2026-12-07 19:22**, 4 lessons x EN+ES, all QA passing (loudness -14 LUFS, ASR match 0.95-1.0), FilmCraft projects and publish packages in `out/publish/`. Fixes made on that run: voice check decodes audio itself (PyAV 19 broke faster-whisper's decoder); Claude usage-limit errors stop writing cleanly; source lines only show real publications and sit under the title on phones; visuals shrink to stay clear of long captions. Start runs by double-clicking the .bat files.

---

> **Roadmap v2 (2026-12-06):** the project is now an automated micro-learning factory with a GUI. The authoritative plan is **`plan/roadmap.md`** (milestones M0–M8). The P2–P10 sections below are kept for their technical notes; their new homes are mapped in roadmap §5.

## 0. Resume in 60 seconds

```bash
cd "<project folder>"   # e.g. F:/projects/video creator on the studio PC
python pipeline/orchestrate.py capabilities                     # what this machine has
python pipeline/orchestrate.py --dry-run --project pipeline/examples/demo
python pipeline/orchestrate.py validate --project pipeline/examples/demo
python pipeline/orchestrate.py licence check --project pipeline/examples/demo --all
```

Expected: `capabilities` shows RTX 3070 / 8192 MB / ~6720 MB free, FFmpeg and OBS present, Ollama/Blender/Resolve absent. Dry run resolves 11 stages and prints `MISSING` for script, voice, visuals, captions. Validate returns `{"valid": true}`. Licence check returns 0 fail, exit 0.

Then read `REPORT.md` §2 (install order) and `plan/architecture.md` §2 (stage graph). Pick up at **task P1** below.

---

## 1. Locked decisions — do not re-ask

| Question | Answer | Consequence |
|---|---|---|
| Hardware | **RTX 3070, 8 GB VRAM, Windows** (measured 6720–6900 MB free, varies with what is running) | All T0 sizing is against 6.7 GB, never 8 |
| Scaling | Config-only up to 16 / 24 / 32 GB (5090 class) and down to CPU | Tier lives in `pipeline/config/tiers.json`; never fork a stage |
| Budget | Free core; paid only where it clearly wins | Resolve Studio US$295 and Reaper US$60 approved |
| Scope | Full build: research + architecture + skill + runnable scripts | Delivered; remaining work is wiring and validation |
| Existing stack | Resolve/Fusion, AE/Premiere, Blender, FL Studio, Ableton/Max, TouchDesigner, OBS | Treated as anchors, not things to replace |
| Content | Music, audio engineering, video, realtime graphics; YouTube + Shorts/Reels/TikTok | Capture and beat-sync are the core value |

**Standing preferences:** licence safety beats convenience; no default-AI-looking assets; the software being taught must be visibly driven on screen.

---

## 2. What exists

| Path | State | Purpose |
|---|---|---|
| `REPORT.md` | complete | The reading layer: install order, tier table, 9 verdicts, licence red flags, build order |
| `research/00-brief.md` | complete, 218 lines | The shared contract: 14 slots, T0–T3/CPX ladder, entry shape, commercial-use test |
| `research/01-motion.md` | complete, 242 | Blender, Manim, Fusion, AE, TouchDesigner, Cavalry/Houdini rejections |
| `research/02-audio-analysis.md` | complete, 338 | librosa + Beat This!, BeatNet, features contract, calibration |
| `research/03-daw.md` | complete, 296 | FL/Ableton vs Reaper, mastering chain, headless limits |
| `research/04-local-models.md` | complete, 387 | Model table with licences, VRAM matrix, blocked list |
| `research/05-edit-finish.md` | complete, 225 | Resolve scripting, FFmpeg ladder, OTIO spine, platform specs |
| `research/06-assets.md` | complete, 258 | CC libraries, APIs, `provenance.json`, platform lock |
| `research/07-fx.md` | complete, 230 | Bench Light/Sound, measured filter timings, baked-vs-live |
| `research/08-capture.md` | complete, 242 | OBS 33 stack, VoiceMeeter routing, controllers, markers |
| `research/09-skill-standards.md` | complete, 221 | Package format, manifest schema, licence gate, portability |
| `plan/architecture.md` | complete, 165 | Stage graph, JSON contracts, tier matrix, risks, build order |
| `skill/video-creator/SKILL.md` | complete, 94 | When to use, pipeline table, decision rules, gates, degradation ladder |
| `skill/video-creator/manifest.json` | complete | 11 stages, required binaries, licence gate as data, exit codes |
| `skill/video-creator/references/*` | complete, 5 files | tools · models-and-licences · capture-and-control · delivery-specs · agent-portability |
| `skill/video-creator/install.py` | complete, 102 | Generates Cursor `.mdc`, `AGENTS.md` block, `gemini-extension.json`, Claude hint |
| `pipeline/orchestrate.py` | complete, 217 | `vp` CLI: run / capabilities / licence / validate, cache, dry-run |
| `pipeline/stages.py` | complete, 191 | 11 stage builders; checkpoint and native modes |
| `pipeline/adapters.py` | complete, 110 | Binary/module detection, GPU probe, tier suggestion |
| `pipeline/licence.py` | complete, 66 | Deny-by-default gate, exit 3, names the file |
| `pipeline/schema.py` | complete, 85 | Dependency-free JSON-Schema subset |
| `pipeline/tools/features.py` | complete, 93 | Audio → `features.json`; exits 5 when librosa missing |
| `pipeline/config/tiers.json` | complete | T0–T3 + CPX; the only file that changes on new hardware |
| `pipeline/examples/demo/` | complete | Valid `project.json`, `topic.md`, `script.json`, `licences.json` |
| `flows/*.ts` | archive | The two dead workflow scripts; reference only |
| `dist/*.zip` | complete | `video-creator-skill.zip` (skill + pipeline + architecture), `video-creator-research.zip` |

---

## 3. What was measured, not assumed

| Fact | Value | How |
|---|---|---|
| GPU | RTX 3070, 8192 MB total, **6720–6900 MB free** depending on what is running | `nvidia-smi` via `vp capabilities` |
| Toolchain | FFmpeg present, OBS present; Ollama, Piper, Blender, Resolve, WhisperX, librosa, torch absent | `vp capabilities` |
| Mix chain | **−14.0 LUFS, peak −9.0 dBFS**, 48 kHz `pcm_s24le` | `vp run --from mix --to mix` on synthesised voice + bed |
| 4K encode | `h264_nvenc` 5.3× realtime, `hevc_nvenc` 4.7×, `x264 veryfast` 0.5× | research/07 bench |
| Bench Light | 3-layer texture stack 2.6× realtime at 1080p | research/07 |
| `lut3d` | 0.9× realtime — ~11× the cost of `curves` | research/07 |
| Licence gate | CC-BY-NC record denied with path, **exit 3** | tested |
| Failure honesty | missing librosa → **exit 5**, not cached, not reported as success | tested |
| Checkpoint | `music` stops with an instruction, exit 0, satisfied when `music/bed.wav` exists | tested |
| Cache | hit only when key matches, result ok, and outputs exist | tested |

---

## 4. Pending work — ordered, with done-conditions

### Automation status — 2026-12-06
First end-to-end automated project: `projects/fourier-30s` (EN + ES Short). **`MAKE fourier-30s.bat`** → `tools/make_video.ps1` runs voice (Drama 3 GGUF via audio.cpp @4faef96, `tools/drama3/`), timing fit, Manim render, mix and licence check with no input.
- GPU work runs on Windows only: the desktop app's Linux VM has no GPU and no Hugging Face access; computer use grants File Explorer at click tier only.
- A queue/worker that lets an agent session launch Windows jobs was **deliberately not built**: it would give a remote session command access to the PC around the app's permission model. For agent-driven runs, run Claude Code locally on the Windows machine instead.
- Build note: audio.cpp's `build_windows.ps1` misses VS 2026 (installs to `...\Visual Studio\18\`); `setup.ps1` passes `-VsInstall` from vswhere. VS 2019 (MSVC 19.29) fails to compile it.
- Perf on the 3070: ~11 s of compute per line, ~95 s model load; VRAM peak ~7.6 GB with all 40 expert layers on CPU.
- Next: fold `make_video.ps1` into `pipeline/orchestrate.py` stages (voice/visuals/assemble/deliver) so other projects get the same path.

### P1 · Licence verification pass — **DONE 2026-12-06**
All listed items read on primary sources; `references/models-and-licences.md` rewritten with `VERIFIED` / `CONDITIONAL` / `DENIED` / `UNVERIFIABLE` + URL per row. Zero `unread` on the default path.
**Changed verdicts:** Vital, Valhalla Supermassive, stable-ts, RIFE, Fontshare, Quaternius, Mazwai, AnimateDiff (official) → VERIFIED. LTX-Video → CONDITIONAL (must label output as machine-generated). Kilohearts Essentials → CONDITIONAL (check licence type in account). SwinIR → CONDITIONAL (weights unlicensed). OpenAIR → per-IR CC-BY only. **EchoThief → DENIED.** Illustrious, Pony v6 → DENIED. TDR Nova → UNVERIFIABLE (no EULA online; use ReaXcomp/ReaEQ).
**Gate code changed (`pipeline/licence.py`):** missing `credit_line` now **fails** (was a warning, contradicting the doc); new `disclosure_required`/`disclosure_line` condition; deny patterns added for the real HF strings `coqui-public-model-license`, `stable-audio-community`, `fair-ai-public-license`, plus `mixkit-restricted`, `remarc`. Tested: demo exit 0; 9-record adversarial set → 6 denied with reasons, exit 3.
**Fish Audio re-checked:** Fish Speech/OpenAudio (CC-BY-NC-SA) and S2-Pro (Research License) denied; Drama 3 (Community License v1.0, < US$500k) conditional but needs ~37 GB of weights, so T3/cloud only; hosted app commercial only on paid plans.
**Open decision for the owner:** opt in to the revenue-capped licences — Stability Community (SD 3.5, Stable Audio Open; < US$1M + registration) — Stability still off. **Fish Audio Community (Drama 3) opted in 2026-12-06**: owner confirmed revenue < US$500k incl. affiliates; re-confirm quarterly. Drama 3 needs ≥48 GB GPU memory → cloud GPU or Fish API, not the 3070.

### P2 · `pipeline/tools/plates.py` — Blender plates worker
**Why:** `visuals` is a checkpoint only because this file does not exist. It is the difference between a demo and a working pipeline.
**How:** `blender -b -P plates.py -- script.json analysis/features.json visuals/`. Emit ProRes 4444 `yuva444p10le` at 1920×1080 for title cards, lower thirds and chapter stings, plus `visuals/manifest.json` naming engine, version, seed, frame count. Quantise cue times to `features.json.beat_grid.times_s` within ±1 frame.
**Done when:** `vp run --from visuals --to visuals` produces `visuals/manifest.json` and a playable alpha file on the demo project.

### P3 · Edit assembly — `tools/assemble.py` or Resolve automation
**Why:** `edit` is a checkpoint; `deliver` needs `edit/roughcut.mov`.
**How:** prefer the Resolve `resolve` module (Studio). Fallback: OTIO build from `markers.json` + `voice/manifest.json` + `visuals/manifest.json`, then FFmpeg concat. Keep a 40-line `timeline.json` reader you own — OTIO is 13 months stale.
**Done when:** a 5-minute demo produces `edit/timeline.otio` **and** `edit/roughcut.mov` without manual cutting; steps become chapters from marker labels.

### P4 · Capture kit — `tools/markers.ahk` + OBS export
**Why:** the whole chapter/cut system depends on the marker hotkey actually existing.
**How:** AutoHotkey v2 script: key 6 appends `{"t_s":…,"kind":"step","label":"…"}` to `capture/markers.json` atomically (write temp + replace); key 7 the same with `kind:"retake"`. Export the OBS scene collection and Advanced Scene Switcher macros to `capture/`.
**Done when:** a 60-second recording yields a `markers.json` that passes `schemas/markers.schema.json`, and OBS scenes restore from the export.

### P5 · Music worker — `tools/music.py` (ACE-Step)
**Why:** `music` is a checkpoint; ACE-Step is the free, Apache-2.0 way to unblock it without FL.
**How:** call ACE-Step, write `music/bed.wav` 48 k/24-bit plus `music/licence.json` (the gate reads sidecars). Never let the worker emit a track whose model has no licence record.
**Done when:** `vp run --from music --to analysis` runs end to end and `features.json` lands with confidence ≥ 0.6.

### P6 · Install the runtime and shoot the first 60-second video
**How:** FFmpeg (present) → `pip install librosa numpy soundfile` → `pip install beat-this` → Ollama + `qwen3:8b` → Piper + one `onnx` voice → WhisperX → OBS 33 + websocket 5. Then `vp run --project demo --tier T0` from `script` to `deliver`.
**Done when:** `deliver/manifest.json` exists with one output at −14 LUFS ±0.5, true peak ≤ −1 dBTP, captions sidecarred.

### P7 · Tier validation T1 / T2
**Why:** the scaling promise is untested above T0.
**How:** on borrowed hardware (or cloud), change only `config/tiers.json`; `--dry-run --tier T2` must show FLUX.1-schnell, Wan 2.2 5B, RoFormer. Render one 60-second cut.
**Done when:** one real T2 render completes and the run manifest differs from T0 only in model/resolution fields.

### P8 · Asset downloader + provenance
**How:** adapters for Pexels, Pixabay, Freesound (CC0 filter), Poly Haven, Wikimedia; each writes `provenance.json` with `{source, source_url, author, licence, licence_url, retrieved_at, credit_line, platform_scope, terms_snapshot_sha256}`. Content-hash dedupe. No API keys in the repo.
**Done when:** 10 downloaded assets pass `vp licence check`, and one required attribution appears in a rendered credit slide.

### P9 · Platform delivery
**How:** from one master produce 16:9, 9:16 with subject-aware reframe (not centre crop), burned ASS for vertical, sidecar SRT for 16:9; thumbnail 1280×720; chapters from markers.
**Done when:** three outputs validate against `references/delivery-specs.md` and `deliver` fails correctly when one is out of spec.

### P10 · Host installation, for real
**How:** `python skill/video-creator/install.py --target <repo> --host all --dry-run`, then for real in one real agent install (Claude Code, Cursor, Codex or Gemini CLI). Confirm the pointer loads and the agent can run `vp capabilities`.
**Done when:** one host other than a bare shell has executed a full dry run from the skill alone.

### Blocked / waiting
- **Nothing is blocked on code.** P1 needs only an hour; P2–P5 need authoring.
- **Optional:** MCP facade (6 tools) — deliberately disabled until a host needs it.

---

## 5. Do-not-do list

1. **Never** pass a blocked model or asset through the gate to "make it work". Blocked: XTTS-v2, F5-TTS, Fish/OpenAudio, MusicGen, FLUX.1-dev, Illustrious, Pony v6, Wav2Lip, EchoThief IRs, Mixkit Restricted, Cavalry Starter, Houdini Apprentice, Notch Indie, BBC SFX, Sketchfab editorial, Jamendo free, Uppbeat off-platform, YouTube Audio Library off-platform.
2. **Never** use WebM/VP9 alpha as a master — FFmpeg writes it but cannot read its own alpha back. Master is ProRes 4444 `yuva444p10le`.
3. **Never** put `lut3d` in the assembly pass (0.9× realtime vs `curves`).
4. **Never** cache a failed stage or report a cache hit without proving outputs exist — this was a real bug, already fixed; do not regress it.
5. **Never** claim FL Studio or Ableton render headlessly. They do not; Reaper `-renderproject` does.
6. **Never** paste `references/` into `AGENTS.md` or `contextFileName` — it truncates silently at the host ceiling.
7. **Never** treat 8192 MB as available. Plan against 6720–6900, whichever is lower at the time.
8. **Never** buy before re-reading the licence page; terms move, and Videvo disappeared during this build.

---

## 6. Unfinished audit debt

Licence debt from the original list was cleared on 2026-12-06 (see P1). Still `unread`, therefore denied until someone reads it:

- **TDR Nova** — no EULA published online; read the installer's licence screen locally.
- **Kilohearts Essentials** — confirm which licence type the account shows.
- Rawpixel API terms.
- **Resolve free build's `resolve` module** — the reason the architecture says buy Studio.
- CogVideoX and HunyuanVideo texts were not re-read (not on the T0 path).
- Non-YouTube platform specs (duration caps, bitrates, safe areas).
- Controller prices for TourBox, ShuttlePRO v2, SpaceMouse, Monogram, Launchpad, APC64, Faderport, X-Touch, Push 3, nanoKONTROL2, BeatStep (one group, none read).

---

## 7. Workflow history (dead)

| Run | Result | Where its output went |
|---|---|---|
| `dwfrun-cbcadf23-e77a-4720-96f0-bea68bb014f4` | stopped at token limit (5.5M) after 6 research files | `research/00–04`, `06` |
| `dwfrun-fed3e172-a21f-4646-9d21-5e161486a859` | stopped at token limit (2.0M) after 10 research files | `research/05`, `07`, `08`, `09` |
| Engine | removed by an update | runs cannot be resumed/inspected/stopped |

Consequence: no adversarial verification pass ran, and the architecture/skill/pipeline/report were authored directly rather than by subagents. That is why §6 exists and why P1 is the top task.

---

## 8. Quick reference

**Tiers** — `pipeline/config/tiers.json` (`T0`, `T1`, `T2`, `T3`, `CPX`). Change tier, change nothing else.

**Exit codes** — `0` ok · `1` stage failed · `2` usage · `3` licence denied · `4` schema invalid · `5` tool missing · `6` repair budget spent.

**Contracts** — `pipeline/schemas/{script,features,markers}.schema.json`; deliver manifest in `references/delivery-specs.md` §6.

**Commands**
```bash
python pipeline/orchestrate.py capabilities
python pipeline/orchestrate.py --dry-run --project <ep>
python pipeline/orchestrate.py run --project <ep> --tier T0 --from script --to analysis
python pipeline/orchestrate.py licence check --project <ep> --all
python pipeline/orchestrate.py validate --project <ep>
python skill/video-creator/install.py --target <repo> --host all --dry-run
```

**Checkpoints** — `music`, `visuals`, `capture`, `edit` are satisfied by their artefact existing. That is deliberate; do not "fix" it into a silent fallback.

---

## 9. Machine-readable state

```json
{
  "project": "video creator",
  "as_of": "2026-12-06",
  "status": "research+architecture+skill+pipeline delivered; runtime wiring pending",
  "locked": {"gpu": "RTX 3070 8GB (6720MB free)", "budget": "free core + approved Resolve Studio/Reaper",
             "scale": "config-only to 16/24/32GB and CPU", "stack": ["Resolve","AE/Premiere","Blender","FL","Ableton","TouchDesigner","OBS"]},
  "verified": ["compileall exit 0","dry-run 11 stages exit 0","licence deny exit 3","validate exit 0",
               "missing dep exit 5 not cached","mix -14.0 LUFS peak -9.0 dBFS"],
  "tasks": [
    {"id": "M0", "title": "first automated Short (fourier-30s EN+ES)", "status": "done", "done_at": "2026-12-06", "blocked_by": null},
    {"id": "P1", "title": "licence verification pass", "status": "done", "done_at": "2026-12-06", "blocked_by": null},
    {"id": "M1", "title": "pipeline core: config, stage contracts, engine registry, hash cache, Drama 3 server mode", "status": "done", "done_at": "2026-12-06", "blocked_by": null},
    {"id": "M2", "title": "brain: topic -> lessons -> scripts (guidelines doc, Claude + Ollama fallback)", "status": "v1 built, needs a real-model run", "blocked_by": ["M1"]},
    {"id": "M3", "title": "visuals: beat DSL -> Manim templates, render-and-inspect loop", "status": "v1 built (10 beats)", "blocked_by": ["M1"]},
    {"id": "M4", "title": "audio: Drama 3 server, ACE-Step 1.5 beds, FX library/web/generate, mix", "status": "pending", "blocked_by": ["M1"]},
    {"id": "M5", "title": "edit & export: timeline.json -> FilmCraft .fcproj -> MP4 per language x format", "status": "pending", "blocked_by": ["M1"]},
    {"id": "M6", "title": "GUI: chat, options, queue, previews", "status": "pending", "blocked_by": ["M2", "M5"]},
    {"id": "M7", "title": "scale & QA gates", "status": "pending", "blocked_by": ["M6"]},
    {"id": "M8", "title": "publishing (opt-in)", "status": "later", "blocked_by": ["M7"]}
  ],
  "dead_runs": ["dwfrun-cbcadf23-e77a-4720-96f0-bea68bb014f4", "dwfrun-fed3e172-a21f-4646-9d21-5e161486a859"],
  "engine": "removed by update; runs not resumable"
}
```

## 2026-12-06 — M1 pipeline core + social-media playbook

- Playbook (research, sources): Claude Doc https://claude.ai/artifact/5bHwPDtT5RMpBPZ261eEEp, condensed in `plan/social-media-playbook.md`. Roadmap is now v2.1 (🆕 items, new M9 analytics).
- Config: `formats.platform_profiles` (shorts, reels, tiktok ≥ 60 s, youtube_long), `hooks`, `variation`, `accuracy`, `distribution`, `publishing`, `analytics`.
- New pipeline: `vc.bat build topics\fourier` (`pipeline/vc.py`, `pipeline/core/`). Stage-major runs, hash cache in `lessons/<id>/build/<lang>/.stamps/`, logs in `build/<lang>/logs/`, report in `topics/<t>/out/report.json`.
- Voice engine: `pipeline/engines/drama3_voice.ps1`, one channel narrator per language in `library/voices/<lang>/anchor.wav` + `anchor.txt`. EN = the approved Fourier take. ES is generated natively on the first build (seed 123); choose another with `vc.bat narrator --lang es --candidates 5` then `--pick n`.
- Note: the 22:05 MAKE run happened before the native-accent fix, so `projects/fourier-30s` ES still has the English accent. The new build regenerates ES natively.
- Old runner (`MAKE fourier-30s.bat`, `projects/fourier-30s`) still works and is kept as reference.

## 2026-12-06 — M2 brain, first version

- `vc.bat plan "<topic>" [--lessons N] [--note "your angle"]`, `vc.bat write topics\<slug>`, `vc.bat check topics\<slug>`.
- `pipeline/brain/`: guidelines header parser (no PyYAML), validator (sentence length, banned phrases, exclamations, symbols, hook ≤ 3 s, examples, Spanish tú, length vs platform window), prompts, LLM chain (claude-cli → claude-sdk → ollama; models in `config/pipeline.json` → `brain`), anti-repetition picker (`data/variation-history.json`).
- Tested in the VM with a fake model: plan → write → revise → review → Spanish. Not yet run against Claude or Ollama.
- The Fourier scripts fail one rule: the hook is ~6 s (16–17 words); guidelines allow ≤ 3 s. Kept as is (approved video); new lessons will follow the rule.
- New lessons have no scene yet (`visuals.status: needs-scene (M3)`), so `build` stops at visuals for them until M3.

## 2026-12-07 — M1 done, M3 beat DSL v1, one-click topics

- M1 done criterion met (Fourier EN+ES rebuilt from config, 0.7 min with voice cached). Equations share `library/tex-cache`; MiKTeX installed.
- Owner decision: spot-checks before publishing (`publishing.spot_check`).
- M3: `pipeline/visuals/` (beat DSL scene + checks). The writer now emits a `visual` beat per segment.
- `NEW TOPIC.bat` / `vc.bat new "<topic>" --lessons 3 --note "..."`: plan → write (Claude) → build, no further input. Scripts that still break rules are built anyway and carry `checks` for the spot-check.
- Tested end to end in Linux with a fake model and tone "voices": plan → write → timing → beat render → mix → deliver → licence.

## 2026-12-07 — pace stage (owner: each language gets only the time it needs)

- New stage `pace` between voice and timing: pauses inside a line capped at 0.3 s; a narrator slower than `audio.pace.target_wps` is sped up (pitch kept, max ×1.12); never slowed. Raw takes stay in `voice/<lang>/`, paced ones in `build/<lang>/voice/`.
- Fourier ES: 28.2 s → 25.7 s (tempo ×1.108); EN 25.6 s → 24.4 s (pauses only). Languages never share durations; only a beat's own animation time (`min_s`) is a floor.
- Guidelines header: es narration rate 2.7 wps (after pacing).

## 2026-12-07 — publish packages (M8 phase A)

- Stage `package` + `out/publish/SPOT-CHECK.md`. Stages now: voice → pace → timing → visuals → assemble → deliver → licence → package.

<!-- overnight-2026-12-07 -->
## 2026-12-07 (overnight, built in the cloud while the PC was off; installed with INSTALL.bat)

- **Audio lessons:** `pipeline/sound/recipe.py` renders sound recipes (osc, noise, chord, additive, FM, file; envelope; filters,
  ladder, distortion, compressor, limiter, chorus, phaser, delay, reverb, bitcrush, tremolo, pan; [start, end] automation;
  dry-then-wet). Segment field `demo`. Stage `demo`. Video gets only the time the demo needs.
- **Live visualizers** (`pipeline/visuals/live.py`): scope, spectrum (+ moving filter-cutoff marker), spectrogram, waveform,
  envelope, chain, meter; `live` beat shows two at once. Drawn from the same WAV the viewer hears. Lessons with demos render at 60 fps.
- **Music bed** (stage `music`): ACE-Step 1.5 via `pipeline/engines/acestep_bed.py` (untested; set engines.music.ace-step-1.5.root),
  falls back to the procedural pad (`pipeline/sound/pad.py`). Bed sits `audio.music_rel_db` under the voice, ducks while
  someone speaks, fades out around every demo.
- **Transition effects** (stage `sfx`): library/sfx/<kind>*.wav first, else procedural whoosh/rise/click/pop/impact.
- **QA** (stage `qa`, M7): loudness/true peak, black frames, long silences, frozen picture, A/V length, layout warnings from
  the scene, narration vs script when faster-whisper is installed. Failures flag the spot-check, never block.
- **Layout inspection** (M3): lesson_scene prints `layout` warnings (frame edge, caption band, title); horizontal 16:9 checked.
- **Fact-check is mandatory** for every topic (owner rule); confirmed numeric/date claims get an on-screen `cite` line.
- **GUI** (M6 v1): `GUI.bat` -> http://127.0.0.1:8765: new topic (length preset, platforms, languages, your angle),
  plan-with-the-assistant chat (proposals become topics), job queue with live log, previews per language with stage status,
  spot-check queue (approve / needs fix / reject -> package.json), settings.
- **Publishing: Postiz** (owner choice). `vc publish` / `PUBLISH.bat` / GUI Spot-check buttons: approved packages ->
  upload + scheduled post per account via the Postiz public API (key in env POSTIZ_API_KEY; channel ids in
  publishing.postiz.accounts; one post per slot; 28 calls/hour). ES is not posted to YouTube (multi-language audio
  track, added in Studio). TikTok posts carry the AI label. Cloud vs self-hosted: still to decide.
- **Thumbnails** (owner choice: local ComfyUI). `vc thumbs`: 3 variants per package (YouTube A/B test), model paints
  the scene, our code sets the title (exact EN/ES spelling). Engines: Ming-Image 0.2 (MIT, default) or MiniMax H3 Image
  (blocked by the licence gate until the owner accepts its licence). Workflows exported to config/comfy/ (README there);
  falls back to the cover frame when ComfyUI is off. Postiz uses thumbnails[0] for YouTube; `vc publish` makes missing ones.
- **Postiz self-hosted + Cloudflare Tunnel** (owner choice): `SETUP POSTIZ.bat`, guide plan/postiz-cloudflare-setup.md.
  Pipeline calls Postiz locally (localhost:4007); the public HTTPS address is for platform sign-ins and TikTok media.
- **ACE-Step 1.5:** `INSTALL ACE-STEP.bat` -> F:/projects/ACE-Step-1.5 (turbo DiT + 0.6B LM for 8 GB), then a 20 s test.
- **Spot-check thumbnails:** GUI shows the 3 thumbnails; click one to make it the YouTube thumbnail; Remake button.
- **Analytics research:** plan/analytics-toolkit.md (YouTube Studio Research + A/B tests, TikTok Creative Center,
  vidIQ / 1of10 / ViewStats / Metricool, Google Trends API alpha, YouTube Analytics + Reporting APIs for M9).
- Stages now: voice -> demo -> pace -> timing -> music -> sfx -> visuals -> assemble -> deliver -> qa -> licence -> package.
