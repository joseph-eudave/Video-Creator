# Upstream Blender skills (TerminalSkills, Apache-2.0)

General Blender 5.x scripting knowledge, copied unchanged so agents read it here instead of re-deriving it:

| File | What it covers |
|---|---|
| blender-animation.md | keyframes, layered Actions, slots and channelbags (5.0 removed `action.fcurves`), NLA, drivers |
| blender-grease-pencil.md | Grease Pencil v3: layers, frames, `drawing.add_strokes`, GP materials and modifiers |
| blender-render-automation.md | headless renders, engines (`BLENDER_EEVEE` in 5.x), `media_type`, batch output |
| blender-scripting.md | bpy basics, data API vs operators, scenes, objects, materials |
| blender-compositing.md | the 5.0 compositor API (`scene.compositing_node_group`, Group Output) |

- Source: https://github.com/TerminalSkills/skills (skills/blender-*/SKILL.md), commit 7e76370418c652bea0e656b351cdc1644b446fee (2026-12-12).
- Licence: Apache License 2.0, full text in LICENSE next to this file. The repository has no NOTICE file.
- Changes: none. The files keep their upstream front matter; they sit under references/, so no agent loads them as
  skills of their own. Where they and ../blender-5-api.md disagree, ours was checked on this PC's Blender 5.3.1.
- Update: download the same paths again and change the commit above.
