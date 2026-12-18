# 11. Blender for 2D, 2.5D and 3D animation (model-agnostic)

Date: 2026-12-13. Blender on this PC: 5.3.1 (`C:\Program Files\Blender Foundation\Blender 5.3`).
Asked for: learn Blender animation in 2D, 2.5D and 3D for these lessons, look for what already exists first, and
make a skill so the pipeline works with any model.

## What already exists (checked before building)

| Resource | What it is | Licence | Used? |
|---|---|---|---|
| [TerminalSkills/skills](https://github.com/TerminalSkills/skills) `blender-animation`, `blender-grease-pencil`, `blender-render-automation`, `blender-scripting`, `blender-compositing` | SKILL.md files for Claude Code, Codex, Gemini CLI and Cursor, written for the Blender 5.x API (slots and channelbags, GP v3, `BLENDER_EEVEE`, `media_type`, the 5.0 compositor) | Apache-2.0 | **Yes**: copied unchanged into `.claude/skills/blender-animation/references/upstream-terminalskills/` with the licence and the commit. They are the general Blender reference; we don't rewrite them. |
| [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) and forks, Blender.org's own LLM/MCP page (5.1+) | MCP servers that let an assistant run bpy code in a live Blender | various | **No** for the pipeline: they execute model-written code without guards (Blender's page says so), need a running Blender UI or socket, and tie the work to an MCP-capable client. Fine for interactive modelling by hand, not for unattended builds. |
| [kevinbadi/blender-skills](https://github.com/kevinbadi/blender-skills) | Claude skills for product shots via Blender MCP | none stated | No: no licence (all rights reserved) and MCP-based. |
| [freshtechbro/claudedesignskills](https://github.com/freshtechbro/claudedesignskills) `blender-web-pipeline` | glTF export and LOD for the web | MIT | No: about exporting models for websites, not animation. |
| [Helpsypoo/primerpython](https://github.com/Helpsypoo/primerpython) | Primer Learning's Blender library for explainer videos (object classes with keyframe helpers) | none stated | Ideas only (high-level objects that key themselves); no licence, Blender 2.8-era API. |
| [buttery](https://github.com/fletchgraham/buttery), MotionGram, Keyed | agent-friendly explainer animation in Python, not Blender (Skia/Cairo) | see each | No: Manim already covers 2D vector animation here; Blender is for what Manim can't do. |
| Animation Nodes | node-based motion graphics add-on | GPL | No: unmaintained for Blender 4+/5, a UI tool. |

## Research findings

- **Model-agnostic means a spec, not code.** Work on LLM scene generation splits into code generation
  (SceneCraft, LL3M: expressive but often fails to run and needs debug/refine agents) and constrained JSON
  (LLMER: more robust across models, validated before use). Practitioner reports on OpenSCAD and local-model
  Blender workflows say the same: a structured intermediate format checked by code is the biggest reliability
  win, especially for small local models with schema-constrained output (LM Studio/Ollama structured output).
  Our brain chain is Claude, LM Studio and Ollama, and the brain never gets tools, so a JSON vocabulary is the
  only design that works for all of them.
- **Blender 5 API changes that break most tutorials** (checked on 5.3.1, see the skill's `blender-5-api.md`):
  `Action.fcurves` removed (5.0; use the slot's channelbag), Grease Pencil rewritten (4.3; `grease_pencils` is v3
  from 5.0), EEVEE id `BLENDER_EEVEE` again (5.0), `image_settings.media_type` (5.0), compositor tree is
  `scene.compositing_node_group` (5.0). Two traps found here and in no doc: GP `stroke.start_cap` is an int, and
  GP layers use scene lights by default (strokes go black in an unlit 2D scene).
- **2D in Blender**: an orthographic camera, emission materials and the Standard view transform reproduce flat
  colours exactly; Grease Pencil v3 strokes with the Build modifier draw lines on (percentage keyed).
- **2.5D**: flat cut-outs at different depths with a perspective camera that moves give parallax (the
  After Effects technique, done in Blender with image/flat planes). Scaling each layer by its distance keeps the
  layout as written at frame 1; tinting far layers towards the background adds depth.
- **3D**: toon look from the surface normal against a fixed key direction through a constant colour ramp (the
  usual Shader-to-RGB version came out grainy from soft shadows; ink outlines vanish on the dark stage),
  metal/glass with Principled; easing presets from Blender's own interpolations (BACK, EXPO, BOUNCE, SINE).
  Blended transparency breaks depth sorting of solids, so 3D uses dithered.
- **Speed (RTX 3070, EEVEE, 720x720)**: 2D about 0.5 s/frame, 2.5D about 0.5 s/frame, 3D about 2 s/frame at
  24 samples; 16 samples and the normal-based toon halved it (5 s at 720x720: 2 min). A 5 s 3D scene is a few minutes, so the writer is told to use at most 2-3 scenes per video.

## What was built

- `pipeline/engines/blender_spec.py`: the vocabulary (styles, kinds, shapes, entrances, motions, cameras,
  finishes, colours), `check()`, `normalize()` (clamps, defaults, frames, file resolution, offline fallback),
  `prepare()` (icons, photos, models through the existing licence-checked fetchers), cache key and render.
- `pipeline/engines/blender_scene.py`: the reviewed bpy script that builds and renders any spec.
- `scene` beat in `visuals/beats.py` (doc, schema, checks) and `visuals/lesson_scene.py` (overlay box, falls back
  to icons or a statement); the visuals stage renders it under the GPU lock and composites it with
  `visuals/overlays.py`.
- `vc blender spec.json`: render any spec by hand or from any agent, with a preview video and contact sheet.
- `.claude/skills/blender-animation/`: SKILL.md, `references/blender-5-api.md`, the upstream skills, and one
  example scene per style. `AGENTS.md` points other agents (Codex, Gemini CLI, Cursor) to it.
- Tests: `tests/test_blender_scene.py` (no Blender needed).

## Not done yet

- Character animation (rigs, walk cycles): out of scope for these lessons; the upstream animation skill covers
  armatures if it is ever needed.
- Shadows on a ground plane under transparent film (EEVEE has no shadow catcher; would need Cycles or a
  composited shadow pass).
- Hand-drawn wobble for 2D lines (Grease Pencil Noise modifier) as a "sketch" finish.
