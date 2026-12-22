# Video-Creator

Local pipeline that turns a topic into short narrated, animated lessons about audio and music for the
Sinwave channel (sinwav.es), in English and Spanish. It runs on Windows PCs (RTX 3070 8 GB, 32 GB RAM);
most of it never touches the internet. The owner works from more than one PC and syncs through GitHub.

Plan of record: `plan/roadmap-v3.md`. Session notes: `HANDOFF.md` (update it at the end of a session).

## Worklog (read first, update last)

Every agent reads `docs/worklog/` before starting work (pending work, features, scheduled tasks, bugs, process and
decisions) and updates it at the end of every session: statuses, dates and owners of the entries it touched, new
pending items, bugs it solved and decisions made. Format: `docs/worklog/README.md`. Leave the same note for the
agents after you: keep the worklog current.

## Commands

```
python -m pytest                       # fast tests, no GPU/Manim/FFmpeg/Claude needed (CI runs these on Windows)
python -m ruff check .                 # lint (rule set grows over time, see pyproject.toml)
vc build topics\x --dry-run      # what would run, nothing rendered (Windows)
vc build topics\x --lang es --stage visuals   # one stage of one language
vc new "topic" --lessons 3             # plan + write + build
vc new "topic" --lessons 3 --scripts-only --slug x-batch-1 --note "..."   # a batch of scripts, no build (GUI Topics tab)
vc compile topics\x --lang en   # long-form video with YouTube chapters from the horizontal copies
vc eval --lang en                      # golden-set eval of the brain (uses Claude); compare before/after a prompt change
python pipeline\gui\server.py          # local GUI on http://127.0.0.1:8765
vc facts topics\x\lessons\01 --draft   # fact list to source (brain/FACTLIST_STEP_CARD.md)
vc words topics\x\lessons\01   # word times and on_word cue times of a built lesson
vc review prepare <master.mp4>         # contact sheet, phone sheet, action strips, automatic checks
vc review score <review dir> scores.json   # record a round; pass = every criterion >= 8 (review/REVIEW_STEP_CARD.md)
vc styles                              # animation styles (3d default, 2d, manim) and which this PC can render
vc output topics\x              # put every final video of a topic into output\x (+ READY.md)
vc output topics\x --file x.mp4 --lesson 01 --lang es [--test]   # a hand-run or one-off render
vc visuals-report topics\x       # why a video shows text: planned beats, text-only beats, render fallbacks (visuals/STYLE_STEP_CARD.md)
vc edit voice topics\x --lesson L --lang es --voice NAME   # narrator for the whole video, in every language (core/editor.py)
vc edit redo topics\x --lesson L --lang en --segment s03 --also es   # redo one scene (+ the Spanish), scene-by-scene render
vc edit ask topics\x --lesson L --lang en --start 12 --end 18 --aspects script effects --prompt "shorter"   # proposal only
vc edit apply topics\x --lesson L --lang en --proposal ID --also es   # apply it; only the changed scenes are redone
vc research "question" --ask "..." --brain lmstudio   # web search + read pages (ddgs/SearXNG), a brain answers with checked quotes
vc new "topic" --research              # plan and write from the top web pages, credited (brain/websearch.py)
```

Step cards and guides for the review loop, fact list, word timeline, beat grid, house rules, animation style, export (to `output/`) and the topics scheduler (batches of scripts) are served to any
agent by the MCP server `pipeline/review/mcp_server.py`
(`claude mcp add vc-review -- tools\.venv\Scripts\python.exe pipeline\review\mcp_server.py`).

`vc` is `vc.bat`: it runs `pipeline\vc.py` with the render environment `tools\.venv` (Python 3.12, Manim 0.22.1,
made by `tools\make_video.ps1`). In a Linux cloud session only the tests, lint and brain-free code paths run.

## How it fits together

- Brain (`pipeline/brain/`): `plan` -> `write` (EN) -> rule checks (`visuals/beats.py`, `brain/facts.py`) ->
  reviewer model (fact-check gate, rechecked after a revision) -> native ES script -> its own fact-check.
  LLM calls go through `brain/llm.py` (claude CLI, then SDK, then Ollama); every call passes a schema from
  `brain/schemas.py`, and a reply that doesn't fit gets one retry. A new prompt needs a schema there too.
  `evals/golden.json` + `brain/evalset.py` score prompt changes (`vc eval`).
- Build (`pipeline/core/build.py`), stages in order: voice -> demo -> pace -> timing -> music -> sfx -> visuals ->
  assemble -> landscape (16:9 copy when asked) -> edit -> deliver -> qa -> licence -> package. Each stage has `plan()` (params, inputs, outputs, used
  for the content-hash cache in `.stamps`) and `run()`. GPU stages take `.zwork/gpu.lock`.
- Audio engines: voice uses `engines.voice.default` (Drama 3); if it fails and `engines.voice.fallback` is set
  (Qwen3-TTS), that engine re-voices the whole lesson, so a video never mixes two voices, and retakes stay on it.
  Heavy models (Qwen3-TTS, ACE-Step, Stable Audio 3) run in their own venvs through a script in
  `pipeline/engines/`; the stage only builds the command. SFX (`pipeline/sound/SFX_GUIDE.md`): a pool per tag of
  library files and generated takes (`engines.fx.generate`: Stable Audio 3 Small-SFX; fresh seeds
  per lesson, cached in `library/sfx/generated` with a `.licence.json` sidecar), else the procedural one-shots in
  `sound/sfx.py`; every occurrence its own file (`sound/variety.py` adds small variations when the pool runs out).
