"""Blender side of the step: build a model, measure it, and render it.

Runs in Python with the ``sand3d`` package (which brings Blender's ``bpy``).
One Blender unit is one millimetre in a Sand3D scene.

A model program (``examples/<object>/model.py``) must define:

* ``build(D, explode=0.0)`` -> the Sand3D assembly, built from ``D`` (a ``Dims``);
  ``explode`` 0..1 pulls the parts apart along their ``explode_<part>`` joints
* ``EXPLODE``  dict part -> travel in mm (one prismatic joint per part)
* ``LABELS``   dict part -> plain-language name for on-screen labels
* ``VIEWS``    dict view name -> camera spec (see ``camera_for``)
* ``COSMETIC`` dict name -> value for tiny unsourced sizes (fillets, wire thickness)
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import bpy  # noqa: F401  (import order: sand3d sets up bpy)
import sand3d as s3d
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

from .dims import Dims


# ---------------------------------------------------------------- loading
def load_model(model_dir: str | Path):
    model_dir = Path(model_dir).resolve()
    path = model_dir / "model.py"
    spec = importlib.util.spec_from_file_location(f"vc3d_model_{model_dir.name}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    for need in ("build", "EXPLODE", "LABELS", "VIEWS"):
        if not hasattr(mod, need):
            raise AttributeError(f"{path} must define {need}")
    return mod


def build(model_dir: str | Path, explode: float = 0.0):
    """Fresh scene, then the model. Returns (module, dims, root, seconds)."""
    mod = load_model(model_dir)
    D = Dims.for_model(Path(model_dir) / "model.py")
    s3d.empty_scene()
    t0 = time.time()
    root = mod.build(D, explode=explode)
    bpy.context.view_layer.update()  # poses move objects: refresh before measuring
    return mod, D, root, time.time() - t0


def root_obj(handle):
    """The Blender object at the top of a model (an assembly's ``root``)."""
    return getattr(handle, "root", handle)


def meshes():
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("vc3d_")]


def part_of(o, root_name: str) -> str:
    """The top-level part an object belongs to (its ancestor right under the root)."""
    while o.parent is not None and o.parent.name != root_name:
        o = o.parent
    return o.name


def part_meshes(root_name: str) -> dict[str, list]:
    parts: dict[str, list] = {}
    for o in meshes():
        parts.setdefault(part_of(o, root_name), []).append(o)
    return parts


def world_verts(objs):
    for o in objs:
        m = o.matrix_world
        for v in o.data.vertices:
            yield m @ v.co


def bbox(objs):
    pts = list(world_verts(objs))
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


# --------------------------------------------------------------- measuring
def measure(check: dict, root_name: str) -> float | None:
    """Measure the model the way a fact's ``check`` says. Returns mm."""
    kind = check.get("type", "none")
    if kind == "none":
        return None
    of = check.get("of", "*")
    if of == "*":
        objs = meshes()
    else:
        found = part_meshes(root_name)
        objs = []
        for name in ([of] if isinstance(of, str) else of):  # one part, or a list measured together
            if not found.get(name):
                raise KeyError(f"check refers to unknown part '{name}'")
            objs += found[name]
    if kind == "extent":
        lo, hi = bbox(objs)
        return float(hi["xyz".index(check.get("axis", "z"))] - lo["xyz".index(check.get("axis", "z"))])
    if kind == "width":
        lo, hi = bbox(objs)
        return float(max(hi.x - lo.x, hi.y - lo.y))
    if kind == "width_at":
        z0, z1 = check["z"]
        ax = check.get("center", [0, 0])
        r = 0.0
        for p in world_verts(objs):
            if z0 <= p.z <= z1:
                r = max(r, math.hypot(p.x - ax[0], p.y - ax[1]))
        return 2 * r
    raise ValueError(f"unknown check type {kind}")


