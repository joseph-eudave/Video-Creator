# fourier-30s — the Fourier transform in under 30 seconds (EN + ES)

Vertical Short (1080x1920, 30 fps). Manim visuals, local Fish Audio Drama 3 voice, no music, burned captions.

## Make it

Double-click **`F:\projects\video creator\MAKE fourier-30s.bat`**. No other input. It runs, for every language in `project.json`:

| Step | Tool | Output |
|---|---|---|
| voice | `tools/drama3/voice.ps1` — Drama 3 Q3_K_S on the 3070 (experts on CPU), one model load per language | `voice/sNN.wav`, `voice/es/sNN.wav` |
| timing | `fit_timing.py` — measures where each line's speech ends, sizes each beat to it | `fit_s` in `script.json` / `script.es.json` |
| render | Manim CE 0.22.1 in `tools/.venv` (`VC_LANG=<lang>`) | `media/videos/scene/1920p30/Fourier_<lang>.mp4` |
| mix | `mux.py` — lines at their beats, −14 LUFS, −1.5 dBFS ceiling | `out/fourier-30s-<lang>.mp4` |
| licence | `pipeline/orchestrate.py licence check` | fails the run if anything is not cleared |

Result summary: `out/report.json`. Full log: `out/make-<time>.log`.

First run also sets up the render environment (uv venv + Manim, ~2 min). Re-runs skip voice lines whose text has not changed (fingerprinted in `voice-manifest.json`); `-Force` regenerates everything.

## Change it

- **Words:** edit `narration` in `script.json` (EN) or `script.es.json` (ES) → run MAKE again. Only edited lines are re-voiced.
- **New language:** add `script.<xx>.json` (copy `script.es.json`, translate `narration` and `ui`), add `"xx"` to `languages` in `project.json`.
- **Voice:** every line clones `voice/s01.wav`, the approved English take. Delete it (and `voice-manifest.json`) to pick a new narrator.
- **LaTeX:** the equation's SVGs are cached in `media/Tex`, so no LaTeX install is needed. A *new* formula needs MiKTeX (`winget install MiKTeX.MiKTeX`).

## Licence

Voice: Fish Audio Drama 3, Community License v1.0, used under the owner's confirmation (2026-12-06) that revenue incl. affiliates is under US$500k. Re-confirm quarterly. Do not imitate an identifiable person without consent.
