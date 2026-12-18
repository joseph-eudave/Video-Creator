# Blender 5.x API notes, checked on this PC (Blender 5.3.1, headless)

Each line here was run, not copied from docs. Broader reference: `upstream-terminalskills/`.

## Run
- `blender -b --factory-startup --python-exit-code 1 -P script.py -- --spec x.json --out <abs dir>`.
  Relative output paths land somewhere surprising (`C:\bl\out` once); always pass absolute paths.
- Read your own args after `--`: `sys.argv[sys.argv.index("--") + 1:]`.

## Render settings
- `scene.render.engine = "BLENDER_EEVEE"` (5.0 renamed it back from `BLENDER_EEVEE_NEXT`).
- `image_settings.media_type = "IMAGE"` must be set before `file_format = "PNG"` (new in 5.0); `color_mode = "RGBA"`
  with `render.film_transparent = True` gives a clean alpha.
- `scene.view_settings.view_transform = "Standard"` for flat colours that must match a hex value. AgX (the
  default) desaturates bright channel colours. Hex is sRGB: convert to linear for node colour sockets.
- `scene.eevee.taa_render_samples`: 8 is enough for flat 2D, 16-24 for 3D. `use_raytracing = True` only for glass.
- `bpy.ops.render.render(animation=True)` writes `render.filepath` + frame number (`f_` -> `f_0001.png`).
- `world.use_nodes` is a no-op in 5.x (nodes are always on).

## Keyframes (layered Actions)
- `obj.keyframe_insert("location", frame=f)` still works and creates the Action, slot and channelbag.
- `action.fcurves` is gone (5.0). F-Curves:
  `anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves` (`from bpy_extras import anim_utils`).
- Keyframes on materials go on the node tree ID: `mat.node_tree.keyframe_insert('nodes["alpha"].outputs[0].default_value', frame=f)`.
- Modifier properties: `obj.keyframe_insert('modifiers["draw"].percentage_factor', frame=f)`.
- Interpolations: CONSTANT LINEAR BEZIER SINE QUAD CUBIC QUART QUINT EXPO CIRC BACK BOUNCE ELASTIC; easing AUTO
  EASE_IN EASE_OUT EASE_IN_OUT. Set them per keyframe point after inserting.
- Loops: `fc.modifiers.new("CYCLES")`, `mode_after = "REPEAT"` (or `"REPEAT_OFFSET"` for a spin that keeps going).
- Hide until a frame: key `hide_render` True at 1 and False at the start frame, interpolation CONSTANT. It does
  not hide children: key every object in `obj.children_recursive` too.

## Grease Pencil v3
- `gp = bpy.data.grease_pencils.new(name)` (5.0: this is v3; `grease_pencils_v3` was the 4.3-4.5 name).
- `layer = gp.layers.new("ink")`; `drawing = layer.frames.new(1).drawing` (a frame at 1 lasts the whole shot).
- `drawing.add_strokes([n_points, ...])`, then `drawing.strokes[i].points[j].position / .radius / .opacity`.
  Re-fetch `drawing.strokes[i]` after adding strokes; old slices go stale (can crash).
- **`stroke.start_cap = "ROUND"` raises TypeError in 5.3** (the attribute is an int; 0 = round, the default).
- **`layer.use_lights` is True by default**: with no lights in the scene the strokes render almost black. Set False.
- Material: `m = bpy.data.materials.new(...)`, `bpy.data.materials.create_gpencil_data(m)`,
  `m.grease_pencil.color = linear rgba`, `show_fill = False`; `gp.materials.append(m)`.
- Draw-on: modifier type `"GREASE_PENCIL_BUILD"`, `mode = "SEQUENTIAL"`, `transition = "GROW"`,
  `time_mode = "PERCENTAGE"`, key `percentage_factor` 0 -> 1. Strokes grow in order (shaft, then arrow head).
- Point radius is in world units (0.1 = 1 % of a 10-unit-wide frame).

## Curves and text
- Draw-on curve: `curve.bevel_depth = radius`, `use_fill_caps = True`, `bevel_factor_mapping_end = "SPLINE"`,
  key `curve.bevel_factor_end` 0 -> 1 on the curve data (not the object).
- Text: `bpy.data.curves.new(name, "FONT")`, `body`, `align_x = align_y = "CENTER"`, `size`; 3D: `extrude`,
  `bevel_depth`. Uses Blender's built-in font unless `curve.font = bpy.data.fonts.load(path)`.

## Meshes, materials, models
- `mesh.from_pydata(verts, [], faces)` for flat shapes; a ring is quads between an outer and an inner loop.
- `bpy.ops.mesh.primitive_*_add` work in background mode with factory startup; `shade_smooth()` acts on the
  selection (the new primitive).
- Material surface mixing with Transparent needs `mat.surface_render_method = "BLENDED"` for smooth fades.
- Toon: Geometry Normal -> Vector Math DOT with a fixed key direction -> Color Ramp (CONSTANT) -> Emission.
  The textbook Diffuse -> Shader to RGB version picks up soft area-light shadows and comes out grainy at 16
  samples; the normal-based one is clean, needs no lights and renders faster.
- Inverted-hull ink outlines work but are invisible on our dark stage (#0F1726), so the engine doesn't add them.
- `Material.use_nodes` / `World.use_nodes` are deprecated no-ops in 5.x: new materials and worlds already have
  node trees (`world.node_tree.nodes["Background"]`).
- glTF: `bpy.ops.import_scene.gltf(filepath=...)`; glTF is Y-up, so with a +Z camera rotate the root 90 degrees on X.
- SVG: `bpy.ops.import_curve.svg` imports tiny curves; scale them up and divide any extrude by the scale.
  For icons in scenes we use the rasterised PNG on a plane instead (exact colours, no import quirks).
