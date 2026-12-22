---
name: blender-animation
description: Make or change Blender animation for lesson videos - 2D (flat shapes, Grease Pencil lines that draw themselves), 2.5D (cut-out layers and a moving camera, parallax) and 3D (solid objects, models, toon or metal finish, orbiting camera). Use when a lesson needs a "scene" beat, when a Blender render looks wrong, when adding a shape, entrance, motion, camera move or style to the scene engine, or when porting Blender code to 5.x.
---

# Blender animation (2D, 2.5D, 3D)

Blender renders animated scenes that the Manim stage can't: real depth, parallax, drawn strokes, spinning
objects. Everything goes through one **scene spec** (JSON), so it works the same whichever model writes it:
Claude, a local LM Studio or Ollama model, or you by hand.

```
brain (any model) -> {"type":"scene", ...}  -> engines/blender_spec.py   check + normalize (plain Python, tested)
                                             -> engines/blender_scene.py  runs inside Blender 5.x, renders PNGs
                                             -> visuals/overlays.py       laid over the Manim render
```

**Never let a model write bpy code for a video.** The brain has no tools (CLAUDE.md), Blender's API changed in
4.3, 4.4 and 5.0, and code from a model runs with full access to this PC. A model picks words from a fixed
vocabulary; our reviewed script turns them into Blender calls. Research and sources:
`research/11-blender-animation.md`.

## Try a scene by hand (any agent, any model)

```
vc blender .claude\skills\blender-animation\examples\2d-payment-flow.json --seconds 4 --size 720x720
```

It checks the spec, fetches icons/photos/models, renders with Blender and writes `preview.mp4` (on the stage
colour) and `sheet.png` (a contact sheet). **Look at the sheet before you call a scene done**: most problems
(too small, overlapping, too dark, nothing moving) are visible there and nowhere else. Renders are cached by
content in `library/renders/scenes/<hash>/` with `blender.log` beside the frames.

Worked examples, one per style, in `examples/`: `2d-payment-flow.json`, `2.5d-parallax-layers.json`,
`3d-coin-orbit.json`.

## The spec

The writer's reference is `blender_spec.DOC` (it goes into the prompt through `visuals/beats.py` DSL_DOC);
the schema is `blender_spec.schema()`. In short:

- `style`: `2d` | `2.5d` | `3d`. `camera`: `static`, `push_in`, `pull_out`, `pan_left`, `pan_right`, `rise`,
  `orbit` (3d only).
- `light` (3d only): `studio`, `soft`, `warm`, `sunset`, `daylight`, `night` or `none`. Each word is a Poly Haven
  HDRI (CC0, `blender_spec.LIGHTS`, fetched once into `library/hdri/polyhaven/<id>/` with an md5 check and a
  licence sidecar). Default: `studio` when an item is soft/metal/glass or a model, else `none` (toon and flat are
  emission, an HDRI would change nothing). The background stays transparent; the HDRI only lights and reflects.
  Offline, the scene falls back to the three area lights. Turntables (`object` beats) always use `studio_small_09`.
- `items` (1-12): `shape` (circle, square, rounded, triangle, star, ring, hexagon, pill, sphere, cube, cylinder,
  cone, torus, coin, block), `text`, `icon` (Iconify id), `image` (Commons search), `model` (Poly Haven words),
  `line` (2-12 points, draws itself), `arrow` (`from`/`to` item indices, draws itself).
- Placement in the shot's own units: `at` [x, y] -1..1, `size` a fraction of the short side (for lines: the
  thickness), `depth` 0 (front) .. 3 (back) in 2.5d.
- Time as a fraction of the segment: `start` 0..0.9. Entrances: pop, fade, grow, drop, slide_left, slide_right,
  slide_up, draw, none. Motions after entering: spin, float, pulse, bounce, orbit. Finish (3d): toon, soft,
  metal, glass.

`check()` rejects unknown words and broken links (the writer fixes them in its revision loop). `normalize()`
clamps numbers, fills defaults, turns times into frames, resolves files and turns a missing icon, photo or
model into a labelled circle, so a scene still renders offline.

## How each style is built (blender_scene.py)

| | 2d | 2.5d | 3d |
|---|---|---|---|
| camera | orthographic, looks down -Z | perspective, flat | perspective, tilted 12 degrees; orbit = pivot empty |
| colour | Emission + Standard view transform (exact hex) | same, far layers tinted towards the stage colour | toon (normal-based cel bands, no grain), soft, metal, glass |
| lines | Grease Pencil v3 stroke + Build modifier (percentage keyed) | curve with bevel, `bevel_factor_end` keyed | same, with cone arrow heads |
| depth | none | z = -4 x depth; x, y and size scaled by (D + z)/D so the layout matches `at` at frame 1 | real 3D bodies, Solidify/Bevel on 2D outlines |

