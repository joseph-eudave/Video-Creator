# Pending work

Format and rules: `README.md`. Newest first within a section.

## Running now

Nothing. The Topic 1 render finished on 2026-12-19 (see Done). `.zwork/gpu.lock` in the main checkout was left
behind by a process that has ended (pid 18716); the GPU is free.

## Waiting on the owner (Joseph)

### Topics scheduler: merge, then try one batch on PC_Estudio
- Date: 2026-12-22
- Status: waiting on owner
- Owner: Joseph (merge and first try), Claude (fixes)
- Detail: branch `feat/topic-scheduler` (PR to main). It touches `core/jobs.py`, `gui/server.py`,
  `gui/static/index.html`, `review/mcp_server.py` and `vc.py` (`--scripts-only` on `vc new`). PC_Estudio's 41 unpushed
  commits were not visible from the cloud; if they touch the same lines, merge by hand. After the merge: reload the
  GUI, open Topics, queue one small batch (e.g. "What a high-pass filter does", 2 scripts, EN) and read the scripts in
  Create. The first open of the job table adds the `after` column by itself. Nothing was run with the real brain.

### New 3D version of Topic 1: check the pilot, then one lesson
- Date: 2026-12-21
- Status: waiting on owner (watch the pilot)
- Owner: Joseph (watch, listen, decide), then Claude
- Detail: Joseph said "do all six steps" and asked for one lesson with the new pipeline before the rest.
  1. Done: `fix/setup-pc-estudio`, `fix/topic1-rebuild` and `feat/code2image` merged locally; both gate holes closed;
     Sand3D objects in Blender scenes. `feat/shorts-retention` left out (second build of PR #21).
  2. Done: new topic `topics/sound-is-a-wave-3d` (5 lessons planned), lesson 01 EN written in the 3D style.
     Not written yet: lessons 02-05 and all Spanish scripts.
  3. Done on PC_Estudio: ACE Music V1 Flash and voice cleanup installed, tested and switched on in this PC's settings.
  4. Pilot: `topics/test-sound-wave-3d-pilot` (first 4 segments, EN), output in `output/test-sound-wave-3d-pilot/`.
     Third render sent to Joseph 2026-12-21 (the first two had framing and timing bugs, see BUGS.md). Channel voice;
     his own waits for `vc narrator --approve joseph`. The lower third of the frame is still empty.
     His changes (2026-12-21): realistic speaker everywhere, denser and more descriptive animation, chill tech house,
     a music prompt in the GUI, an Ideogram thumbnail in the style of the animations, next test in Spanish. All built in.
     His cloned voice is the default narrator for every future video (his words, 2026-12-21; set in GUI Settings here,
     a per-PC setting: choose it again on another PC).
     Spanish test built 2026-12-21 (36 s, `output/test-sound-wave-3d-pilot/`) with three Ideogram thumbnails: he called it
     excellent. Vertical version (1080x1920, `output/test-sound-wave-3d-vertical/`): excellent too, thumbnail 1 chosen; one
     text overlap fixed with `vc edit redo --segment s02` (1.6 min, the other four clips byte-identical).
     Reusable 3D models, his request: `library/models/own/` (woofer, microphone, human ear; README there).
     Chosen thumbnail: `vc thumbs --topic X --pick N`; a touch-up rebuild now keeps it.
     TRELLIS.2's weights are not on PC_Estudio; downloading them needs his yes. Ideogram draws air as a spray unless told it hangs still in stripes (`STYLE_3D` in
     `publish/thumbs.py`), and still packs some blue stripes too tightly: look at every thumbnail before using it.
  5. Next, after his yes: full lesson 01 EN, then his check, then lessons 02-05 and ES.
- Open: main is ahead of GitHub and not pushed until the pilot is checked.
- Old topics deleted on Joseph's yes (2026-12-21), moved to the Recycle Bin on PC_Estudio: `topics/` sound-is-a-wave,
  fourier, what-is-a-sine-wave and what-does-a-high-pass-filter-do, and `output/` sound-is-a-wave and
  what-does-a-high-pass-filter-do. Do not restore them. The other small topics (`bl1-*`, `test-*`, `como-*`...) stay:
  he was not asked about those.
- His voice: Joseph heard the samples on 2026-12-21 ("sounds great in both languages"). Still his to run:
  `vc narrator --approve joseph`.

