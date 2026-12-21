# Code2Image guide: illustrations drawn in code

Step card: `CODE2IMAGE_STEP_CARD.md`. Comparison with Sand3D and why we use both: `research/14-code2image-vs-sand3d.md`.

## What it is

[Code2Image Master](https://github.com/Correr-Zhou/code2image-master) (Apache-2.0) is an agent skill. Claude Code or
Codex writes SVG, canvas or Python drawing code, renders it, and an independent reviewer subagent judges the
picture until it meets the brief. It uses no image model, so the picture is original artwork made in code. Nothing
needs an AI-media disclosure, and there is no per-picture cost or model licence.

## Where it fits in a video

- The `illustration` beat: `{"type": "illustration", "prompt": "...", "label": "..."}`. It is for an idea with no
  photo or icon: a metaphor, a process, an imagined scene, a physics picture. It is allowed in the 2D style, at
  most 3 per video.
- The scene shows the picture with a slow push-in, its label above it, and captions below it. So keep the subject
  in the middle 70 % and put no words in the picture.
- Without a drawing, the beat shows its icon or label, so the build never stops for a missing picture.

## Settings

`engines.images.source` (GUI: Settings, "Drawn pictures (illustration beats)"):

| value | meaning |
|---|---|
| `auto` (default) | a stored Code2Image drawing if there is one, else the local image model (ComfyUI), else the label |
| `code2image` | only Code2Image drawings; the visuals log counts the beats still waiting |
| `comfyui` | only the local image model |
| `off` | no pictures; the icon or label |

`engines.images.code2image`: `skill` (default `~/.claude/skills/code2image-master`), `size` (default 1080 x 1080),
`style` (house style text; it is part of the key, so changing it asks for new drawings).

## Files

- `.zwork/code2image/<topic>/jobs.json` and `JOBS.md`: what to draw, made by `vc code2image todo`.
- `library/images/code2image/<key>.png` with `<key>.png.licence.json` (licence "original (drawn in code)",
  tool licence Apache-2.0, `ai_generated: false`). The licence stage lists it like any other asset.
- `library/images/code2image/source/<key>/`: the drawing code, so a picture can be changed later.

## What good looks like

- It reads at phone size, about 400 px wide: one subject, big shapes, strong value contrast.
- The physics is right. Sound is a longitudinal wave: the air bunches and spreads along the direction of travel,
  and a compression sits right at a cone that has just pushed. Check the drawing against the narration, not only
  against taste.
- House palette: deep navy `#0F1726`, amber and teal accents, flat shapes, soft light.

## Troubleshooting

- `vc code2image status` says "not ready": clone the repo into the skill folder and install Node 22+ and the
  skill's runtime (`references/setup.md` in the skill).
- A drawing does not show up: the prompt or `style` changed, so the key changed. Run `vc code2image todo` again.
- Slow or costly: each review is a subagent call with images (about 100k tokens). Simple pictures need one
  review; keep the skill's revision limits.