# --------------------------------------------------------------- rendering
def _area_light(scene, name, centre, unit, loc, energy, size_frac, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = energy, unit * size_frac, color
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.location = centre + Vector(loc) * unit
    ob.rotation_euler = (centre - ob.location).to_track_quat("-Z", "Y").to_euler()


def orient(root, view: dict):
    """Turn the whole model for a view (e.g. rear views of a speaker)."""
    rot = view.get("rotate_deg")
    if rot:
        root.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
        bpy.context.view_layer.update()


def camera_for(view: dict, lo: Vector, hi: Vector, res: tuple[int, int], pts=None):
    """Camera from a view spec: ``dir`` (from the model's centre toward the camera),
    ``lens`` mm (default 85), ``ortho`` (bool), ``fill`` (margin factor),
    ``frame`` ("all" or [z0, z1] to frame part of the height)."""
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("vc3d_cam")
    cam = bpy.data.objects.new("vc3d_cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    if view.get("frame") not in (None, "all"):
        z0, z1 = view["frame"]
        lo, hi = Vector((lo.x, lo.y, max(lo.z, z0))), Vector((hi.x, hi.y, min(hi.z, z1)))
    centre, size = (lo + hi) / 2, hi - lo
    d = Vector(view.get("dir", (0.55, -1.0, 0.42))).normalized()
    fill = view.get("fill", 1.15)
    aspect = res[0] / res[1]
    unit = max(size)
    cam_data.clip_start, cam_data.clip_end = unit * 0.01, unit * 100
    # Fit the box as the camera sees it: width along the camera's x, height along its y.
    up = Vector((0, 0, 1)) if abs(d.z) < 0.99 else Vector((0, 1, 0))
    right = d.cross(up).normalized() * -1
    upv = right.cross(d).normalized() * -1
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    if pts and not view.get("ortho"):
        # Frame the real shape, not its box (a round object is much narrower than its box seen at 45 degrees).
        z0, z1 = lo.z, hi.z
        corners = [p for p in pts if z0 - 1e-6 <= p.z <= z1 + 1e-6] or corners
        xs = [(c - centre).dot(right) for c in corners]
        ys = [(c - centre).dot(upv) for c in corners]
        shift = right * (max(xs) + min(xs)) / 2 + upv * (max(ys) + min(ys)) / 2
        centre = centre + shift
    w = max(abs((c - centre).dot(right)) for c in corners) * 2
    h = max(abs((c - centre).dot(upv)) for c in corners) * 2
    depth = max(abs((c - centre).dot(d)) for c in corners) * 2
    if view.get("ortho"):
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = max(w, h * aspect) * fill if aspect >= 1 else max(w / aspect, h) * fill
        cam.location = centre + d * unit * 4
    else:
        cam_data.lens = view.get("lens", 85)
        cam_data.sensor_fit = "HORIZONTAL"
        half_h = math.atan(cam_data.sensor_width / (2 * cam_data.lens))
        half_v = math.atan(math.tan(half_h) / aspect)
        dist = max(w / 2 / math.tan(half_h), h / 2 / math.tan(half_v)) * fill + depth / 2
        cam.location = centre + d * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam


def studio(view: dict, lo: Vector, hi: Vector, res: tuple[int, int], samples: int,
           floor: bool = True):
    """Cycles settings, background, four area lights and an optional floor, sized to the
    box lo..hi. Shared by still renders and animations."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    world = scene.world or bpy.data.worlds.new("vc3d_world")
    scene.world = world
    world.use_nodes = True
    # The camera sees the view's background colour, but the model is lit by a dim neutral
    # world, so a light background (to match a studio photo) does not wash the model out.
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs[0].default_value = tuple(view.get("background", (0.018, 0.021, 0.028))) + (1,)
    lit = nt.nodes.new("ShaderNodeBackground")
    lit.inputs[0].default_value = tuple(view.get("world_light", (0.018, 0.021, 0.028))) + (1,)
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(lit.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.get("World Output").inputs[0])
    centre, unit = (lo + hi) / 2, max(hi - lo)
    k = (unit / 0.16) ** 2 / 60  # light power grows with the scene size squared (1 unit = 1 mm)
    _area_light(scene, "vc3d_key", centre, unit, (-0.9, -1.2, 0.9), 120 * k, 0.9, (1.0, 0.96, 0.9))
    _area_light(scene, "vc3d_fill", centre, unit, (1.3, -0.6, 0.2), 35 * k, 1.2, (0.85, 0.9, 1.0))
    _area_light(scene, "vc3d_rim", centre, unit, (0.4, 1.4, 1.1), 160 * k, 0.6, (0.75, 0.85, 1.0))
    _area_light(scene, "vc3d_rim2", centre, unit, (-1.2, 1.0, 0.1), 70 * k, 0.6, (1.0, 0.85, 0.7))
    if floor and view.get("floor", True):
        bpy.ops.mesh.primitive_plane_add(size=unit * 30, location=(centre.x, centre.y, lo.z))
        fl = bpy.context.active_object
        fl.name = "vc3d_floor"
        mat = bpy.data.materials.new("vc3d_floor")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = tuple(view.get("floor_color", (0.03, 0.035, 0.045))) + (1,)
        bsdf.inputs["Roughness"].default_value = 0.35
        fl.data.materials.append(mat)
    return scene


def render(model_dir, view_name: str, out_png: str | Path, samples: int = 64,
           res: tuple[int, int] | None = None, explode: float | None = None,
           cutaway: bool = False, floor: bool = True) -> dict:
    """Cycles render of one view. Also writes ``<out>_anchors.json`` (label anchors)."""
    mod = load_model(model_dir)
    view = dict(mod.VIEWS[view_name])
    explode = view.get("explode", 0.0) if explode is None else explode
    _, D, handle, build_s = build(model_dir, explode=explode)
    root = root_obj(handle)
    orient(root, view)
    objs = meshes()
    if cutaway or view.get("cutaway"):
        plane = s3d.Frame(origin=(0, 0.013, 0), normal=(0.0017, 1, 0))  # see kb/sand3d-gotchas.md
        keep = set(view.get("cutaway_keep", []))
        for o in list(objs):
            if part_of(o, root.name) in keep or o.name.split(".")[0] in keep:
                continue
            # A part wholly on one side is kept or removed whole; only parts the plane crosses are cut.
            n, p0 = Vector((0.0017, 1, 0)).normalized(), Vector((0, 0.013, 0))
            side = [(v - p0).dot(n) for v in world_verts([o])]
            if min(side) >= 0:
                continue
            if max(side) <= 0:
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            s3d.split(o, plane, keep="above")
        bpy.context.view_layer.update()
        objs = meshes()
    lo, hi = bbox(objs)
    res = tuple(view.get("res", res or (1600, 1600)))
    scene = studio(view, lo, hi, res, samples, floor)
    sample = list(world_verts(objs))
    sample = sample[::max(1, len(sample) // 20000)]
    cam = camera_for(view, lo, hi, res, pts=sample)
    scene.render.filepath = str(out_png)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    boxes: dict[str, list] = {}
    for o in objs:
        for c in o.bound_box:
            p = world_to_camera_view(scene, cam, o.matrix_world @ Vector(c))
            boxes.setdefault(part_of(o, root.name), []).append((p.x, 1 - p.y))
    anchors = {k: {"label": mod.LABELS.get(k, k),
                   "left": min(x for x, _ in v), "right": max(x for x, _ in v),
                   "top": min(y for _, y in v), "bottom": max(y for _, y in v),
                   "y": (min(y for _, y in v) + max(y for _, y in v)) / 2} for k, v in boxes.items()}
    for k, pt in _visible_points(scene, cam, objs, root.name).items():
        if k in anchors:
            anchors[k].update(pt)
    anchors_path = Path(str(out_png)).with_name(Path(str(out_png)).stem + "_anchors.json")
    anchors_path.write_text(json.dumps(anchors, indent=1))
    return {"view": view_name, "png": str(out_png), "anchors": str(anchors_path),
            "build_s": round(build_s, 2), "render_s": round(time.time() - t0, 1)}


def render_silhouette(model_dir, view_name: str, out_png: str | Path, px_per_mm: float = 5.0) -> dict:
    """Black-on-white orthographic silhouette at a known scale, to compare with a photo.

    The view must look along a horizontal direction (a side elevation).
    """
    mod = load_model(model_dir)
    view = dict(mod.VIEWS[view_name])
    _, D, handle, _ = build(model_dir, explode=0.0)
    root = root_obj(handle)
    orient(root, view)
    objs = meshes()
    lo, hi = bbox(objs)
    d = Vector(view.get("dir", (0, -1, 0))).normalized()
    right = d.cross(Vector((0, 0, 1))).normalized() * -1
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    centre = (lo + hi) / 2
    w = max(abs((c - centre).dot(right)) for c in corners) * 2 * 1.1
    h = (hi.z - lo.z) * 1.1
    res = (int(math.ceil(w * px_per_mm)), int(math.ceil(h * px_per_mm)))
    # Project every triangle onto the view plane and fill it: an exact orthographic
    # silhouette with no render engine (works headless, no GPU needed).
    from PIL import Image, ImageDraw
    upv = right.cross(d).normalized() * -1
    img = Image.new("L", res, 255)
    draw = ImageDraw.Draw(img)
    cx, cy = res[0] / 2, res[1] / 2
    for o in objs:
        m = o.matrix_world
        pts = [m @ v.co for v in o.data.vertices]
        proj = [(cx + (p - centre).dot(right) * px_per_mm, cy - (p - centre).dot(upv) * px_per_mm) for p in pts]
        for poly in o.data.polygons:
            draw.polygon([proj[i] for i in poly.vertices], fill=0)
    img.save(str(out_png))
    return {"png": str(out_png), "mm_per_px": 1 / px_per_mm, "height_mm": float(hi.z - lo.z)}


def export(model_dir, out_dir: str | Path, name: str) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _, _, root, _ = build(model_dir, explode=0.0)
    s3d.export(root, str(out_dir / f"{name}.glb"), trace=True)
    s3d.export(root, str(out_dir / f"{name}.usda"))
    _, _, root, _ = build(model_dir, explode=1.0)
    s3d.export(root, str(out_dir / f"{name}_exploded.glb"))
    return {"glb": str(out_dir / f"{name}.glb"), "usda": str(out_dir / f"{name}.usda"),
            "exploded_glb": str(out_dir / f"{name}_exploded.glb")}


def _visible_points(scene, cam, objs, root_name, per_part=400):
    """For each part, a point on it that the camera can see (ray-cast), near the middle of
    what is visible. Label leader lines point there, so they never point at empty space."""
    deps = bpy.context.evaluated_depsgraph_get()
    fwd = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    ortho = cam.data.type == "ORTHO"
    by_part: dict[str, list] = {}
    for o in objs:
        by_part.setdefault(part_of(o, root_name), []).append(o)
    out = {}
    for part, group in by_part.items():
        verts = [o.matrix_world @ v.co for o in group for v in o.data.vertices]
        if not verts:
            continue
        stride = max(1, len(verts) // per_part)
        seen = []
        for w in verts[::stride]:
            p = world_to_camera_view(scene, cam, w)
            if not (0.02 < p.x < 0.98 and 0.02 < p.y < 0.98 and p.z > 0):
                continue
            if ortho:
                origin, direction = w - fwd * 10000, fwd
            else:
                origin = cam.matrix_world.translation
                direction = (w - origin).normalized()
            hit, loc, _n, _i, ob, _m = scene.ray_cast(deps, origin, direction)
            ok = hit and (loc - w).length < 0.5 and part_of(ob, root_name) == part
            seen.append((p.x, 1 - p.y, ok))
        vis = [(x, y) for x, y, ok in seen if ok] or [(x, y) for x, y, _ in seen]
        if not vis:
            continue
        cx, cy = sum(x for x, _ in vis) / len(vis), sum(y for _, y in vis) / len(vis)
        px, py = min(vis, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
        out[part] = {"px": px, "py": py, "visible": any(ok for *_, ok in seen)}
    return out