### Move to PC_Estudio: copy the ignored files
- Date: 2026-12-21
- Status: waiting on owner (copy)
- Owner: Joseph
- Detail: PC_Estudio is the main PC from now on. What git ignores, with sizes, paths and steps, is in
  `plan/pc-estudio-transfer.md`. Joseph's voice recordings exist only on Firebat: copy them first.
- Checked on PC_Estudio 2026-12-21. Joseph's voice is now here (`library/voices/es/`, not in git). Still missing:
  Kenney and Sonniss sound packs (optional), the lesson 01 Blender frames, LM Studio Qwen3.5-9B. Installed here
  instead of copied: ACE Music V1 Flash, the voice-clean environment (`{projects}/resemble-enhance`). Present: Drama 3, audio.cpp, Stable Audio 3, ACE-Step 1.5, Blender 5.3, Wyzowl and
  OpenGameArt sounds, `library/models`.

### Pilot render before the full video (the last of the five stack ideas)
- Date: 2026-12-21
- Status: open
- Owner: unassigned
- Detail: the "five-idea stacks patch" is no longer missing. The five ideas are in Joseph's Claude doc "Animation and
  video stacks to learn from, December 2026". No separate patch file was found; commit 24951b7 (in main) looks like
  the applied patch: review loop, fact list gate and word-timed cues, plus beat grid and house rules. The per-sentence
  voice cache is in the voice stage (one WAV per segment, redone only when its text or engine changes). Not found in
  the pipeline: rendering a short pilot (one frame or 15 to 30 s) for approval before the full video.

### Try `vc research` against the real web
- Date: 2026-12-21
- Status: open
- Owner: unassigned
- Detail: `vc research` and `vc new --research` are in main with offline tests; not run on the real web since the merge.

### Topic 1 lesson 01 redo (Phase 9): render unfinished
- Date: 2026-12-21
- Status: open
- Owner: Claude, on PC_Estudio
- Detail: scripts are in main (`build/topic1-lesson01` merged). On Firebat, `vc-wt-lesson1` holds the Blender
  frames: EN complete, ES stopped at 1,716 of about 5,345 on 2026-12-21 at 00:15. No video was made from them yet.