Every item is hidden (`hide_render` keyed CONSTANT, children too) until its start frame. Fades key a per-item
"alpha" Value node mixed with a Transparent BSDF (material render method BLENDED). Easing uses Blender's own
interpolations (BACK for pop, EXPO for slides, BOUNCE for drop, SINE for camera moves); loops use a CYCLES
F-Curve modifier.

## 3D assembly beats (assembly_spec.py + blender_assembly.py)

The `assembly` beat: toon parts that drop in, snap or slide into place, explode apart (and back) or swap
material, with macro / orbit / push_in / pull_out shots, glow / spark / current effects and bold caption words.
Moves, shots, effects and captions take `"at"` as a word of the segment's narration (timed by the take's own
word times when `words.json` has them, else by character share) or a 0-1 fraction.

- `engines/assembly_spec.py` (plain Python): `check()` (ids, shapes, parts sinking into each other, words that
  are not in the narration), `normalize()` (the render spec: frames, camera keys fitted to the parts and to
  where an explode leaves them), `render_spec()` (check pass, then the full render).
- `engines/blender_assembly.py` (bpy): `--mode check` renders low-res `still_<frame>.png` at `check_frames()`
  and writes `report.json` (parts out of frame, ignoring a part still on its way in and, in a close shot, every
  part but the target; parts overlapping). Out of frame pulls the camera back (zoom 1.25, then 1.55) before the
  full render; overlaps are logged as `checks` on the clip. `--mode render` writes `f_%04d.png`.
- Sound in air: a 3d scene with an `air` item (`engines/air.py`: up to 3000 particles, the real travelling wave, `track`,
  `graph`, `mark`) and a `woofer` model with `"motion": "play"`, whose cone moves in step. A speaker is always the
  realistic model; `check()` refuses a shape labelled speaker, altavoz, parlante, bocina or woofer.
- Vertical (9:16): give the `air` item `"dir": "up"` (woofer below with `"turn": [40,0,0]`, `human ear` above); the scene
  then fills the frame. Keep everything between y -0.62 and 0.95: title above, burned captions and app buttons below.
- Our own reusable models live in `library/models/own/<words>/` (README there): woofer, microphone, human ear. Look there
  first. A new one from a picture: `tools/vc3d/relief/picture_to_model.py` (front views) or `vc trellis` (all sides).
- Never render in Blender while ComfyUI is drawing: the card runs out and ComfyUI's server dies. Use the GPU lock.
- Models take `"turn": [x, y, z]` in degrees (scene and assembly). Our woofer lies face up: `[65, 0, 25]` shows its
  cone in a scene, `[0, 90, 0]` points it right in an assembly. Several short slides (0.6 or less) make a part wiggle.
- Styles: `toon` (cel bands, black Freestyle outlines) and `flat` (soft bands, thin grey lines). A topic guide
  line `3D style: toon|flat` is the default when the beat names none.
- A part may be `"shape":"model"` with `"model":"words"`: a Poly Haven CC0 model (blender_shot.find_model), one per
  beat; without a match it falls back to a block. Pixal3D is blocked by `licence.py`; TRELLIS.2 models are not used.
- Cost on the RTX 3070: about 1.4 s a frame at 720x960 with Freestyle (a 12 s beat: ~7 min); the check pass
  is ~15 s.
- Borrowed patterns, credited in assembly_spec.py: qualixar/brief2mp4 (MIT: orbit rig, easing, bounding-box
  framing) and manfye/blender-film-making (MIT: headless run, EEVEE name fallback, layered-action f-curves).

## Extending it

Add a word (a shape, an entrance, a motion, a camera move):

1. Add it to the tuple in `blender_spec.py` (SHAPES, ENTERS, MOTIONS, CAMERAS) and to `DOC`.
2. Build it in `blender_scene.py` (`make_shape`, `Scene.reveal`, `Scene.motion`, `Scene.camera_move`).
3. Test the spec side in `tests/test_blender_scene.py` (no Blender needed), then render an example with
   `vc blender` and look at the sheet. Add an example JSON if it is a new look.
4. Keep it a word, not a number the model has to tune: models get names right far more often than values.

Before writing bpy code read `references/blender-5-api.md` (what was checked on this PC's Blender 5.3.1, with
the traps we hit) and, for anything broader, the upstream skills in `references/upstream-terminalskills/`
(animation and channelbags, Grease Pencil v3, render automation, scripting, compositing; Apache-2.0).

## Rules

- Blender runs headless: `blender -b --factory-startup --python-exit-code 1 -P script -- args`. Paths absolute.
- The visuals stage is not a GPU stage, so Blender renders take `.zwork/gpu.lock` themselves (`lock=`).
- Output is ours (Blender is GPL; renders are not covered). Models only from Poly Haven (CC0), photos only
  through `visuals/assets.py` (licence-checked), icons only from the allowed Iconify sets.
- Fonts: Blender's built-in font (DejaVu-based, free). A new font needs a licence check (`licence-check` skill).
- Keep render time in mind: EEVEE at 720x720 is about 0.4 s/frame for 2d, more for 3d with many samples.
  `normalize()` caps a shot at 15 s.