- Edit stage: `timeline.json` -> `edit/lesson.otio` (`core/otio_export.py`, plain OTIO JSON, opens in Kdenlive
  25.04+) and FilmCraft `.fcproj` (`engines/filmcraft.py`; command ids in `config/filmcraft-commands.json`).
- Visuals are rendered scene by scene (`core/segclips.py`: one clip per segment in `build/<lang>/clips/`, keyed
  per segment, joined into render.mp4), so a redo re-renders only the scenes it changed. FilmCraft projects then
  hold one clip per scene; a hand-edited project keeps its edits and gets only the redone clips swapped in.
  16:9 copies are made the same way (`clips-h/`). GUI Editor tab: waveform (wavesurfer.js, vendored in
  `gui/static/vendor/`), select part of a video, change it in words; the brain proposes, the owner applies.
- Visuals: `visuals/lesson_scene.py` renders the beat DSL (`b_<type>` methods); DSL reference is `DSL_DOC` in
  `visuals/beats.py`. Math expression strings always go through `visuals/safe_expr.py`.
- Output (`core/outbox.py`, step card `core/OUTPUT_STEP_CARD.md`): every final video lands in `output/<topic>/`,
  whatever made it, through one function (`outbox.place`). The Deliver stage copies `<lesson>-<lang>.mp4` and
  `-h.mp4` as soon as it writes them (so full builds, `--stage deliver` and Editor tab re-exports all land there);
  the end of `build()` adds `-thumb.png` (else the cover `-thumb.jpg`), QA flags and package status; `vc compile`
  adds `long-<lang>.mp4`, `vc shorts` adds `shorts/`. Hand-run or one-off renders: `vc output <topic> --file`.
  Nothing is held back: `READY.md` marks "do not upload yet: <reason>", "look closely (flagged)" and "TEST render"
  (topics `test-*`/`bl1-*` or `"test": true`). 720p phone copies (`out/phone/`) are review copies and stay. Working
  files stay in `topics/<topic>/out/`; Postiz and the GUI still read those. Setting: `output.folder` /
  `output.enabled` / `output.test_prefixes`. Never write a final video only to `topics/<topic>/out/`.
- After the build: `publish/thumbs.py` (ComfyUI), `publish/postiz.py` (schedule), `publish/inbox.py` (comment
  replies), `core/analytics.py`. `out/publish/<lesson>-<lang>/package.json` is shared state: write it only through
  `core/publish_state.py` or a read-modify-write that keeps keys you don't own.
- Config: `config/pipeline.json` (shared, in git) + `config/pipeline.local.json` (this PC, not in git). Always load
  with `core.config.load()`; never read `pipeline.json` directly, never write it from code.
- Legacy, do not extend: `pipeline/orchestrate.py`, `stages.py`, `adapters.py`, `schema.py`, `pipeline/config/`,
  `pipeline/examples/`, `pipeline/schemas/`, `skill/`. `pipeline/licence.py` is shared and still used.

## Rules

- Open source first: before building something, look for a maintained open-source project that does it and
  record why it was or wasn't used. Any new model, library or asset needs a licence check that allows a
  monetised channel (note revenue caps). Use the `licence-check` skill.
- Every behaviour change comes with a test in `tests/`. Tests must not need the GPU, network or a Claude login;
  mark anything that does with `@pytest.mark.gpu`.
- The brain never gets tools: `brain/llm.py` runs `claude -p --tools ""` from an empty temp folder because prompts
  can carry YouTube comments and web text. Keep it that way.
- The GUI binds 127.0.0.1 and checks Host, Origin and its per-launch token. New POST routes go through
  `do_POST` (which runs the guard) and validate ids with `_ids()`.
- Child processes that may run long (GUI jobs) start through `core.proc.Tree` so a cancel stops the whole
  tree; GUI jobs live in `core.jobs.Store` (SQLite), not in memory.
- Never delete or overwrite something the owner may have edited by hand (FilmCraft projects, package.json,
  narrator anchors in `library/voices/`). Set it aside instead.
- Paths: use `pathlib` and `config.local()`; no drive letters in shared config or scripts. Sibling tools and
  models are `{projects}/...` (the folder next to this one, or `VC_PROJECTS` / `paths.projects` in
  `pipeline.local.json`). Scripts find themselves with `%~dp0` / `$PSScriptRoot`. See `plan/two-pcs.md`.
- Publishing, posting replies, and anything that spends money or calls Postiz/YouTube for real needs the owner's
  yes. Use `--dry-run` while developing.
- Windows first: test path handling with backslashes and spaces ("video creator" has a space).

## Working style

- Small branches and pull requests, one roadmap item each. Don't merge to main yourself.
- Skills in `.claude/skills/` cover the common jobs (make an animated video end to end, Blender 2D/2.5D/3D scenes, add a visual beat, add a
  stage, run a topic end to end, licence check, debug a render, update the handoff). `AGENTS.md` points other
  agents to them.

## Output and token use

From [drona23/claude-token-efficient](https://github.com/drona23/claude-token-efficient) (MIT), universal profile,
added on top of the rules above (the rules above win where they differ):

- Read existing files before writing. Don't re-read unless changed.
- Thorough in reasoning, concise in output.
- Skip files over 100KB unless required.
- No sycophantic openers or closing fluff.
- No emojis or em-dashes.
- Do not guess APIs, versions, flags, commit SHAs, or package names. Verify by reading code or docs before asserting.

On PCs with the caveman plugin (moderate level), keep code, commands, paths, numbers and reports to the owner
clear and complete: full sentences for results, questions and anything irreversible. Files, commits and PRs
are written in plain prose.
