# Step card: animation style

**Goal:** every video looks like its style (3D by default) and is never a row of text slides.

**Input:** the topic and the style picked in the GUI or with `--style` (3d, 2d, manim, or one from config).
**Output:** a script whose visual beats fit the style; a render with no beat that fell back to text.

Tools: MCP `animation_styles`, `style_check`, `visuals_report`; CLI `vc styles`, `vc visuals-report <topic>`.

## Steps
1. Pick the style. `vc styles` (or MCP `animation_styles`) lists them and says which this PC can render.
   3D is the default; a style that cannot render here stops at planning with the reason.
2. Write the script. Each segment has a `visual`. Use a **main beat** of the style in most segments
   (3D: assembly, scene; 2D: icons, diagram, steps, compare, timeline, bars, keyboard; Manim: plot, sum_of,
   equation, live scopes, bars, number). Text-only beats (`statement`, `keep`) at most once in a short video.
3. Run `style_check` on the script (the writer does this in its revision loop). Fix every error:
   - "show only text" → replace the statement with the style's main beat that shows the same idea.
   - "only N of M segments use a main beat" → turn the weakest flat beats into main beats.
   - "is not part of the style" → use a type from the list in the error.
4. Build. The visuals stage stops before rendering if the script still breaks its style, and stops after
   rendering if any beat could not be drawn and became text.
5. If it stops, run `vc visuals-report <topic>`. It shows each segment's planned beat, "FELL BACK TO TEXT" with
   the error, and who wrote the script. Fix the beat (or the renderer bug), then build again.

## Rules
- Never make a picture smaller or simpler to pass; pick the beat that shows the idea.
- Do not raise `engines.visuals.max_fallbacks` to ship a video; it is for testing a new beat type.
- A new style goes in config `engines.visuals.styles` (see STYLE_GUIDE.md) with a test in
  tests/test_animation_style.py.
