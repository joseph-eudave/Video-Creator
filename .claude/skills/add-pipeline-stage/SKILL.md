---
name: add-pipeline-stage
description: Add a new build stage or change what a stage reads and writes in pipeline/core/build.py. Use for anything that adds a step between voice and package.
---

# Add or change a build stage

Stages live in `pipeline/core/build.py` and run in the order of `STAGE_OBJS`.

1. Subclass `Stage`: set `name` (and `gpu = True` if it uses the GPU; the runner then takes `.zwork/gpu.lock`).
2. `plan(ctx, L, lang)` returns `(params, inputs, outputs)`.
   - `params` must hold every setting that changes the output (model, seed, sampling settings, config
     values). The content-hash cache in `core/cache.py` only reruns the stage when params or input files
     change, so a missing setting means stale output.
   - `inputs` and `outputs` are `Path`s.
3. `run(ctx, L, lang, log)` does the work and returns a small dict for the build report. Use
   `config.local()` for paths, `ctx.ffmpeg()` for FFmpeg, and `_stream()` for long subprocesses.
4. Never delete or overwrite files the owner edits by hand. Shared files such as `package.json` go through
   `core/publish_state.py`.
5. Add it to `STAGE_OBJS` in the right position, and to the stage list in `CLAUDE.md`.
6. Tests: a unit test for any pure logic you add (put it in a small module that imports without Manim/FFmpeg).
7. `vc build topics\fourier --dry-run` shows the stage in the plan on the Windows PC.

Look for an existing open-source tool first (FFmpeg filters, WhisperX, OpenTimelineIO, ...) and record the
licence check in the PR.
