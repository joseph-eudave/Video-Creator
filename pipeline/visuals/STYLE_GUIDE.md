# Animation styles: guide

Short version: an animation style is a menu of picture types (beats) the writer must use, plus two limits the
checker enforces. Three are built in: **3D** (the default), **2D** and **Manim**. More are added in config, no
code needed, as long as the beat types already exist.

## Why this exists

In December 2026 videos written by the local model (Qwen3.5 9B through LM Studio) came out mostly as text slides.
Four things let that happen, and each now has a guard:

| What happened | Guard now |
|---|---|
| The writer's only example beat was a `statement` (text), and a small model copies the example | The example is the style's main beat, and the prompt has an ANIMATION STYLE block with the beats to use |
| `visual` was optional and its type could be any word | With a style, the schema requires `visual` and lists the allowed types; backends that constrain decoding (Claude `--json-schema`, Ollama `format`, LM Studio `response_format`) cannot leave it out |
| A script that still broke its rules after three revisions was built anyway | The visuals stage stops before rendering when the pictures break the style |
| Any missing, unknown or crashing beat became a text slide with one line in visuals.log | The scene records every fallback in `build/<lang>/logs/fallbacks-*.json`; the stage stops when there is more than `engines.visuals.max_fallbacks` (default 0) |

### What the job logs showed on 2026-12-18 (and the repairs since)

The first runs with these guards (LM Studio qwen3.5-9b, "filter resonance explained", 3D) still stopped. The
model did pick animated beats (assembly, scene, waveform, spectrum, scope), but got small details wrong and did not
fix them in three revisions. The old last-resort repair then replaced each of them with a statement, and the
visuals stage stopped on the text share. The details it got wrong:

| Model wrote | Now (`visuals/beats.py repair`, every round) |
|---|---|
| an assembly with one part | a 3D scene of that object (`assembly_as_scene`) |
| a plot expression in Python: `A if x>=6 else 0`, `max(0, x)` | `A`, `maximum(0, x)` (`fix_expr`); still unsafe = unchanged |
| a wrong optional word in a scene (camera, light, colour, enter, motion, an unknown shape or item kind) | dropped or read as the nearest kind; an unknown shape becomes a model search (`tidy_scene`) |
| an assembly with bad ids, unknown shapes, moves/shots/effects naming nothing, an "at" word never said | ids made into words, unknown shape -> model part, the bad move/shot dropped, the word -> 0.3 (`tidy_assembly`) |
| icons with labels but no names | names searched from the labels |

When the revision loop gives up (`repair(lossy=True)` and `visual_gate.promote`), in a style with scene beats:
an assembly that still breaks a rule shows its parts side by side in a 3D scene; a waveform, scope, live or envelope
beat with no demo draws its shape as a 3D line; and when the style still has too few main beats, icons beats
become a 3D scene of the same icons. Only what is left after that becomes a statement, and the visuals gate still
stops a video that ends up mostly text. The error messages the writer sees now carry the fix (the demo recipe to
add, the scene beat to use, which segments to turn into a main beat), and the style block tells the writer not to
copy the example's object (it drew the example's dynamic microphone into a filter lesson).
Tests: `tests/test_local_model_visuals.py` (built from the beats the model really wrote).

## The built-in styles

| Style | Main beats (most segments) | Also allowed | Limits |
|---|---|---|---|
| 3d | assembly, scene (Blender) | icons, diagram, steps, number, compare, bars, plot, equation, timeline, keyboard, live scopes | main ≥ 40 %, text ≤ 20 % |
| 2d | icons, diagram, steps, compare, timeline, bars, keyboard | number, plot, equation, live scopes | main ≥ 50 %, text ≤ 20 % |
| manim | plot, sum_of, equation, live scopes, bars, number | diagram, steps, compare, timeline, keyboard, chain, meter, manim | main ≥ 50 %, text ≤ 20 % |

Text-only beats are `statement` and `keep`. In a 3 to 6 segment video "≤ 20 %" means one at most.

A style only offers beats this copy of the pipeline can draw. If a main beat is missing (for example the 3D
`scene` and `assembly` beats on a PC without the toolbox), the style shows as "not installed" in the GUI and
`vc styles`, and planning with it stops with the reason. Beats from the style's list that are missing are simply
left out of the menu.

All three render through the Manim lesson scene today; 3D beats bring Blender clips into it. The `renderer` field
is there for a future style with its own engine (for example Motion Canvas for 2D).

## Picking a style

- GUI: New topic → **Animation style** (next to Length). The default is pre-selected; styles that cannot render
  on this PC are shown greyed out.
- CLI: `vc new "topic" --style manim`, `vc plan "topic" --style 2d`. Without `--style`, the default from config.
- The style is saved in `topic.json` (`animation_style`), in each lesson's plan (`visuals.style`) and in each
  script (`animation_style`). A lesson's own style wins, so one lesson can differ by editing plan.json.
- Topics planned before styles existed have none: the build checks them against the default style (3D) and stops them,
  so rewrite the lesson, or record `"animation_style"` in its script if the old look is wanted.
- An image or illustration with no picture found and no icon counts as a text fallback and stops the build.

## Adding or changing a style (config/pipeline.json)

```json
"engines": {"visuals": {
  "default_style": "3d",
  "max_fallbacks": 0,
  "styles": {
    "chalk": {"label": "Chalkboard", "description": "Hand-drawn maths on a dark board",
              "main": ["plot", "equation", "sum_of"], "support": ["steps", "number"],
              "min_main": 0.6, "max_text": 0.2,
              "guide": "Draw every idea as a curve or an equation that builds.",
              "example": {"type": "equation", "tex": "f = 1/T"}},
    "2d": {"min_main": 0.6},
    "manim": {"enabled": false}
  }}}
```

Keys: label, description, renderer, main, support, min_main, max_text, guide, example, enabled. A built-in
style is changed key by key. Edit the file by hand; code never writes it.

## When a video still shows text

1. `vc visuals-report topics/<slug>` (or MCP `visuals_report`). Per segment: planned beat, "text only",
   "FELL BACK TO TEXT" with the error. The header shows who wrote the script (`written_by`), whether its checks
   passed, and the style.
2. **Planned as text** → the writer chose it. Rewrite (`vc write topics/<slug> --force`); with a style the
   revision loop now pushes back. If it keeps happening with one model, use a bigger model for the writer role
   (`brain.roles.writer.chain`).
3. **Fell back to text** → a beat crashed while drawing. The error is in the report and in `visuals.log`. Fix the
   beat's data (empty labels are a known cause) or the beat's code, and add a test.
4. **written_by is the local model when you expected Claude** → the Claude CLI was unavailable (plan limit,
   login) and the chain moved on. Check `data/metrics.jsonl` for the backend of each call.

## Settings

| Setting | Default | What it does |
|---|---|---|
| engines.visuals.default_style | 3d | style for new topics when none is picked |
| engines.visuals.max_fallbacks | 0 | beats that may become text before the visuals stage stops |
| engines.visuals.styles | built-ins | add or change styles |

## Tests

tests/test_animation_style.py: style table and config overrides, the checker, the schema, the prompt, the build
gates, the report, the GUI field and the CLI.
