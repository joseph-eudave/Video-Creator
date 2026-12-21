# Agents

Instructions for any coding agent working in this repo (Claude Code, Codex, Cursor, Gemini CLI, a local model
with shell access).

- Read `docs/worklog/` first (pending work, features, scheduled tasks, bugs, decisions) and update it at the
  end of every session; format in `docs/worklog/README.md`.
- Project rules: `CLAUDE.md` (they apply to every agent, not only Claude).
- To make, improve or fix an animated video (animation, voice, music, subtitles, external tools such as
  EffectCraft or Blender), follow `.claude/skills/make-animated-video/SKILL.md` and its `references/`.
- For Blender animation (2D, 2.5D, 3D "scene" beats, the scene engine, Blender 5.x bpy code), follow
  `.claude/skills/blender-animation/SKILL.md`. Write a scene spec (JSON) and render it with
  `vc blender <spec.json>`; never put model-written bpy code into the pipeline.
- Other procedures live in `.claude/skills/*/SKILL.md` (add a visual beat, add a build stage, debug a render,
  licence check, run a topic end to end, update the handoff). Each starts with a one-line description of when
  to use it.
- Every final video goes to `output/<topic>/` (with a row in `output/<topic>/READY.md`). `vc build`, the Editor
  tab, `vc compile` and `vc shorts` put it there themselves. A video you render any other way (your own script,
  a one-off or test render): `vc output topics\<topic> --file <video.mp4> [--lesson <id> --lang <xx>] [--test]`.
  Step card: `pipeline/core/OUTPUT_STEP_CARD.md` (MCP `vc-review`: `get_step_card('export')`, tool `export_video`).
- Never publish, install software or spend money without the owner's yes.
