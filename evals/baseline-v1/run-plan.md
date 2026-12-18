# Baseline v1 run plan (for a Claude Code session on Firebat)

Goal: measure where the local model (qwen3.5:9b) falls short of Claude in today's pipeline, before any change.
This is Phase 0 of the design doc "Video-Creator: making any AI agent produce the same quality video".

Rules for this run
- Do not change pipeline code, config or prompts. Do not commit or push. Use the current working tree on branch
  fix/local-brain-visuals as it is, and record its commit hash and `git status --short` in summary.md.
- Write a small runner in a new folder outside the pipeline package (for example `evals/baseline-v1/run.py`, left
  uncommitted). It calls the pipeline's own plan and write functions with the brain chain forced to
  ["ollama"] (model qwen3.5:9b) or ["claude-cli"]. No new installs; standard library plus what the repo already uses.
- Inputs: briefs.yaml and scoring.md from this folder. Plan each brief to exactly 1 lesson in its format.
- Run all local runs first, then Claude runs, so the GPU is not shared. Note that Claude runs use Joseph's Claude
  subscription quota; stop and report if the usage limit is reached.
- Judge pairs as scoring.md says. Render only the 2 briefs named in level 4.
- Stop after one failed attempt per brief per model; record the failure instead of retrying outside the pipeline.

Deliver
- results/ as scoring.md describes, plus the 4 rendered videos.
- A short report: hard-gate pass rate per model, the 5 biggest level-2 gaps, pairwise win-or-tie rate per question,
  the 3 most common local failures with one example each, and total run time.
