"""Runs inside Blender (5.x): builds and renders one scene from a render spec made by engines/blender_spec.py.

blender -b --factory-startup --python-exit-code 1 -P blender_scene.py -- --spec spec.json --out <dir>
Writes <dir>/f_0001.png ... (RGBA, transparent background), one per frame.

Conventions (see .claude/skills/blender-animation/references/blender-5-api.md for the API notes):
- The screen is the XY plane, +Y up; the camera looks down -Z from +Z. Depth is -Z (2.5d layers, 3d bodies).
- Colours are sRGB hex in the spec, converted to linear for nodes; the view transform is "Standard" so a flat
  emission colour comes out exactly as written (AgX/Filmic would wash the channel colours out).
- Every item is hidden (hide_render keyed CONSTANT) until its start frame, then enters with a preset; fades go
  through a per-item "alpha" Value node mixed with a Transparent BSDF (EEVEE "BLENDED" render method).
- Keyframes: obj.keyframe_insert(...) then the F-Curves are found through the 5.x channelbag API
  (bpy_extras.anim_utils.action_get_channelbag_for_slot); Action.fcurves no longer exists.
"""

import json
import math
import re
import sys
from pathlib import Path

import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Vector

COLOUR_OF = {"push": "#FF9F1C", "pull": "#6AA9FF"}          # an air pulse's label: high, low pressure
PLAY_MM = 9.0                                              # a playing cone's travel (models are in millimetres)


sys.path.insert(0, str(Path(__file__).parent))             # air.py, next to this file


# ------------------------------------------------------------------ helpers
def lin(hexc: str, a: float = 1.0):
    h = hexc.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


