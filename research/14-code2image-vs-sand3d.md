# 14. Code2Image Master vs Sand3D: which to use for what

Date: 2026-12-21, PC_Estudio (RTX 3070 8 GB). Asked for by Joseph: compare Sand3D and
[Code2Image Master](https://github.com/Correr-Zhou/code2image-master) to find the best option, and add Code2Image
to the animation tools and the GUI.

## Short answer

They do different jobs, so the pipeline keeps both:

- **Sand3D (vc3d)** for real objects the viewer should recognise and see work: a woofer, a microphone, an
  object that turns, opens up or comes apart. Its sizes come from datasheets (`refsheet.json`), and a check
  compares the render with the reference photos. That is what the 3D style is built on.
- **Code2Image** for 2D pictures of ideas: a metaphor, a process, an imagined scene, a physics picture such as
  compressions and rarefactions in air. In the pipeline it draws the `illustration` beat. That beat had no picture
  on any PC before, because the owner chose not to download an image model (`PROCESS.md`, 2026-12-19). It also
  works for thumbnails.
- **Neither replaces Manim** for graphs, waves and equations that move with the narration.

## The test (same lesson, one picture each)

Lesson: Topic 1, 01 "Sound is a pressure wave". Files in `output/tool-tests/` of the PC_Estudio checkout.

| | Code2Image Master | Sand3D 1.7.0 |
|---|---|---|
| Picture | `code2image/lesson01-speaker-compression/speaker-compression.png`: a speaker pushing air; particles bunched into compressions and spread into rarefactions, placed from a real pressure profile | `sand3d/woofer-6in5-hero.png`: the 6.5-inch woofer example, photoreal, sizes from the datasheet |
| Output | still image (SVG + PNG, 1080 x 1080); layers and parameters are editable | 3D model (GLB), stills, turntables and exploded views, animation clips (`explain`) |
| Shows physics | yes, and it was physically checked: the first version had the compressions a quarter wave off and hard edges, and the reviewer caught missing rarefactions | the object only; air and waves would need another tool |
| Machine time | about 2 s to render (Chrome); CPU only | 133 s for one 1600 x 1600 still (Cycles on the CPU, 64 samples, model build included); a few seconds a frame for clips |
| Agent time | about 15 minutes: plan, write the script, 3 renders, 2 independent reviews, 1 rejected polish pass. Each reviewer call used about 100k tokens | the model is written once per object (hours, with research); after that, renders need no agent |
| Licence | Apache-2.0; output is original artwork made in code, so no AI-generated media and nothing to disclose | sand3d Apache-2.0, bpy GPL-3.0 (the renders are ours); reference photos need a licence each |
| Small local model | poor: it has to write good drawing code and judge pictures (vision), and needs subagents. Use Claude Code or Codex | good for scene plans: `plan-schema` + `plan-check` give structured output a small model can fill, and `tools/local_plans.py` scores it (8 briefs). Modelling a new object still needs a strong coder |
| Runs inside the build | no: it is an agent skill and the brain never gets tools. Done before the build (`vc code2image todo` / `add`) | no for new models; yes for rendering a model that exists |

## Recommendation

1. Keep Sand3D as the engine of the 3D style and finish wiring it into the pipeline (worklog PENDING,
   "3D models from reference images: apply the module").
2. Use Code2Image for the `illustration` beat (now in the 2D style, at most 3 per video) and as the thumbnail
   artist. It costs nothing per picture and makes no AI-generated media. Spend Claude time only on pictures a
   diagram or icon can't show.
3. Don't buy or download an image model for illustrations for now.

## What was added (branch `feat/code2image`)

`pipeline/engines/code2image.py` (jobs, stored drawings with a licence sidecar, `skill_ready`); `vc code2image
status|todo|add`; the visuals stage uses a stored drawing before ComfyUI (`engines.images.source`: auto,
code2image, comfyui, off) and a new drawing re-renders only its scene; `illustration` is allowed in the 2D style;
the GUI Settings has "Drawn pictures (illustration beats)"; step card and guide in `pipeline/visuals/CODE2IMAGE_*`,
MCP step `code2image` and tools `code2image_todo` / `code2image_add` in `vc-review`. Tests: `tests/test_code2image.py`.

Install on another PC: the skill folder in `~/.claude/skills/code2image-master` (git clone of the repo) and Node 22+
with the skill's `runtime` installed (`references/setup.md` in the skill). `vc code2image status` says what is missing.
