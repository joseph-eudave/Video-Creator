"""Runs INSIDE Blender (bpy): a short turntable of one object, rendered as a transparent PNG sequence.

    blender -b --factory-startup --python-exit-code 1 -P blender_turntable.py -- --spec spec.json --out <dir>

spec: {"shape": "coin"|"block"|null, "icon_svg": path|null, "model": path to .gltf/.glb|null,
       "frames": 96, "fps": 24, "size": 720, "colour": [r,g,b] (0-1), "samples": 32}
EEVEE only (the 8 GB card). Written for Blender 4.2-5.x; built from nothing, so no .blend file is needed.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def material(name, rgb, metallic=0.0, rough=0.4, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emit and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def import_svg(path):
    """The icon as a flat extruded curve; [] when SVG import isn't available in this Blender."""
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_curve.svg(filepath=str(path))
    except Exception as e:                                  # noqa: BLE001
        print(f"[turntable] svg import failed: {e}")
        return []
    objs = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]
    for o in objs:
        o.data.extrude = 0.0006
        o.data.dimensions = "2D"
        o.data.fill_mode = "BOTH"
    return objs


def fit_flat(objs, size, depth_y):
    """Group the imported curves, centre them, scale to `size` wide and stand them up facing -Y at depth_y."""
    if not objs:
        return None
    root = bpy.data.objects.new("icon", None)
    bpy.context.scene.collection.objects.link(root)
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    centre, span = (lo + hi) / 2, max(hi.x - lo.x, hi.y - lo.y, 1e-6)
    k = size / span
    for o in objs:
        o.location -= centre
        o.parent = root
        o.data.extrude = 0.025 / k                       # a fixed relief in scene units, whatever the SVG's scale
    root.scale = (k,) * 3
    root.rotation_euler = (math.radians(90), 0, 0)          # SVG lies in XY: stand it up to face the camera (-Y)
    root.location = (0, depth_y, 0)
    return root


def build(spec):
    shape = spec.get("shape")
    rgb = tuple(spec.get("colour") or (1.0, 0.62, 0.11))
    pivot = bpy.data.objects.new("pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    if spec.get("model"):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=spec["model"])
        objs = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in objs if o.type == "MESH"]
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for o in meshes:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
        span = max((hi - lo).x, (hi - lo).y, (hi - lo).z, 1e-6)
        for o in objs:
            if o.parent is None:
                o.parent = pivot
        pivot.scale = (2.6 / span,) * 3
        pivot.location = -((lo + hi) / 2) * (2.6 / span)
        holder = bpy.data.objects.new("holder", None)
        bpy.context.scene.collection.objects.link(holder)
        pivot.parent = holder
        return holder
    if shape == "block":
        bpy.ops.mesh.primitive_cube_add(size=1.7)
        body = bpy.context.active_object
        bev = body.modifiers.new("bevel", "BEVEL")
        bev.width, bev.segments = 0.08, 4
        body.data.materials.append(material("block", (0.12, 0.22, 0.42), 0.2, 0.35))
        face_y, icon_size = -0.86, 1.15
    else:                                                    # coin
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.2, depth=0.18, rotation=(math.radians(90), 0, 0))
        body = bpy.context.active_object
        bev = body.modifiers.new("bevel", "BEVEL")
        bev.width, bev.segments = 0.03, 3
        bpy.ops.object.shade_smooth()
        body.data.materials.append(material("coin", rgb, 1.0, 0.28))
        face_y, icon_size = -0.095, 1.45
    body.parent = pivot
    icon = fit_flat(import_svg(spec["icon_svg"]), icon_size, face_y - 0.002) if spec.get("icon_svg") else None
    if icon:
        col = (0.98, 0.95, 0.88) if shape == "block" else tuple(c * 0.55 for c in rgb)
        mat = material("icon", col, 0.9 if shape != "block" else 0.0, 0.3)
        for o in icon.children:
            o.data.materials.clear()
            o.data.materials.append(mat)
        icon.parent = pivot
        back = fit_flat(import_svg(spec["icon_svg"]), icon_size, -face_y + 0.002)
        if back:                                             # the same mark on the back, so a full turn reads
            back.rotation_euler.z = math.radians(180)
            for o in back.children:
                o.data.materials.clear()
                o.data.materials.append(mat)
            back.parent = pivot
    return pivot


def scene(spec, out):
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    try:
        sc.eevee.taa_render_samples = int(spec.get("samples", 32))
    except AttributeError:
        pass
    size = int(spec.get("size", 720))
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.fps = int(spec.get("fps", 24))
    n = int(spec.get("frames", 96))
    sc.frame_start, sc.frame_end = 1, n
    sc.render.filepath = str(Path(out) / "f_")
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.05, 0.07, 0.12, 1)
    bg.inputs["Strength"].default_value = 0.8
    hdri = spec.get("hdri")
    if hdri and Path(hdri).exists():                     # Poly Haven studio HDRI: reflections and soft fill light
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri, check_existing=True)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    light_k = 0.5 if hdri else 1.0
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (0, -6.4, 0.8)
    cam.rotation_euler = (math.radians(83), 0, 0)
    sc.camera = cam
    for loc, energy, sz in (((-3, -4, 4), 900, 4), ((4, -2, 1), 400, 3), ((0, 4, 3), 600, 3)):
        ld = bpy.data.lights.new("l", "AREA")
        ld.energy, ld.size = energy * light_k, sz
        lo = bpy.data.objects.new("l", ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    obj = build(spec)
    obj.rotation_euler = (0, 0, 0)
    obj.keyframe_insert("rotation_euler", index=2, frame=1)
    obj.rotation_euler.z = math.radians(360)
    obj.keyframe_insert("rotation_euler", index=2, frame=n + 1)
    for fc in (obj.animation_data.action.fcurves if hasattr(obj.animation_data.action, "fcurves") else []):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    try:                                                     # Blender 5 layered actions: set linear via the channelbag
        for layer in obj.animation_data.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
    except AttributeError:
        pass
    bpy.ops.render.render(animation=True)


def main():
    a = args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    scene(spec, a.out)
    print("[turntable] done", flush=True)


main()
