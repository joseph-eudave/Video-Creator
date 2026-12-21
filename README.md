# Video-Creator (Sinwave)

Automated pipeline to create long and short form videos for educational content in social media.

Local-first pipeline that turns a topic into short educational videos for the **Sinwave** channel
(audio and music education, English + Spanish, [sinwav.es](https://sinwav.es)).

topic -> lessons -> fact-checked scripts (EN + ES) -> narration (Drama 3) -> music (ACE-Step 1.5)
-> Manim visuals -> mix and QA -> FilmCraft project -> publish packages -> Postiz -> analytics.

Built for Windows with an NVIDIA GPU (developed on an RTX 3070, 8 GB).

## Quick start

| What | How |
|---|---|
| Web app (chat, queue, previews, spot-check) | `GUI.bat` |
| Plan, write and build a topic | `NEW TOPIC.bat` or `vc new "<topic>"` |
| Next idea from the search-demand backlog | `vc new --next` |
| Rebuild one topic | `vc build topics\<slug>` |
| Overnight queue | `vc batch add ...`, then `SCHEDULE OVERNIGHT.bat` once |
| Publish (after your approval) | `PUBLISH.bat` / `vc publish` |

All commands: `vc --help` (`vc.bat` runs `pipeline/vc.py` in `tools/.venv`).

## Layout

| Folder | Contents |
|---|---|
| `pipeline/` | the code: `brain/` (planning, writing, fact checks), `core/` (build stages, QA, mix, batch, analytics), `visuals/` (Manim beats), `sound/`, `engines/` (Drama 3, Qwen3-TTS fallback, ACE-Step, Stable Audio 3 SFX, FilmCraft, ComfyUI), `publish/` (packages, Postiz, comment inbox), `gui/` |
| `config/` | `pipeline.json` (engines, paths, formats), series, glossary, scripting guidelines |
| `topics/<slug>/` | per topic: `topic.json`, `plan.json`, and per lesson `script.<lang>.json`, `facts.json`; builds go to `build/` and `out/` (not committed) |
| `output/<slug>/` | every final video, whatever made it (build, Editor tab, `vc compile`, `vc shorts`, `vc output --file` for hand-run renders): `<lesson>-<lang>.mp4`, the 16:9 copy `-h.mp4`, the thumbnail `-thumb.png`, `long-<lang>.mp4`, `shorts/`, and `READY.md` with checks, QA flags and test marks (not committed; `output/README.md`, `pipeline/core/OUTPUT_GUIDE.md`, setting `output.folder`) |
| `library/` | narrator voices, sound effects index, licences |
| `plan/` | roadmap, architecture, setup guides (Postiz + Cloudflare, analytics, brand) |
| `research/` | background research notes |
| `tools/` | setup scripts (Drama 3, Postiz), `.venv` (not committed) |

Plan: [`plan/roadmap-v3.md`](plan/roadmap-v3.md). Where things stand: [`HANDOFF.md`](HANDOFF.md).

## Setup notes

- Python environment in `tools/.venv`; extra packages via `FINISH INSTALL.bat`.
- External tools, paths in `config/pipeline.json`: audio.cpp + Drama 3 GGUF, ACE-Step 1.5, FFmpeg, MiKTeX, FilmCraft, ComfyUI, Claude CLI.
- Secrets stay out of the repo: `POSTIZ_API_KEY` is an environment variable; Google OAuth files go in `config/google/` and `data/secrets/` (both ignored).

## Working on the code

- Tests: `python -m pytest -m "not gpu"` (no GPU or Manim needed). Lint: `ruff check .`.
- Optional git hooks: `pip install pre-commit` then `pre-commit install`.
- GitHub Actions runs both on every pull request (Windows, Python 3.12).
- Settings changed in the GUI are saved for this PC only, in `config/pipeline.local.json`.
- Claude Code reads `CLAUDE.md` and `.claude/` (hooks, permissions, skills, review agents).

## Licences of models and assets

Drama 3 weights: Fish Audio Community License (free commercial use under USD 500k annual revenue).
ACE-Step 1.5: MIT. Sound effects and music: per-file licence sidecars in `library/`.
