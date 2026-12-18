# Sand3D gotchas (sand3d 1.7.0, Blender bpy 5.2)

- Units: 1 Blender unit = 1 mm in the model. Export scales to metres for GLB/USDA.
- `s3d.assembly(...)` returns a Handle: use `handle.root` for the Blender object; it has no `.name`.
- `revolve(name, profile)`: profile points are (radius, height), turned about Z. A closed
  outline (outer line, then inner line reversed) gives a hollow part with real thickness.
  `revolve(..., angle=a)` gives a wedge from +X counter-clockwise; good as a cutting tool
  for windows (`s3d.cut(ob, *wedges)`).
- `s3d.at(ob, x, y, z, rx, ry, rz)` places a part; `on=s3d.ring(n, r)` copies onto a circle.
- `s3d.hole(ob, d, on=points_or_frames, depth=...)`: drills along -normal of each frame.
  For a radial hole, use `s3d.local(ob, x, y, z, ry=90, rz=angle)` placed OUTSIDE the wall
  and a depth that reaches through it.
- `s3d.facets(n)` sets roundness; use 96-128 for hero parts, `with s3d.facets(5):` for
  thin wires (a grille has thousands).
- After `s3d.pose(...)` (explode), Blender needs `view_layer.update()` before you
  measure; `vc3d.blend` does this for you.
- `bbox(ob, which)` in Sand3D returns a Frame, not numbers; use `vc3d.blend.bbox` to measure.
- Cutaway: `vc3d` splits every part at a plane just off the centre (y = 0.013, slightly
  tilted) so faces on the axis do not flicker. List parts to keep whole in `cutaway_keep`.
- Headless renders: Workbench needs libEGL and fails on servers; `vc3d` uses Cycles for
  pictures and a projected-polygon silhouette for photo checks.
- Lighting: area-light power scales with the square of the object size (done in
  `vc3d.blend.render`). The world colour is what the camera sees; models are lit by a dim
  neutral world, so a white background does not wash dark parts out.
- Materials used in the examples: painted_metal, plastic, brass, steel, brushed_steel,
  copper, rubber, foam, glossy_plastic (with `color=` and `roughness=`).
- Each part must be a `s3d.group(<part name>, ...)` whose name matches the sheet's parts,
  or verify reports it missing.
