# Moving from Firebat to PC_Estudio

Measured on Firebat on 2026-12-21. PC_Estudio is the main PC from now on. Everything git tracks is on GitHub; this
page lists what git ignores. `<projects>` is the folder that holds the project folder on each PC.
Setup of a new PC and the Syncthing ignore files: `plan/two-pcs.md`.

## Copy these (not on GitHub; some cannot be downloaded again)

| What | Path on Firebat | Size | Why |
| --- | --- | --- | --- |
| Joseph's voice: folder with take, transcript, tests | `library/voices/joseph/` | 16 MB | private, only copy; never in git |
| Joseph's voice: ES narrator | `library/voices/es/joseph.wav`, `joseph.txt`, `takes/` | 6 MB | private, only copy; never in git |
| Narrator samples | `library/voices/samples/` | 5 MB | optional, can be made again |
| Sound library, normalised packs | `library/sfx/packs/`, `library/sfx/credits.json` | 117 MB | used by the sfx stage |
| Sound library, original downloads | `library/sfx/raw/` | 433 MB | source of the packs |
| Sonniss GDC 2026 part 5 | `library/sfx/Sonniss.com-GDC2026-GameAudioBundle5of5/` | 897 MB | source of the packs |
| Generated effects | `library/sfx/generated/*.wav` | 10 MB | optional: the old noise takes, to be made again |
| 3D assets | `library/models/` | 19 MB | Poly Haven and TRELLIS models |
| Lesson history and backlog | `data/` | 0.5 MB | backlog, metrics, variation history |
| Finished test videos | `output/` | 46 MB | optional |
| Drama 3 (voice clone model) | `<projects>/models/Drama-3-GGUF/` | 18.93 GB | or download again: `Jmica/Drama-3-GGUF` |
| ACE Music V1 Flash weights | `%USERPROFILE%\acemusic-flash\models\` | 8.01 GB | or download again |
| Stable Audio 3 small-sfx weights | `%USERPROFILE%\.cache\huggingface\hub\models--stabilityai--stable-audio-3-small-sfx\` | 3.3 GB | gated on Hugging Face; copying avoids the login |
| Whisper small, medium, large-v3 | `%USERPROFILE%\.cache\huggingface\hub\models--Systran--faster-whisper-*` | 0.5 + 1.5 + 2.9 GB | config uses `small`; the rest is optional |
| LM Studio Qwen3.5-9B | `%USERPROFILE%\.lmstudio\models\lmstudio-community\Qwen3.5-9B-GGUF\` | 6.1 GB | local brain; optional while Claude is the brain |
| Topic 1 lesson 01 redo, voices and frames | `<projects>/vc-wt-lesson1/topics/sound-is-a-wave/lessons/01-sound-is-a-pressure-wave/{build,voice}/` | 9.0 GB | unfinished: EN frames complete, ES stopped at 1,716 of about 5,345; copying EN saves a long render |

Check first what PC_Estudio already has: it may hold some of the models.

## Install again on PC_Estudio, do not copy

Python environments hold absolute paths and do not survive a move.

- `tools\.venv`: `tools\make_video.ps1`, then `FINISH INSTALL.bat`.
- `<projects>/audio.cpp` (runs Drama 3; Firebat: commit 4faef969, CUDA 13.5): `tools\drama3\build_here.ps1`.
- `<projects>/stable-audio-3` (5.9 GB), the voice-clean environment (`<projects>/speech-enhance-test`, 6.6 GB;
  steps at the top of `pipeline/engines/voice_clean.py`) and the ACE Music environment (4.4 GB, `INSTALL ACE-STEP.bat`
  is for the old ACE-Step 1.5, see HANDOFF.md for V1 Flash).
- `config/pipeline.local.json` is per PC. Do not overwrite the one on PC_Estudio. Settings worth carrying over from
  Firebat: brain chain `claude-cli`, `claude-sdk`; music `ace-music-flash`; `voice_clean.enabled` true.
- Secrets (`.env`, tokens, the Claude and Hugging Face logins): sign in again by hand.

## Leave on Firebat

`library/renders` (2.5 GB), `library/icons`, `library/images`, `library/tex-cache` and `.zwork` are caches.
`demixer` (29 GB), `D:\voice-cleaners` (8.6 GB) and the Nanbeige and NeoHorse models (8.4 GB) are tests the
pipeline does not use.

## Steps

1. On PC_Estudio, in the project folder: `git status`. If it is clean, `git switch main` and `git pull --ff-only`.
2. Pause any build on both PCs.
3. On both PCs, copy `config\syncthing\library.stignore` to `library\.stignore` and
   `config\syncthing\models.stignore` to `<projects>\models\.stignore`. On Firebat also add the lines `/renders`,
   `/icons` and `/images` to `library\.stignore` to skip the caches.
4. In Syncthing on Firebat (already paired with "Pc Estudio"): add the folders `library` and `<projects>\models`,
   and share them with Pc Estudio only. Do not share them with the phone: `library` holds the private voice files.
5. On PC_Estudio accept both folders and point them at its own `library` and `<projects>\models`.
6. Copy the rest by USB disk or network share to the same paths: `data`, `output`, the ACE Music, Stable Audio and
   Whisper folders and, if wanted, the lesson 01 folders. With `robocopy <from> <to> /E /XO` newer files on
   PC_Estudio are kept.
7. On PC_Estudio: `vc library index`, `vc health`, then `python -m pytest -m "not gpu"`.
8. Keep Firebat's files until a full lesson has been built on PC_Estudio.