def shade(hexc: str, k: float) -> str:
    """k < 1 darker, k > 1 lighter (towards white)."""
    h = hexc.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = [c * k if k <= 1 else c + (255 - c) * (k - 1) for c in rgb]
    return "#" + "".join(f"{max(0, min(255, int(c))):02X}" for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    ca = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []


def ease(idb, path: str, interp: str = "BEZIER", easing: str = "AUTO", frames=None, cycles: str | None = None):
    """Set interpolation/easing on the keys of idb's F-Curves for data_path (optionally only at those frames)."""
    for fc in fcurves_of(idb):
        if fc.data_path != path:
            continue
        for kp in fc.keyframe_points:
            if frames is None or int(round(kp.co[0])) in frames:
                kp.interpolation = interp
                kp.easing = easing
        if cycles and not any(m.type == "CYCLES" for m in fc.modifiers):
            m = fc.modifiers.new("CYCLES")
            m.mode_after = cycles
            m.mode_before = "NONE"


def key(idb, path: str, pairs, interp="BEZIER", easing="AUTO", index=-1, cycles=None):
    """pairs: [(frame, value)]; value is set on idb.<path> (tuple for vectors) then keyed."""
    frames = set()
    for f, v in pairs:
        target, attr = idb, path
        if "." in path and not path.startswith(("modifiers[", "nodes[")):
            *parts, attr = path.split(".")
            for p in parts:
                target = getattr(target, p)
        if path.startswith(("modifiers[", "nodes[")):
            target = idb.path_resolve(path.rsplit(".", 1)[0])
            attr = path.rsplit(".", 1)[1]
        if index >= 0:
            getattr(target, attr)[index] = v
        else:
            setattr(target, attr, v)
        idb.keyframe_insert(path, index=index, frame=f)
        frames.add(int(f))
    ease(idb, path, interp, easing, frames, cycles)


# ------------------------------------------------------------------ materials
BLEND = "BLENDED"                                    # 3d: DITHERED (blended breaks depth sorting of solids)


def mat_alpha(m):
    """Mix the material's surface with Transparent through a keyable "alpha" Value node."""
    nt = m.node_tree
    out = nt.nodes.get("Material Output")
    surf = out.inputs["Surface"].links[0].from_socket
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    val = nt.nodes.new("ShaderNodeValue")
    val.name = val.label = "alpha"
    val.outputs[0].default_value = 1.0
    nt.links.new(val.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(surf, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = BLEND
    return m


def material(hexc: str, finish: str, name: str, image: str | None = None):
    m = bpy.data.materials.new(name)                 # 5.x: materials always have nodes (use_nodes is deprecated)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes.get("Material Output")
    if image:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image, check_existing=True)
        tex.extension = "CLIP"
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    elif finish == "flat":
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = lin(hexc)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    elif finish == "toon":
        # cel bands from the surface normal against a fixed key direction: no shadow sampling, so no grain
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = Vector((-0.45, 0.55, 0.70)).normalized()
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.interpolation = "CONSTANT"
        cr.elements[0].position, cr.elements[0].color = 0.0, lin(shade(hexc, 0.55))
        cr.elements[1].position, cr.elements[1].color = 0.25, lin(hexc)
        hi = cr.elements.new(0.85)
        hi.color = lin(shade(hexc, 1.3))
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        nt.links.new(dot.outputs["Value"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    else:
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = lin(hexc)
        p.inputs["Roughness"].default_value = {"soft": 0.55, "metal": 0.22, "glass": 0.04}.get(finish, 0.5)
        if finish == "metal":
            p.inputs["Metallic"].default_value = 1.0
        if finish == "glass":
            p.inputs["Transmission Weight"].default_value = 1.0
            p.inputs["IOR"].default_value = 1.45
        nt.links.new(p.outputs[0], out.inputs["Surface"])
    return mat_alpha(m)


def alpha_node(ob):
    for m in getattr(ob.data, "materials", []) or []:
        if m and m.node_tree and m.node_tree.nodes.get("alpha"):
            yield m.node_tree


# ------------------------------------------------------------------ geometry
def poly_points(shape: str, r: float):
    n = {"circle": 72, "triangle": 3, "hexagon": 6, "square": 4}.get(shape)
    if shape == "star":
        return [((r if i % 2 == 0 else r * 0.45) * math.cos(math.pi / 2 + i * math.pi / 5),
                 (r if i % 2 == 0 else r * 0.45) * math.sin(math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    if shape in ("rounded", "pill"):
        w, h = (r, r) if shape == "rounded" else (r, r * 0.42)   # a pill is "size" wide
        cr = min(w, h) * (0.28 if shape == "rounded" else 1.0)
        pts = []
        for cx, cy, a0 in ((w - cr, h - cr, 0), (-w + cr, h - cr, 90), (-w + cr, -h + cr, 180), (w - cr, -h + cr, 270)):
            for k in range(13):
                a = math.radians(a0 + 90 * k / 12)
                pts.append((cx + cr * math.cos(a), cy + cr * math.sin(a)))
        return pts
    off = math.pi / 2 if shape == "triangle" else (math.pi / 4 if shape == "square" else 0)
    rr = r * (1.25 if shape == "square" else 1.15 if shape == "triangle" else 1)
    return [(rr * math.cos(off + 2 * math.pi * i / n), rr * math.sin(off + 2 * math.pi * i / n)) for i in range(n)]


def flat_mesh(name, pts, hole=None):
    """One n-gon face (or a ring: outer loop with a hole) in the XY plane."""
    me = bpy.data.meshes.new(name)
    if hole:
        verts = [(x, y, 0) for x, y in pts] + [(x, y, 0) for x, y in hole]
        n = len(pts)
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    else:
        verts, faces = [(x, y, 0) for x, y in pts], [tuple(range(len(pts)))]
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def make_shape(it, r, style):
    shape = it["shape"]
    solid = style == "3d"
    if solid and shape in ("sphere", "cube", "cylinder", "cone", "torus", "coin", "block"):
        add = bpy.ops.mesh
        if shape == "sphere":
            add.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32)
        elif shape in ("cube", "block"):
            add.primitive_cube_add(size=r * 1.5)
            if shape == "block":
                bpy.context.object.scale = (1.25, 0.8, 0.8)
        elif shape == "cylinder":
            add.primitive_cylinder_add(radius=r * 0.8, depth=r * 1.6, vertices=96)
            bpy.context.object.rotation_euler.x = math.radians(70)
        elif shape == "cone":
            add.primitive_cone_add(radius1=r * 0.9, depth=r * 1.8, vertices=96)
            bpy.context.object.rotation_euler.x = math.radians(-80)
        elif shape == "torus":
            add.primitive_torus_add(major_radius=r * 0.75, minor_radius=r * 0.28, major_segments=96, minor_segments=32)
            bpy.context.object.rotation_euler.x = math.radians(60)
        else:                                        # coin: faces the camera
            add.primitive_cylinder_add(radius=r, depth=r * 0.16, vertices=128)
        ob = bpy.context.object
        ob.name = f"item_{shape}"
        if shape in ("cube", "block", "coin", "cylinder"):
            bev = ob.modifiers.new("bevel", "BEVEL")
            bev.width = r * (0.05 if shape != "coin" else 0.04)
            bev.segments = 4
            bev.limit_method = "ANGLE"
        bpy.ops.object.shade_smooth()
        if shape == "coin":                          # a raised rim ring on the face
            bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.8, minor_radius=r * 0.035, major_segments=128,
                                             minor_segments=16, location=(0, 0, r * 0.08))
            rim = bpy.context.object
            bpy.ops.object.shade_smooth()
            rim.parent = ob
        return ob
    # flat (2d / 2.5d), or a 2D outline extruded for 3d
    base = {"sphere": "circle", "cube": "rounded", "block": "rounded", "cylinder": "pill", "cone": "triangle",
            "torus": "ring", "coin": "circle"}.get(shape, shape)
    if base == "ring":
        outer = poly_points("circle", r)
        me = flat_mesh("ring", outer, [(x * 0.62, y * 0.62) for x, y in outer])
    else:
        me = flat_mesh(base, poly_points(base, r))
    ob = link(bpy.data.objects.new(f"item_{base}", me))
    if solid:
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = r * 0.35
        sol.offset = 0
        bev = ob.modifiers.new("bevel", "BEVEL")
        bev.width = r * 0.06
        bev.segments = 3
        bev.limit_method = "ANGLE"
    if shape == "coin" and not solid:                # 2D coin: inner ring
        inner = [(x * 0.78, y * 0.78) for x, y in poly_points("circle", r)]
        ring = link(bpy.data.objects.new("coin_ring", flat_mesh("coin_ring", inner, [(x * 0.9, y * 0.9) for x, y in inner])))
        ring.location.z = 0.002
        ring.parent = ob
        ring.data.materials.append(material(shade(it["color"], 0.7), "flat", "coin_ring"))
    return ob


def make_text(text, height, style, hexc, finish):
    cu = bpy.data.curves.new("text", "FONT")
    cu.body = text
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = height
    if style == "3d":
        cu.extrude = height * 0.12
        cu.bevel_depth = height * 0.02
        cu.bevel_resolution = 2
    ob = link(bpy.data.objects.new("text", cu))
    ob.data.materials.append(material(hexc, finish, "text"))
    return ob


def make_plane(path, longest):
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    aspect = (w / h) if h else 1.0
    pw, ph = (longest, longest / aspect) if aspect >= 1 else (longest * aspect, longest)
    me = flat_mesh("plane", [(-pw / 2, -ph / 2), (pw / 2, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)])
    uv = me.uv_layers.new()
    for loop, co in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = co
    ob = link(bpy.data.objects.new("picture", me))
    ob.data.materials.append(material("#FFFFFF", "flat", "picture", image=path))
    return ob, pw, ph


def make_model(path, size):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = link(bpy.data.objects.new("model", None))
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    if pts:
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        k = size / max((hi - lo).length, 1e-6) * 1.4
        for o in new:
            if o.parent == root:
                o.location -= (lo + hi) / 2
        root.scale = (k, k, k)
    root.rotation_euler.x = math.radians(-90)        # the importer makes it Z-up; our screen up is +Y, camera on +Z
    return root


def gp_stroke(name, pts3, radius, hexc):
    """A Grease Pencil v3 object with one or more polylines (list of point lists) that the Build modifier grows."""
    gp = bpy.data.grease_pencils.new(name)
    ob = link(bpy.data.objects.new(name, gp))
    m = bpy.data.materials.new(name + "_ink")
    bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = lin(hexc)
    m.grease_pencil.show_fill = False
    gp.materials.append(m)
    layer = gp.layers.new("ink")
    layer.use_lights = False                         # on by default: a 2D scene has no lights, strokes go dark
    drawing = layer.frames.new(1).drawing
    drawing.add_strokes([len(p) for p in pts3])
    for s_i, pts in enumerate(pts3):
        st = drawing.strokes[s_i]
        st.cyclic = False
        st.material_index = 0
        # caps are ints in 5.3 (0 = round, the default); "ROUND" raises TypeError
        for p_i, (x, y, z) in enumerate(pts):
            pt = drawing.strokes[s_i].points[p_i]
            pt.position = (x, y, z)
            pt.radius = radius
            pt.opacity = 1.0
    return ob


def curve_line(name, pts3, radius, hexc, finish):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts3) - 1)
    for p, (x, y, z) in zip(sp.points, pts3):
        p.co = (x, y, z, 1)
    ob = link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(material(hexc, finish, name))
    return ob


def head_mesh(name, size, style, hexc, finish):
    if style == "3d":
        bpy.ops.mesh.primitive_cone_add(radius1=size * 0.55, depth=size, vertices=48)
        ob = bpy.context.object
        ob.name = name
        bpy.ops.object.shade_smooth()
    else:
        ob = link(bpy.data.objects.new(name, flat_mesh(name, [(0, size * 0.5), (-size * 0.45, -size * 0.5),
                                                               (size * 0.45, -size * 0.5)])))
    ob.data.materials.append(material(hexc, finish, name))
    return ob


# ------------------------------------------------------------------ scene
class Scene:
    def __init__(self, spec: dict, out: Path):
        self.s, self.out = spec, out
        w, h = spec["w"], spec["h"]
        self.W = 10.0 if w >= h else 10.0 * w / h
        self.H = self.W * h / w
        self.S = min(self.W, self.H)
        self.D = 16.0
        self.style = spec["style"]
        global BLEND
        BLEND = "DITHERED" if self.style == "3d" else "BLENDED"
        self.last = spec["frames"]
        self.moving = []                              # called with the second of each frame (air, a playing cone)
        self.objs = []                                # (item, object, radius) for arrows

    def xy(self, at, depth=0.0):
        k = (self.D + depth * 4.0) / self.D if self.style == "2.5d" else 1.0
        return at[0] * self.W / 2 * 0.86 * k, at[1] * self.H / 2 * 0.86 * k, -depth * 4.0, k

    def setup(self):
        sc = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        sc.render.engine = "BLENDER_EEVEE"
        sc.render.film_transparent = True
        sc.render.resolution_x, sc.render.resolution_y = self.s["w"], self.s["h"]
        sc.render.resolution_percentage = 100
        sc.render.fps = self.s["fps"]
        sc.frame_start, sc.frame_end = 1, self.last
        sc.eevee.taa_render_samples = self.s["samples"]
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        im = sc.render.image_settings
        im.media_type = "IMAGE"
        im.file_format = "PNG"
        im.color_mode = "RGBA"
        im.compression = 15
        sc.render.filepath = str(self.out / "f_")
        if any(it.get("finish") == "glass" for it in self.s["items"]):
            sc.eevee.use_raytracing = True
        world = bpy.data.worlds.new("w")
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = lin("#3A4660")
        bg.inputs["Strength"].default_value = 0.6 if self.style == "3d" else 0.0
        hdri = self.s.get("hdri")
        if hdri and Path(hdri).exists():
            # Poly Haven HDRI (blender_spec.LIGHTS): image-based light and reflections. film_transparent keeps the
            # background out of the frame, so the stage colour still shows behind the objects.
            nt = world.node_tree
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = bpy.data.images.load(hdri, check_existing=True)
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = float(self.s.get("hdri_strength", 1.0))
        sc.world = world
        cam_data = bpy.data.cameras.new("cam")
        cam = link(bpy.data.objects.new("cam", cam_data))
        sc.camera = cam
        self.pivot = link(bpy.data.objects.new("pivot", None))
        cam.parent = self.pivot
        if self.style == "2d":
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = max(self.W, self.H)
            cam.location = (0, 0, 30)
        else:
            cam_data.sensor_fit = "AUTO"
            cam_data.sensor_width = 36
            cam_data.lens = 36 * self.D / max(self.W, self.H)
            cam_data.clip_end = 200
            tilt = math.radians(12 if self.style == "3d" else 0)
            cam.location = (0, -self.D * math.sin(tilt), self.D * math.cos(tilt))
            cam.rotation_euler = (tilt, 0, 0)
        self.cam = cam
        if self.style == "3d":
            sc.eevee.use_shadows = True
            k = 0.35 if self.s.get("hdri") else 1.0      # with an HDRI the key light only shapes; the world fills
            for name, loc, energy, size in (("key", (-6, -4, 10), 2500, 6), ("fill", (7, -2, 6), 700, 8),
                                            ("rim", (0, 8, -4), 1500, 5)):
                ld = bpy.data.lights.new(name, "AREA")
                ld.energy, ld.size = energy * k, size
                lo = link(bpy.data.objects.new(name, ld))
                lo.location = loc
                lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def camera_move(self):
        mv, f0, f1 = self.s["camera"], 1, self.last
        cam, cd = self.cam, self.cam.data
        if mv == "static":
            return
        if mv in ("push_in", "pull_out"):
            a, b = (1.0, 0.86) if mv == "push_in" else (0.86, 1.0)
            if cd.type == "ORTHO":
                base = cd.ortho_scale
                key(cd, "ortho_scale", [(f0, base * a), (f1, base * b)], "SINE", "EASE_IN_OUT")
            else:
                base = cam.location.copy()
                key(cam, "location", [(f0, tuple(base * a)), (f1, tuple(base * b))], "SINE", "EASE_IN_OUT")
        elif mv in ("pan_left", "pan_right", "rise"):
            d = self.W * 0.14
            base = cam.location.copy()
            off = Vector((d, 0, 0)) if mv == "pan_left" else Vector((-d, 0, 0)) if mv == "pan_right" else Vector((0, -d, 0))
            key(cam, "location", [(f0, tuple(base + off)), (f1, tuple(base - off))], "SINE", "EASE_IN_OUT")
        elif mv == "orbit":
            key(self.pivot, "rotation_euler", [(f0, (0, math.radians(-28), 0)), (f1, (0, math.radians(28), 0))],
                "SINE", "EASE_IN_OUT")

    # -------------------------------------------------------------- items
    def build(self):
        self.waves = [self.air(it) for it in self.s["items"] if it["kind"] == "air"]
        for o in bpy.data.objects:                      # labels, curve and particles never shade the ear or speaker
            o.visible_shadow = False
        for it in self.s["items"]:
            if it["kind"] in ("arrow", "air"):
                continue
            self.objs.append(self.item(it))
        for it in self.s["items"]:
            if it["kind"] == "arrow":
                self.arrow(it)

    def air(self, it):
        """Particles in a box with a sound wave crossing them (air.py), drawn as one mesh moved every frame."""
        import numpy as np

        import air
        (x0, y0), (x1, y1) = self.xy(it["box"][:2])[:2], self.xy(it["box"][2:])[:2]
        up = it.get("dir") == "up"                      # the wave climbs: everything below is laid out along (a, c)
        if up:
            x0, y0, x1, y1 = y0, x0, y1, x1             # a = along the wave, c = across it; swapped back on the way out
        wave = air.Wave(it["wave"], x1 - x0, self.last / self.s["fps"], it["start"])
        n, r = it["count"], it["size"] * self.S / 2
        rest = air.places(n) * (x1 - x0, y1 - y0, 1.5) + (x0, y0, -1.2)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r)
        ball = bpy.context.object
        bv = np.array([v.co for v in ball.data.vertices])
        bf = np.array([p.vertices for p in ball.data.polygons])
        bpy.data.objects.remove(ball)
        order = [1, 0, 2] if up else [0, 1, 2]
        verts = (rest[:, None, order] + bv[None]).reshape(-1, 3)
        faces = (bf[None] + np.arange(n)[:, None, None] * len(bv)).reshape(-1, 3)
        me = bpy.data.meshes.new("air")
        me.from_pydata(verts.tolist(), [], faces.tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        col = me.color_attributes.new("p", "FLOAT_COLOR", "POINT")
        link(bpy.data.objects.new("air", me)).data.materials.append(self.air_material())
        calm, high, low = (np.array(lin(c)) for c in ("#7F92B0", "#FF9F1C", "#2F6BFF"))
        swing = np.random.default_rng(3).uniform(0, 2 * np.pi, n)
        d = rest[:, 0] - x0

        def step(t):
            p = wave.pressure(d, t)[:, None]
            tint = calm + np.where(p > 0, (high - calm) * p, (low - calm) * -p)
            here = rest.copy()
            here[:, 0] += wave.shift(d, t) + 0.02 * np.sin(2.1 * t + swing)      # air is never quite still
            here[:, 1] += 0.02 * np.cos(1.7 * t + swing)
            me.vertices.foreach_set("co", (here[:, None, order] + bv[None]).astype("f").ravel())
            col.data.foreach_set("color", np.repeat(tint, len(bv), 0).astype("f").ravel())
            me.update()
        self.moving.append(step)
        if it["track"]:
            self.track(it["track"], wave, x0, x0 + 0.52 * (x1 - x0), y0 + 0.55 * (y1 - y0),
                       y0 if up and it["graph"] else y1, r, up)         # the curve takes the right side
        if it["graph"]:
            self.graph(it["graph"], wave, x0, x1, y1 + self.S * 0.12 if up else y0 - self.S * 0.17, up)
        if it["mark"]:
            ob = make_text(it["mark"], self.S * (0.08 if up else 0.1), "3d", COLOUR_OF[it["wave"]], "toon")
            ob.location = ((y0 + y1) / 2, x1 + self.S * 0.09, 0.5) if up else (x0, y1 + self.S * 0.08, 0.5)

            def follow(t):
                at = wave.pulse_at(t)
                ob.hide_render = at is None
                if up:                                  # a word is wide: it heads the column, the colour ties it in
                    return
                half = ob.dimensions.x / 2
                ob.location.x = max(x0 + half, min(x1 - half, x0 + (at or 0)))
            self.moving.append(follow)
        return wave

    def air_material(self):
        m = bpy.data.materials.new("air")
        nt = m.node_tree
        for nd in list(nt.nodes):
            if nd.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(nd)
        at, em = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeEmission")
        at.layer_name = "p"
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], nt.nodes.get("Material Output").inputs["Surface"])
        return m

    def track(self, text, wave, x0, x, y, top, r, up=False):
        """One particle to follow: it swings about a ring that marks its resting place."""
        def at(a, c):
            return (c, a, z) if up else (a, c, z)
        big, z, hexc = r * 2.6, 0.75, "#4FD1A5"
        bpy.ops.mesh.primitive_uv_sphere_add(radius=big, segments=32, ring_count=16)
        dot = bpy.context.object
        bpy.ops.mesh.primitive_torus_add(major_radius=big * 1.5, minor_radius=big * 0.13, location=at(x, y))
        for ob, c in ((dot, hexc), (bpy.context.object, "#F4F1EA")):
            for p in ob.data.polygons:
                p.use_smooth = True
            ob.data.materials.append(material(c, "toon" if ob is dot else "flat", "track"))
        side = 1 if top > y else -1
        curve_line("leader", [at(x, y + side * big * 1.7), at(x, top + side * self.S * 0.03)], self.S * 0.004, "#F4F1EA", "flat")
        lab = make_text("\n".join(text.split(" ")) if up else text, self.S * 0.06, "2d", hexc, "flat")
        lab.location = at(x, top + side * self.S * (0.05 if up else 0.075))
        if up:                                          # beside the column, one word a line
            lab.data.align_x = "LEFT" if side > 0 else "RIGHT"

        def step(t):
            dot.location = at(x + float(wave.shift(x - x0, t)), y)
        self.moving.append(step)

    def graph(self, text, wave, x0, x1, y, up=False):
        """The pressure along the box, right under it (beside it with `up`): a hill sits where particles bunch up."""
        import numpy as np
        xs = np.linspace(x0, x1, 160)
        z = 2.0 if up else 0.1                          # in front of the speaker's rim
        flat = [(y, float(x), z) if up else (float(x), y, 0.1) for x in xs]
        curve_line("rest", [flat[0], flat[-1]], self.S * 0.003, "#5C6B85", "flat")
        ob = curve_line("pressure", flat, self.S * 0.008, "#F4F1EA", "flat")
        pts = ob.data.splines[0].points
        lab = make_text(text, self.S * 0.055, "2d", "#F4F1EA", "flat")
        if up:
            lab.location = (y, x1 + self.S * 0.05, z)
        else:
            lab.data.align_x = "RIGHT"
            lab.location = (x0 - self.S * 0.04, y, 0.1)

        def step(t):
            p = wave.pressure(xs - x0, t)
            a, c = xs, y + p * self.S * 0.085
            pts.foreach_set("co", np.stack([c, a, xs * 0 + z, xs * 0 + 1] if up else
                                           [a, c, xs * 0 + 0.1, xs * 0 + 1], 1).astype("f").ravel())
            ob.data.update_tag()
        self.moving.append(step)

    def play(self, model, it):
        """A speaker model's cone, dust cap and coil move with the first air item's wave (a tone without one)."""
        import air
        wave = self.waves[0] if self.waves else air.Wave("play", 8.0, self.last / self.s["fps"], it["start_frame"] / 24)
        parts = [(o, o.location.z, 1.0 if "surround" not in o.name and "spider" not in o.name else 0.5)
                 for o in model.children_recursive if re.match(r"explode_(cone|dust_cap|voice_coil|surround|spider)", o.name)]
        if not parts:
            print("[blender_scene] play: this model has no cone to move", flush=True)

        def step(t):
            for o, z, k in parts:
                o.location.z = z + PLAY_MM * k * float(wave.drive(t - wave.t0))
        self.moving.append(step)

    def on_frame(self, scene, *_):
        for f in self.moving:
            f((scene.frame_current - 1) / self.s["fps"])

    def item(self, it):
        x, y, z, k = self.xy(it["at"], it["depth"])
        if self.style == "2.5d" and it["depth"] > 0:          # far layers fade towards the background (depth cue)
            it = dict(it, color=mix(it["color"], "#0F1726", min(0.25, 0.08 * it["depth"])))
        r = it["size"] * self.S / 2 * k
        kind, style = it["kind"], self.style
        if kind == "shape":
            ob = make_shape(it, r, style)
            if not ob.data.materials:
                ob.data.materials.append(material(it["color"], it["finish"], "shape"))
            for ch in ob.children:                       # the coin's rim shares the body's material
                if ch.type == "MESH" and not ch.data.materials:
                    ch.data.materials.append(ob.data.materials[0])
        elif kind == "text":
            ob = make_text(it["text"], it["size"] * self.S * k, style, it["color"], it["finish"])
            r = it["size"] * self.S * k * 0.6
        elif kind in ("icon", "image"):
            ob, pw, ph = make_plane(it["file"], r * 2)
            r = max(pw, ph) / 2
        elif kind == "model":
            ob = make_model(it["file"], r * 2)
            turn = Euler([math.radians(a) for a in it["turn"]]).to_matrix()      # in the model's own Z-up axes
            ob.rotation_euler = (ob.rotation_euler.to_matrix() @ turn).to_euler()
        elif kind == "line":
            pts = [(*self.xy(p, it["depth"])[:2], z + 0.01) for p in it["points"]]
            rad = it["size"] * self.S / 2 * k              # size = line thickness as a fraction of the short side
            ob = self.line(it, [pts], rad)
            self.reveal(ob, it, draw=True)
            return it, ob, 0.0, Vector(pts[0])
        ob.location = (x, y, z)
        home = Vector((x, y, z))                       # read later by arrows: ob.location can be re-evaluated
        if it.get("label"):
            self.label(it, x, y + (r + self.S * 0.07 * k) * (1 if it.get("label_above") else -1), z, k)
        self.reveal(ob, it)
        self.motion(ob, it)
        return it, ob, r, home

    def line(self, it, polylines, radius):
        if self.style == "2d":
            ob = gp_stroke("line", polylines, radius, it["color"])
            ob.location.z = 0.02
            return ob
        obs = [curve_line("line", pl, radius, it["color"], it["finish"]) for pl in polylines]
        return obs[0] if len(obs) == 1 else obs

    def arrow(self, it):
        (_, _, ra, pa), (_, _, rb, pb) = self.objs_by_index(it["from"]), self.objs_by_index(it["to"])
        d = pb - pa
        if d.length < 1e-4:
            return
        u = d.normalized()
        gap = self.S * 0.04
        start, end = pa + u * (ra + gap), pb - u * (rb + gap)
        if (end - start).dot(u) <= 0:
            return
        rad = it["size"] * self.S / 2
        head = self.S * 0.07
        shaft_end = end - u * head * 0.6
        lift = 0.03
        if self.style == "2d":
            side = Vector((-u.y, u.x, 0))
            wing1, wing2 = end - u * head + side * head * 0.6, end - u * head - side * head * 0.6
            ob = gp_stroke("arrow", [[tuple(start), tuple(end)], [tuple(wing1), tuple(end), tuple(wing2)]], rad,
                           it["color"])
            ob.location.z = lift
            self.reveal(ob, it, draw=True)
            return
        shaft = curve_line("arrow", [tuple(start), tuple(shaft_end)], rad, it["color"], it["finish"])
        self.reveal(shaft, it, draw=True)
        hd = head_mesh("arrow_head", head, self.style, it["color"], it["finish"])
        hd.location = end - u * head * 0.5
        hd.rotation_mode = "QUATERNION"
        hd.rotation_quaternion = (u.to_track_quat("Z", "Y") if self.style == "3d"
                                  else Vector((u.x, u.y, 0)).to_track_quat("Y", "Z"))
        head_it = dict(it, enter="pop", start_frame=it["start_frame"] + it["enter_frames"] - 3, enter_frames=8)
        self.reveal(hd, head_it)

    def objs_by_index(self, i):
        target = self.s["items"][i]
        for entry in self.objs:
            if entry[0] is target:
                return entry
        return self.objs[0]

    def label(self, it, x, y, z, k):
        ob = make_text(it["label"], self.S * 0.055 * k, "2d" if self.style != "3d" else "2d", "#F4F1EA", "flat")
        ob.location = (x, y, z + 0.01)
        self.reveal(ob, dict(it, enter="fade", start_frame=it["start_frame"] + 4))

    # -------------------------------------------------------------- animation presets
    def reveal(self, ob, it, draw=False):
        obs = ob if isinstance(ob, list) else [ob]
        f0, n = it["start_frame"], it["enter_frames"]
        f1 = f0 + n
        enter = "draw" if draw else it["enter"]
        for o in obs:
            if f0 > 1:
                for part in [o, *o.children_recursive]:      # children (rim, model parts) hide with it
                    key(part, "hide_render", [(1, True), (f0, False)], "CONSTANT")
            if enter == "draw":
                if o.type == "GREASEPENCIL":
                    mod = o.modifiers.new("draw", "GREASE_PENCIL_BUILD")
                    mod.mode = "SEQUENTIAL"
                    mod.transition = "GROW"
                    mod.time_mode = "PERCENTAGE"
                    key(o, 'modifiers["draw"].percentage_factor', [(f0, 0.0), (f1, 1.0)], "QUAD", "EASE_IN_OUT")
                else:
                    key(o.data, "bevel_factor_end", [(f0, 0.0), (f1, 1.0)], "QUAD", "EASE_IN_OUT")
                continue
            target_s = tuple(o.scale)
            target_l = tuple(o.location)
            if enter in ("pop", "grow"):
                key(o, "scale", [(f0, (0.0, 0.0, 0.0)), (f1, target_s)],
                    "BACK" if enter == "pop" else "EXPO", "EASE_OUT")
            elif enter in ("drop", "slide_left", "slide_right", "slide_up"):
                off = {"drop": (0, self.H * 0.55, 0), "slide_left": (self.W * 0.45, 0, 0),
                       "slide_right": (-self.W * 0.45, 0, 0), "slide_up": (0, -self.H * 0.35, 0)}[enter]
                start = tuple(a + b for a, b in zip(target_l, off))
                key(o, "location", [(f0, start), (f1, target_l)], "BOUNCE" if enter == "drop" else "EXPO", "EASE_OUT")
            if enter in ("fade", "slide_left", "slide_right", "slide_up"):
                for nt in alpha_node(o):
                    key(nt, 'nodes["alpha"].outputs[0].default_value', [(f0, 0.0), (f1, 1.0)], "SINE", "EASE_OUT")

    def motion(self, ob, it):
        mv = it["motion"]
        f1 = it["start_frame"] + it["enter_frames"]
        if mv == "play":
            return self.play(ob, it)
        if mv == "none" or f1 >= self.last:
            return
        fps = self.s["fps"]
        if mv == "spin":
            axis = 1 if self.style == "3d" else 2
            r0 = tuple(ob.rotation_euler)
            r1 = list(r0)
            r1[axis] += 2 * math.pi
            key(ob, "rotation_euler", [(f1, r0), (f1 + 3 * fps, tuple(r1))], "LINEAR", cycles="REPEAT_OFFSET")
        elif mv in ("float", "bounce"):
            y0 = ob.location.y
            amp = self.H * (0.025 if mv == "float" else 0.07)
            p = int(fps * (2.4 if mv == "float" else 1.2))
            if mv == "float":
                key(ob, "location", [(f1, y0), (f1 + p // 2, y0 + amp), (f1 + p, y0)], "SINE", "EASE_IN_OUT",
                    index=1, cycles="REPEAT")
            else:
                key(ob, "location", [(f1, y0), (f1 + p // 2, y0 + amp)], "QUAD", "EASE_OUT", index=1)
                key(ob, "location", [(f1 + p, y0)], "BOUNCE", "EASE_OUT", index=1, cycles="REPEAT")
        elif mv == "pulse":
            s0 = tuple(ob.scale)
            s1 = tuple(v * 1.08 for v in s0)
            p = int(fps * 1.2)
            key(ob, "scale", [(f1, s0), (f1 + p // 2, s1), (f1 + p, s0)], "SINE", "EASE_IN_OUT", cycles="REPEAT")
        elif mv == "orbit":
            piv = link(bpy.data.objects.new("orbit", None))
            piv.location = (0, 0, ob.location.z)
            ob.location.z = 0
            ob.parent = piv
            key(piv, "rotation_euler", [(f1, (0, 0, 0)), (f1 + 6 * fps, (0, 0, 2 * math.pi))], "LINEAR",
                cycles="REPEAT_OFFSET")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    spec = json.loads(Path(argv[argv.index("--spec") + 1]).read_text(encoding="utf-8"))
    out = Path(argv[argv.index("--out") + 1])
    sc = Scene(spec, out)
    sc.setup()
    sc.build()
    sc.camera_move()
    if sc.moving:
        bpy.app.handlers.frame_change_pre.append(sc.on_frame)
    print(f"[blender_scene] {spec['style']} scene: {len(spec['items'])} items, {spec['frames']} frames", flush=True)
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
