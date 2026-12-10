# Roadmap v3 (2026-12-10)

The full write-up with research and sources is the Claude Doc "Video-Creator roadmap v3"
(owner's claude.ai account). This file is the working checklist. Tick items as their PRs merge.
`plan/roadmap.md` (v2) is kept for history.

Ground rules: runs locally on the Windows PC (RTX 3070 8 GB, 32 GB RAM); look for a maintained open-source
tool before building one; check its licence (monetised channel); nothing publishes without the owner's yes.

## Phase 0: data loss and safety (PR #1)
- [x] Rebuilds keep review status, Postiz ids, thumbnails and licences in `package.json`
- [x] Hand-edited FilmCraft projects are kept in `edit/kept/` instead of deleted
- [x] Brain's `claude -p` call runs with no tools, no MCP, in an empty folder
- [x] GUI: worker survives a failed job; Host/Origin/token checks; ids validated
- [x] Free-form Manim expressions limited to a safe maths subset
- [ ] Free-form Manim scenes in a container with no network (needs Docker; deferred)

## Phase 1: foundation for working on it (PR #2)
- [x] One config loader everywhere (`thumbs.py`, `postiz.py` used to read the JSON directly)
- [x] GUI settings saved per PC in `pipeline.local.json`, so `sync.ps1` isn't blocked
- [x] `pyproject.toml`, ruff, pre-commit, GitHub Actions running the tests on Windows
- [x] `CLAUDE.md`, `.claude/` hooks, permissions, skills and review agents
- [x] Removed `pipeline/patches/` (already applied; rerunning would break build.py)

## Phase 2: brain quality (PR #3)
- [x] Structured output: JSON Schemas (`brain/schemas.py`) sent with `claude -p --json-schema` and to Ollama,
      every reply checked, one retry with the exact problems (plain schemas instead of Pydantic: no new dependency)
- [x] Fact-check in every language, rechecked after a revision; open flags mark the package for the spot-check
- [x] Golden set (`evals/golden.json`) and `vc eval` scoring with the pipeline's own checks
      (promptfoo/DeepEval later if LLM-judged scores are needed)
- [x] Glossary check for EN/ES terms (already in `brain/glossary.py`)
- [ ] Owner: run `vc eval --lang en es` once on the PC to get the first baseline

## Phase 3: formats
- [ ] Horizontal and vertical output from one build; long-form with chapters from micro-lessons
- [ ] Word-level captions with WhisperX and pysubs2
- [ ] QA loudness target per format

## Phase 4: audio
- [ ] TTS fallback adapter (Qwen3-TTS or VoxCPM2) behind the Drama 3 interface
- [ ] Voice cache key includes sampling settings
- [ ] ACE-Step adapter test; SFX engine (MOSS-SoundEffect) with licence check

## Phase 5: editing
- [ ] OpenTimelineIO export so Kdenlive (26.04) can open the edit
- [ ] `filmcraft-commands.json` documented and tested

## Phase 6: GUI and jobs
- [ ] NiceGUI front end; SqliteHuey job queue; Windows Job Objects so cancelled renders stop
- [ ] Length presets; pt/fr/de language chips

## Phase 7: publishing
- [ ] Postiz rate limit from config (not the hard-coded 28); explicit privacy on every upload
- [ ] TikTok defaults; thumbnails use `thumbnail_prompt`; ComfyUI workflow JSON in the repo
- [ ] Analytics fixes; YouTube quota changes (1 Jun 2026) and public-by-default uploads (2 Nov 2026)

## Phase 8: two PCs
- [ ] No hard-coded `F:\` paths; per-PC `index.json`
- [ ] WinGet configuration file to set up a PC; Syncthing for large media

## Open questions for the owner
See the Doc. Defaults taken so far: no Docker yet; legacy `vp` pipeline kept; GUI settings per PC.