### Shorts-retention and inauthentic-content suggestions: built, waiting on review and owner steps
- Date: 2026-12-20 (opened) / 2026-12-21 (last update)
- Status: waiting on owner (PR #21 merged into main on 2026-12-21; only the steps below are left)
- Owner: Joseph (the steps only he can do), Claude (built)
- Detail: all nine suggestions from `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md`
  are built with tests (see FEATURES.md). Steps only Joseph can do, after the merge:
  1. Listen to his cloned voice (EN and ES); if he approves, `vc narrator --approve joseph --langs en es`.
     Agents never approve it for him. His recordings stay out of git (`library/voices/joseph/` is ignored).
  2. Record one line, opinion, example or approved rewrite per lesson: `vc owner topics\<topic> --lesson 01
     --kind opinion --text "..."` or the GUI review pane. Without it a lesson is held back from publishing.
  3. Paste the About text (`docs/channel/about.md`) and tick the AI-use box per video as READY.md says;
     steps in `docs/channel/youtube-studio-steps.md`.
  4. When posting starts: set `analytics.enabled` in pipeline.local.json and approve an hourly
     `vc analytics snapshot` scheduled task (SCHEDULED.md, planned).
  5. Shorts for each long video: `vc shorts topics\<topic> --all-lessons --lang en` (READY.md lists them).

### Decide on the Shorts-retention and inauthentic-content suggestions
- Date: 2026-12-20
- Status: done (all nine built in PR #21, merged on 2026-12-21; owner steps are in the entry above)
- Owner: Joseph
- Detail: findings and the full ranking in
  `docs/research/2026-12-20-shorts-retention-and-inauthentic-content.md` (two YouTube videos, both channels,
  checked against YouTube's monetization policy page, the 2027 YPP blog post and the GenAI disclosure page).
  Ranked suggestions, highest first:
  1. A visible human part in every lesson: one owner line, opinion, example or approved rewrite per lesson,
     recorded and checked before publishing (policy: AI from generic templates without the creator's own
     insight is not monetizable).
  2. Joseph's own Drama 3 voice as narrator in EN and ES once he approves the listen test (entry below);
     tick YouTube "AI use" for those videos.
  3. First-frame hook, sound off: open on the most striking picture at frame 0, add a frame-0 review question
     and autocheck; settle one spoken-hook limit (BUGS.md). Topic 1 lessons 01 and 02 fail this today.
  4. One recognisable format per series with new substance every time; variation picker limited to colour and
     music; add the missing "summary vs last 20 published" content check.
  5. Proof-of-process record per published video (script, facts, review, owner input, takes, logs) kept after
     `topics/` is cleaned; write the channel About section; one behind-the-scenes video.
  6. Minimal analytics when posting starts: views at hour 6 and 24, median of last 20, hits at 3x; feed the
     weekly lesson-plan task (after a hit, next 5 alike; judge an idea after 10-30 Shorts).
  7. Long-form (16:9 micro and compilations) as the money product, Shorts for reach; vertical videos over
     3 min packaged as long-form.
  8. Extend the disclosure rule (cloned real voice, realistic AI inserts, AI music as main focus); never a
     synthetic narrator on finance, health, legal or political advice.
  9. On YouTube Shorts, length follows the story (keep the 60 s minimum for TikTok only).
  Open questions for Joseph are at the end of the research note.

### Joseph's own voice cloned with Drama 3: listen test
- Date: 2026-12-20
- Status: waiting on owner
- Owner: Joseph to listen; then Claude wires it in
- Detail: Joseph chose Drama 3 for the clone (no other model). His take (23.4 s, enhanced "mejorada-v2") is in
  `library/voices/joseph/es/` (`source/` = original copy; `anchor.wav` = trimmed to 21.2 s, mono 44.1 kHz;
  `anchor.txt` = Whisper transcript, name and brand fixed). The folder is kept out of git by `.git/info/exclude`
  on this PC only; the branch must add a `.gitignore` rule. Never upload it anywhere. Test (seed 123, pipeline
  sampling, expert cache 8 + pin): 3 lines of `como-viaja-el-sonido` lesson 1 in his clone and in the current ES
  anchor, plus the full 8-line lesson with context (2 earlier lines): all words right per Whisper, no context
  overflow, 135 s for 8 lines. Files sent to him: `library/voices/joseph/es/tests/A-*, B-*, C-*`. If he likes it:
  branch with a selectable narrator (anchor set per voice), guide + step card, test, PR (no merge).

### Topics, tests and output/sound-is-a-wave are in the Recycle Bin (main checkout)
- Date: 2026-12-20 (opened) / 2026-12-20 (last update)
- Status: done (Joseph: deleted on purpose)
- Owner: Joseph
- Outcome: Joseph confirmed on 2026-12-20 that the deletions are on purpose. They stay as uncommitted deletions
  in the main checkout: do not restore them and do not commit them. Run the tests from a separate worktree.
- Detail: in `D:\projects\Video-Creator` (main), `topics\` (all topics, with their builds), `tests\` and
  `output\sound-is-a-wave\` were moved to the Recycle Bin on 2026-12-20 at 17:12 and 17:20; `git status` shows
  295 tracked files deleted. Not done by the sound library session, and nothing was restored. If it was not
  meant, restore them from the Recycle Bin (right-click, Restore). The lesson 01 build was copied (not moved)
  from the Recycle Bin into the `feat/sfx-library` worktree for the sound sample.

### Sound library: listen to the lesson 01 sample
- Date: 2026-12-20 (opened) / 2026-12-20 (last update)
- Status: waiting on owner (listen; PR #19 merged into main on 2026-12-20)
- Owner: Joseph
- Detail: sample in `output\sound-is-a-wave\` of the main checkout and `.zwork/review/sfx-library/` (phone
  copy). Every effect in it is a recorded library sound (Stable Audio only for tags the library lacks). PR
  stacked on `fix/sfx-harsh-chime`. Optional by hand (agents may not fetch them): Sonniss GDC 2026 parts 1-4
  into `library\sfx\`, Kenney RPG Audio and Music Jingles zips into `library\sfx\raw\kenney\`, then
  `vc library import all`. Guide: `pipeline/sound/SFX_LIBRARY_GUIDE.md`. The old folder
  `D:\projects\sound-library\src` (21 MB, extracted copies made by the previous session) can be deleted.

### Topic 1: re-do the sound effects after the noise fix
- Date: 2026-12-20
- Status: open (the fixes are in main: PR #17 noise, PR #18 harsh chime, PR #19 sound library, all 2026-12-20)
- Owner: Claude, once the GPU is free and Joseph has listened to the samples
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
- Date: 2026-12-19 (opened) / 2026-12-21 (last update)
- Status: waiting on owner (API key, developer apps, channel sign-ins)
- Owner: Joseph
- 2026-12-21, move to PC_Estudio: Postiz runs in Docker in `F:\projects\postiz` (installed there on 2026-12-07 but
  stopped; its database was empty). All 8 containers up, 7 healthy, localhost:4007 returns 200, no GPU assigned.
  postiz.sinwav.es returns 502. The `Cloudflared` service on PC_Estudio runs, but Cloudflare refuses its
  registration (1,392 failures, 0 connections), so its saved token is probably out of date. Not checked: the tunnel in
  the Cloudflare dashboard, and Firebat (it did not answer on port 4007 from here). Nothing changed on Firebat.
- 2026-12-21, 19:43: Joseph replaced the token; PC_Estudio now has 4 tunnel connections. postiz.sinwav.es loads from
  PC_Estudio, but only for part of the requests: of 10, 4 returned 200 (all 4 counted by this PC's tunnel) and 6
  returned 502. The 502s must come from another connector on the same tunnel, most likely Firebat with its Postiz down.
- 2026-12-21, later: move done. Joseph reports the Postiz image on Firebat deleted and the tunnel service stopped (not
  checked on Firebat). postiz.sinwav.es returned 200 on 20 of 20 requests, all counted by PC_Estudio's tunnel.
  If 502s come back, check that `Cloudflared` on Firebat did not start again after a restart.
- 2026-12-21, account created; new sign-ups turned off (`DISABLE_REGISTRATION: 'true'`, checked) and empty
  `INSTAGRAM_APP_ID` / `INSTAGRAM_APP_SECRET` lines added in `F:\projects\postiz\docker-compose.yaml` (copy from before:
  `docker-compose.yaml.bak-20261221`). Do not run `SETUP POSTIZ.bat` again: it rebuilds that file from `.orig` and
  would drop these edits and the client ids. Docker Desktop now starts at sign-in. `POSTIZ_API_KEY` is not set yet.
  Next, Joseph: developer apps for YouTube, Instagram (standalone login) and TikTok, ids and secrets into that file,
  `docker compose up -d`, Add Channel. TikTok's audit rules refuse tools that only post to one's own accounts, so
  public Direct Post is unlikely to be approved.
- Detail (written on Firebat, "this PC" = Firebat): Postiz already runs in Docker on this PC. Still to do, all by Joseph: paste the Cloudflare tunnel token
  (`SETUP POSTIZ.bat`, tunnel `postiz` -> `postiz.sinwav.es`), create the Postiz account, copy the Public API key
  into `POSTIZ_API_KEY`, and sign in YouTube, TikTok and Instagram in Postiz. Steps: `plan/postiz-cloudflare-setup.md`.
  Also: turn on auto-renew for sinwav.es at Regery (expires 2027-12-01).
- 2026-12-20: Postiz was down (Docker Desktop stopped). Restarted it: Docker Desktop's `docker-vmm` engine hung on
  the first launch (VM never answered `_ping`), came up after a forced relaunch; `docker compose up -d` in
  `D:\projects\postiz`, all 8 containers up (7 healthy, temporal-admin-tools has no health check),
  localhost:4007 returns 200 (`/auth`), postiz.sinwav.es returns 200. No account created, nothing scheduled.
- 2026-12-20 (after Firebat restart): Docker Desktop started on its own at boot and the engine answered at once
  (29.10.2, no hang this time). `docker compose up -d` found all 8 containers already running (restart policy);
  7 healthy, temporal-admin-tools up (no health check). localhost:4007 returns 200, postiz.sinwav.es returns 200.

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

### Old open PRs #2 to #9 (phases 1-8)
- Date: 2026-12-19 (opened) / 2026-12-20 (last update)
- Status: waiting on owner (close them)
- Owner: Joseph
- Detail: not merged because they are superseded: their work is already in main. #2-#8 have no commit that main
  lacks (GitHub has nothing to merge). #9 `feat/phase8-two-pcs` has one commit main lacks, a merge of
  `feat/phase7-publishing` into it (281ac29); merging it changes no file in main (checked 2026-12-20). Its real
  change, `bec1e86`, was merged on 2026-12-19. Each PR is stacked on the one before, not on main. Close #2-#9.

## Not started

### Scripting guideline 1.1: code pass for the editorial metadata
- Date: 2026-12-21
- Status: open
- Owner: Claude
- Detail: `config/scripting-guidelines.md` 1.1 is in use, but `pipeline/brain/prompts.py` and the review prompt do not
  yet ask for the `editorial` object, and no code reads the new header keys (`hook_variants`, `hook_max_words`,
  `max_rehooks`, `max_next_hook_words`, `humor_mode`, `series_bridge`). Steps: `plan/scriptwriting-system.md`
  section 9.

### MiniMax H3 performance and quality benchmark
- Date: 2026-12-20
- Status: waiting on owner (confirm target and benchmark timing)
- Owner: Joseph
- Detail: research proposal and 35 sources in `plan/research-minimax-h3-performance.md`. Owner confirmed 1080x1920 and 1920x1080, 24 fps, 30-40 sec to 10 min deliverables, 32 GB RAM, model audio plus other sources mixed in post, preference for free commercial-use assets, no identity preservation requirement; text is composited separately. Owner recommends v4 step-600 EMA Turbo LoRA strength 1, 8 steps, Euler/Beta; proposal now benchmarks this first and adds Spectrum separately and paired. W4A8 is a candidate only after Windows/Ampere kernel validation. Use bounded H3 segments with continuity references for long sequences; official template supports about 15 sec per output. Public Reddit search yielded mixed Spectrum quality reports; no Reddit AI/Grok integration is connected. H3 free commercial rights have territory/revenue conditions; verify terms. No downloads or installs. Still need GPU contention status and confirmation current GPU render is finished.

### Full educational-video studio proposal
- Date: 2026-12-20
- Status: roadmap drafted; waiting on owner review
- Owner: Joseph
- Detail: staged Phase 9 in `plan/roadmap-v3.md` with seven PR-sized steps from baseline through shot plans, storyboard GUI, continuity, review/prompt eval, gated AI insert pilot and profitability tracking. Full rationale/prompt research: `plan/proposal-educational-video-pipeline.md`; 24 workflow sources: `plan/research-open-source-ai-video-generators.md`. No code or models changed. Phase 9.0 needs accessible reference clips/frames and a baseline review rubric before implementation.

### Benchmark open-source AI video inserts
- Date: 2026-12-20
- Status: waiting on owner (download/install decision)
- Owner: Joseph
- Detail: research and shortlist are in `plan/research-open-source-ai-video-generators.md`, expanded with 24 workflow, pipeline, skill and tool sources on 2026-12-20. FramePack is the recommended first low-VRAM image-to-video pilot; its official README says >30 GB model download. No install/download was done. Benchmark only after Topic 1 GPU work is finished and Joseph approves the download; exact model weights need a licence-check before monetized use. Reference Shorts were inaccessible to the research tool, so style match remains provisional.

### Spanish room-acoustics test inside a Blender studio room
- Date: 2026-12-19 / 2026-12-20 (last update)
- Status: waiting on owner (watch both Phase 9 videos)
- Owner: Joseph (watch), Claude (built)
- Detail: redone on 2026-12-20 with roadmap-v3 Phase 9 applied by hand (shot plan, animatic, continuity bible,
  shot checks), 15.15 s: `topics/test-claude-room-acoustics-es-phase9` (Claude brain) and
  `topics/test-lmstudio-room-acoustics-es-phase9` (LM Studio, qwen3.5-9b, 11.8 s). Phone copies in each topic's
  `out/phone/`. Comparison: `topics/test-claude-room-acoustics-es-phase9/PHASE9.md`. Branch
  `test/room-acoustics-phase9` (merged on 2026-12-21, nothing in Postiz). Next: owner watches; then decide whether to move
  the Phase 9 pieces (`phase9.py` gate, shot checks in `room_blender.py`) into the pipeline. Earlier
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

### Last two conflicting branches merged: every export to output/, and web sources
- Date: 2026-12-21
- Status: done
- Owner: Claude (Claude Code), on Joseph's yes to merging both
- Detail: `review/output-every-export` (888 passed) and `review/local-web-sources` (897 passed). `outbox.py` copies
  through `place()` and keeps main's making-of record and READY.md columns (owner input, AI-use box, YouTube format,
  Shorts to cut). `vc.py` keeps the commands of both sides. Videos that failed a check now land in `output/` too,
  marked "do not upload yet" in READY.md.

### Five conflicting branches resolved and merged
- Date: 2026-12-21
- Status: done
- Owner: Claude (Claude Code), on Joseph's word "Resolve the conflicts"
- Detail: `transfer/firebat`, `fix/own-scene-renderer`, `test/room-acoustics-phase9`, `eval/local-models-es` (local-model
  eval, `plan/local-models-parity.md`) and `docs/worklog`. Ruff and the non-GPU tests passed on every merged result
  before its push. How: PROCESS.md.

### Scripting guideline replaced with version 1.1
- Date: 2026-12-21
- Status: done
- Owner: Claude (Claude Code), on Joseph's word "we will substitute the old scripting guideline to this"
- Detail: `config/scripting-guidelines.md` is now 1.1 (audience-first); the specification and research behind it are in
  `plan/scriptwriting-system.md`. The limits the validator uses are unchanged; each language has two more banned
  phrases. The parser reads the new header and the non-GPU tests pass. The old text (1.0) is in git history.

### Firebat to PC_Estudio: push, PR #21 and the clean branches merged
- Date: 2026-12-21
- Status: done (conflicting branches: see "Waiting on the owner")
- Owner: Claude (Claude Code), on Joseph's word "Merge everything into main, including PR #21"
- Detail: pushed `build/topic1-lesson01`, `docs/worklog`, `fix/visuals-gate-last-run`, `feat/output-every-export` and
  the new `transfer/firebat`. Merged into main, running ruff and the non-GPU suite on each merged result before the
  push: PR #21 (872 passed), `fix/visuals-gate-last-run` (875), `build/topic1-lesson01` (875).
  The 295 deletions in Firebat's main checkout were not committed, as the entry on the Recycle Bin says. The two git
  stashes stay on Firebat only: `stash@{0}` (editor and web backup, marked as live on their branches) and
  `stash@{1}` (a changed ES `anchor.wav`; a voice file, and the repo is public).

### Merge every open PR into main (#14, #15, #17, #18, #19, #20, #16, #10)
- Date: 2026-12-20
- Status: done
- Owner: Claude (Claude Code), on Joseph's word "Merge everything to main"
- Detail: merged in this order: #14 video editor, #15 Editor tab (retargeted to main after #14), #17 sfx noise,
  #18 harsh chime, #19 sound library (both retargeted to main), #20 own-voice narrator, #16 output/ folder, #10
  hardware monitor (retargeted from `feat/gpu-voice-and-nvenc`, which was already in main). Fixes on the way:
  #15 CI failed because `.gitignore` skips `*.fcproj`, so the FilmCraft test fixture was never committed; added
  `!tests/fixtures/filmcraft/*.fcproj` and the file. Conflicts after each merge were in the worklog and
  HANDOFF.md (kept both sides) and, for #16, in `pipeline/vc.py` (command table: kept `output` and `edit`),
  `pipeline/gui/server.py` and `gui/static/index.html` (settings: kept both `output` and `narrators`). CI green
  on every PR before merging; on main after #10, `python -m pytest -m "not gpu"`: 806 passed, 11 skipped.
  Not merged: #2-#9 (superseded, see above). Branches not in any PR were left alone (`feat/local-web-sources`,
  `eval/local-models-es`, `fix/own-scene-renderer` and others).

### Watch the Topic 1 videos (sound-is-a-wave), EN and ES
- Date: 2026-12-19 (opened) / 2026-12-19 21:30 (last update)
- Status: dropped (the output folder and topics were deleted on purpose on 2026-12-20; kept for the run history)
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
- Status: dropped (replaced by the Phase 9 redo of 2026-12-20)
- Owner: Joseph
- Detail: built 2026-12-19 17:51:
  `topics/test-claude-room-acoustics-es-blender/out/publish/01-por-que-tu-estudio-suena-a-caja-es/01-por-que-tu-estudio-suena-a-caja-es.mp4`
  (1080x1920, 18.7 s, title "Por qué tu cuarto pequeño retumba"). Claude wrote the script; every shot is the
  Blender studio room (`room_blender.py` in the lesson folder, frames in `build/es/room-frames`). Known flaws: it is
  18.7 s, not 15 s; in act 2 one small label ("graves irregulares en el centro del cuarto") is too small to read and
  the mic stand fills the foreground of the corner shot. Not scheduled anywhere.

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
