# Two PCs

Code, config and scripts travel through GitHub (`SYNC FROM GITHUB.bat`). Large files that git ignores
(the sound library's audio, model weights) travel through Syncthing, directly between the two PCs, with
no cloud in between. Each PC keeps its own caches, jobs and settings.

## What lives where

| What | How it moves | Where |
| --- | --- | --- |
| Code, config, scripts, lesson scripts | GitHub | the project folder |
| This PC's settings | stays on the PC | `config/pipeline.local.json` (not in git) |
| Caches, jobs, library index, ffmpeg | stays on the PC | `.zwork/` (not in git) |
| Sound library audio (`library/sfx`, `library/music`, ...) | Syncthing | `library/` |
| Model weights (Drama 3 GGUF, ...) | Syncthing | `<projects>/models` |
| Tool checkouts (audio.cpp, ACE-Step-1.5, postiz) | installed on each PC | `<projects>/...` |
| Finished videos | rebuilt from the scripts, or copied by hand | `topics/*/lessons/*/build/` |

`<projects>` is the folder that holds the project folder (`F:\projects` on the studio PC). Config paths
write it as `{projects}`, so both PCs can use any drive. To put the tools somewhere else, set
`"paths": {"projects": "D:/ai"}` in `config/pipeline.local.json`, or the `VC_PROJECTS` environment variable.

## Set up a new PC

1. Install Git, clone the repo into a folder next to where the tools will live, e.g. `D:\projects\video creator`.
2. From that folder: `winget configure -f config\winget\configuration.dsc.yaml` (Python 3.12, uv, Git,
   PowerShell 7, Syncthing). On the PC that runs Postiz, also `config\winget\postiz.dsc.yaml` (Docker Desktop).
3. By hand: the NVIDIA driver; for building audio.cpp, CUDA and Visual Studio Build Tools
   (`tools\drama3\build_here.ps1` checks the versions; `-Force` tries a newer MSVC with an older CUDA).
4. `tools\make_video.ps1` makes `tools\.venv`; `FINISH INSTALL.bat` adds the rest; `INSTALL ACE-STEP.bat`
   if this PC makes music.
5. Syncthing (below), then `vc library index` once.

## Syncthing

Share two folders between the PCs, each with its `.stignore` copied in **before** the first sync:

- `library` in the project folder, with `config\syncthing\library.stignore` saved as `library\.stignore`.
  It keeps out the files git owns (`README.md`, `LICENCE.json`, the narrator `anchor.wav` files), so
  `SYNC FROM GITHUB.bat` never stops on "local edits".
- `<projects>\models`, with `config\syncthing\models.stignore` saved as `models\.stignore`.

Never share the whole project folder: git and Syncthing would both write the same files. Never share
`.zwork`: its caches and job database belong to one PC.

Use "Send & Receive" on both sides. If Syncthing reports a conflict file (`*.sync-conflict-*`), keep the
newer one; the library index rebuilds itself on the next build.

## What changes after merging

- The first build after merging re-voices each lesson once (the voice cache now keys on the model's file
  name). Merged together with Phase 4 it is still a single re-voice.
- `library/index.json` leaves git (the pull deletes it); each PC builds `.zwork/library-index.json` on the
  first build or `vc library index`.
