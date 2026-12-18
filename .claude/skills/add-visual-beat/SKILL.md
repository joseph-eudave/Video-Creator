---
name: add-visual-beat
description: Add or change a visual beat type in the lesson DSL (statement, plot, bars, diagram, live visualizers...). Use when a lesson needs a visual that no beat covers, or a beat renders badly.
---

# Add or change a visual beat

A beat is one JSON object in a script segment's `"visual"`. Three places must agree:

1. `pipeline/visuals/beats.py`
   - `REQUIRED[type]`: the keys the writer must give.
   - `DSL_DOC`: one line with a short example. The writer only knows what this text says, so keep it exact.
   - `check()`: extra validation (lengths, matching lists, colours). Expressions go through `_expr_ok`, which
     uses `visuals/safe_expr.py`. Never `eval` anything else.
2. `pipeline/visuals/lesson_scene.py`: a method `b_<type>(self, b, budget)` that builds mobjects and animates
   within `budget` seconds. Use `T()` for text, `fit()` to stay inside `STAGE_W` x `STAGE_H`, the palette
   (`ACC`, `INK`, `MUTED`, `BG`), and lay out relative to the frame (works in 9:16 and 16:9).
3. `tests/`: add cases to a test for `beats.check()` (accepted example and at least one rejected one).

Before writing a new beat, check whether an existing one with a new option would do, and whether a
maintained Manim plugin already draws it (look on PyPI / GitHub; licence must allow a monetised channel).

## Check it

- `python -m pytest` (fast, no Manim needed).
- On the Windows PC: render a draft of one lesson that uses the beat:
  `vc build topics\<slug> --lesson <id> --stage visuals --force`, then look at a still frame from
  `topics\<slug>\lessons\<id>\build\<lang>\` (the render and its log under `logs\visuals.log`).
- Check text does not overlap the caption band (`CAP_Y`) or the title (`TITLE_Y`) in both orientations.
