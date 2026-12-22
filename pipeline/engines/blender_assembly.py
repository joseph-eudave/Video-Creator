"""Runs inside Blender (5.x): builds one 3D assembly scene from a spec made by engines/assembly_spec.py.

blender -b --factory-startup --python-exit-code 1 -P blender_assembly.py -- --spec spec.json --out <dir> --mode render|check
render: <dir>/f_0001.png ... (RGBA, transparent background), one per frame.
check:  <dir>/still_<frame>.png at 40 % size for the spec's check_frames, and <dir>/report.json with, per frame,
        the parts out of frame (bounding-box corners projected with world_to_camera_view) and the parts whose
        boxes sink into each other.

World: Z up, the parts' "at" is their resting centre. Each part is an empty that carries its motion, with the
mesh as a child (a material swap is a second child shown from its frame). The camera rides an orbit rig: an
empty at the target, the camera parented and tracking it (the qualixar/brief2mp4 pattern, MIT). Easing and
the Blender 5 f-curve access follow manfye/blender-film-making (MIT) and engines/blender_scene.py.
Toon: emission bands from the normal against a fixed key direction (blender_scene.material "toon"), black
Freestyle outlines. Flat: two soft bands and thin grey outlines.
"""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from blender_scene import ease, key, lin, link, make_model, mat_alpha, shade  # noqa: E402

LINE = {"toon": ("#05070C", 2.6), "flat": ("#2A3346", 1.4)}
FONTS = ["C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


# ------------------------------------------------------------------ materials
def toon(hexc: str, style: str, name: str, kind: str = "matte"):
    """Banded emission: dark side, base, highlight (toon); two soft bands (flat). metal: a hard bright band;
    glass: see-through; glow: bright emission (the bloom in the compositor picks it up)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes.get("Material Output")
    em = nt.nodes.new("ShaderNodeEmission")
    if kind == "glow":
        em.inputs["Color"].default_value = lin(shade(hexc, 1.25))
        em.inputs["Strength"].default_value = 4.0
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = Vector((-0.4, -0.55, 0.75)).normalized()
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.interpolation = "CONSTANT" if style == "toon" else "EASE"
        dark = 0.5 if style == "toon" else 0.78
        cr.elements[0].position, cr.elements[0].color = 0.0, lin(shade(hexc, dark))
        cr.elements[1].position, cr.elements[1].color = 0.3, lin(hexc)
        if style == "toon" or kind == "metal":
            hi = cr.elements.new(0.93 if kind == "metal" else 0.82)
            hi.color = lin(shade(hexc, 1.75 if kind == "metal" else 1.25))
        if kind == "rubber":
            for e in cr.elements:
                e.color = lin(shade("#" + "".join(f"{int(c * 255):02X}" for c in e.color[:3]), 0.8))
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        nt.links.new(dot.outputs["Value"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m = mat_alpha(m)
    if kind == "glass":
        m.node_tree.nodes["alpha"].outputs[0].default_value = 0.45
    return m


def set_material(ob, mat):
    for o in [ob, *ob.children_recursive]:
        if o.type in ("MESH", "FONT", "CURVE"):
            o.data.materials.clear()
            o.data.materials.append(mat)


# ------------------------------------------------------------------ shapes (unit size, then scaled to dims)
def mesh_shape(shape: str):
    ops = bpy.ops.mesh
    if shape in ("cube", "block", "plate", "wedge"):
        ops.primitive_cube_add(size=1)
    elif shape in ("cylinder", "rod", "disc", "coin"):
        ops.primitive_cylinder_add(vertices=48, radius=0.5, depth=1)
    elif shape in ("sphere", "capsule"):
        ops.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.5)
    elif shape == "cone":
        ops.primitive_cone_add(vertices=48, radius1=0.5, depth=1)
    elif shape in ("torus", "ring"):
        ops.primitive_torus_add(major_radius=0.36, minor_radius=0.14 if shape == "torus" else 0.07,
                                major_segments=64, minor_segments=16)
    elif shape == "gear":
        ops.primitive_cylinder_add(vertices=48, radius=0.4, depth=1)
        body = bpy.context.object
        teeth = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            ops.primitive_cube_add(size=1, location=(0.44 * math.cos(a), 0.44 * math.sin(a), 0),
                                   rotation=(0, 0, a))
            t = bpy.context.object
            t.scale = (0.16, 0.1, 1.0)
            teeth.append(t)
        for o in teeth + [body]:
            o.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
    ob = bpy.context.object
    if shape == "wedge":                                     # a ramp: the top back edge pulled down to the bottom
        for v in ob.data.vertices:
            if v.co.z > 0 and v.co.y > 0:
                v.co.z = -0.5
    if shape in ("cube", "block", "plate", "wedge", "gear", "coin", "disc", "cylinder", "rod"):
        bev = ob.modifiers.new("bevel", "BEVEL")
        bev.width, bev.segments = 0.03, 2
    for p in ob.data.polygons:
        p.use_smooth = shape in ("sphere", "capsule", "torus", "ring", "cone", "cylinder", "rod", "disc", "coin")
    bpy.context.collection.objects.unlink(ob)
    return link(ob)


class Assembly:
    def __init__(self, spec: dict, out: Path):
        self.s, self.out = spec, out
        self.style = spec["style"]
        self.last = spec["frames"]
        self.parts = {}                                      # id -> (empty, [mesh children], part)

    # .............................................................. scene
    def setup(self, check=False):
        sc = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):  # name changed between versions (manfye)
            try:
                sc.render.engine = name
                break
            except TypeError:
                continue
        sc.render.film_transparent = True
        sc.render.resolution_x, sc.render.resolution_y = self.s["w"], self.s["h"]
        sc.render.resolution_percentage = 40 if check else 100
        sc.render.fps = self.s["fps"]
        sc.frame_start, sc.frame_end = 1, self.last
        sc.eevee.taa_render_samples = 4 if check else self.s["samples"]
        sc.view_settings.view_transform = "Standard"          # emission colours come out as written
        sc.view_settings.look = "None"
        im = sc.render.image_settings
        im.media_type = "IMAGE"
        im.file_format, im.color_mode, im.compression = "PNG", "RGBA", 15
        sc.render.filepath = str(self.out / "f_")
        # outlines: Freestyle silhouettes, borders and creases, in absolute pixels
        colour, px = LINE[self.style]
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = px * (0.4 if check else 1.0) * self.s["w"] / 960
        vl = sc.view_layers[0]
        fs = vl.freestyle_settings
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
        ls.select_by_visibility = True
        self.words = bpy.data.collections.new("words")            # labels and captions: an outline eats small letters
        ls.select_by_collection, ls.collection, ls.collection_negation = True, self.words, "EXCLUSIVE"
        ls.select_silhouette = ls.select_border = ls.select_crease = True
        ls.linestyle.color = lin(colour)[:3]
        ls.linestyle.thickness = px
        fs.crease_angle = math.radians(140)
        world = bpy.data.worlds.new("w")
        world.node_tree.nodes["Background"].inputs["Color"].default_value = lin("#8FA3C8")
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8    # toon parts are emission: unlit
        for loc, watts in (((-3, -4, 4), 260), ((4, -3, 2), 120), ((0, 4, 3), 160)):          # for the real model
            ob = link(bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA")))
            ob.data.energy, ob.data.size, ob.location = watts, 3, loc
            ob.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.world = world
        cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
        cam.data.sensor_fit = "VERTICAL"
        cam.data.sensor_height = 24                          # assembly_spec.SENSOR / LENS frame the parts
        cam.data.lens = 50
        cam.data.clip_start = 0.01
        sc.camera = cam
        self.rig = link(bpy.data.objects.new("rig", None))
        cam.parent = self.rig
        tr = cam.constraints.new("TRACK_TO")
        tr.target, tr.track_axis, tr.up_axis = self.rig, "TRACK_NEGATIVE_Z", "UP_Y"
        self.cam = cam
        self.bloom(sc)

    def bloom(self, sc):
        """A soft glare on anything brighter than white (glow parts, sparks, current). Compositor API moved in
        5.x (scene.compositing_node_group); skipped quietly where it can't be set up."""
        try:
            if hasattr(sc, "compositing_node_group"):
                ng = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
                gi = ng.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
                ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
                del gi
                n_in, n_out = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
                g = ng.nodes.new("CompositorNodeGlare")
                for k, v in (("glare_type", "FOG_GLOW"), ("quality", "MEDIUM"), ("threshold", 1.0)):
                    if hasattr(g, k):
                        setattr(g, k, v)
                ng.links.new(n_in.outputs[0], g.inputs[0])
                ng.links.new(g.outputs[0], n_out.inputs[0])
                sc.compositing_node_group = ng
            else:
                sc.use_nodes = True
                nt = sc.node_tree
                rl, comp = nt.nodes.get("Render Layers"), nt.nodes.get("Composite")
                g = nt.nodes.new("CompositorNodeGlare")
                g.glare_type, g.threshold = "FOG_GLOW", 1.0
                nt.links.new(rl.outputs["Image"], g.inputs[0])
                nt.links.new(g.outputs[0], comp.inputs[0])
        except Exception as e:                               # noqa: BLE001 - bloom is a nicety
            print(f"[blender_assembly] bloom skipped: {e}", flush=True)

    # .............................................................. parts
    def build(self):
        for p in self.s["parts"]:
            root = link(bpy.data.objects.new(f"part_{p['id']}", None))
            root.location = p["at"]
            if p.get("file"):
                body = make_model(p["file"], max(p["dims"]))
                body.rotation_euler = [math.radians(a) for a in p["turn"]]        # the importer made it Z-up, as here
            else:
                body = mesh_shape(p["shape"])
                body.scale = [d * (1.0 if p["shape"] != "gear" else 1.0) for d in p["dims"]]
                if p["shape"] in ("torus", "ring"):
                    body.scale = (p["dims"][0] / 1.0, p["dims"][1] / 1.0, p["dims"][2] / (0.28 if p["shape"] == "torus" else 0.14))
            body.parent = root
            body.location = (0, 0, 0)
            if p.get("file"):                                # the real object keeps its own look, no cartoon outline
                for o in body.children_recursive:
                    self.words.objects.link(o)
            else:
                set_material(body, toon(p["color"], self.style, f"m_{p['id']}", p["material"]))
            kids = [body]
            for m in self.s["moves"]:
                if m["part"] == p["id"] and m["do"] == "swap":
                    alt = body.copy()
                    alt.data = body.data.copy() if body.data else None
                    link(alt)
                    alt.parent = root
                    set_material(alt, toon(p["color"], self.style, f"m_{p['id']}_{m['material']}", m["material"]))
                    key(alt, "hide_render", [(1, True), (m["frame"], False)], "CONSTANT")
                    for k in kids:
                        key(k, "hide_render", [(1, False), (m["frame"], True)], "CONSTANT")
                    kids.append(alt)
            if p.get("label"):
                self.label(root, p)
            if p["appear"] > 1:
                key(root, "hide_render", [(1, True), (p["appear"], False)], "CONSTANT")
                for k in kids:
                    if not k.animation_data:
                        key(k, "hide_render", [(1, True), (p["appear"], False)], "CONSTANT")
            self.parts[p["id"]] = (root, kids, p)

    def label(self, root, p):
        cu = bpy.data.curves.new("label", "FONT")
        cu.body = p["label"]
        cu.align_x, cu.align_y = "CENTER", "BOTTOM"
        view = min(k["dist"] for k in self.s["camera"]) * 24 / 50           # height the closest camera sees there
        cu.size = max(0.07, min(0.16, max(p["dims"]) * 0.22), view * 0.065)
        f = self.font()
        if f:
            cu.font = f
        ob = link(bpy.data.objects.new(f"label_{p['id']}", cu))
        self.words.objects.link(ob)
        ob.parent = root
        ob.location = (0, 0, p["dims"][2] / 2 + 0.08)
        tr = ob.constraints.new("TRACK_TO")
        tr.target, tr.track_axis, tr.up_axis = self.cam, "TRACK_Z", "UP_Y"
        ob.data.materials.append(toon("#F4F1EA", "flat", "label", "matte"))

    def font(self):
        if not hasattr(self, "_font"):
            self._font = None
            for f in FONTS:
                if Path(f).exists():
                    self._font = bpy.data.fonts.load(f, check_existing=True)
                    break
        return self._font

    # .............................................................. moves
    def centre(self):
        ps = self.s["parts"]
        return Vector([sum(p["at"][i] for p in ps) / len(ps) for i in range(3)])

    def moves(self):
        c = self.centre()
        for m in sorted(self.s["moves"], key=lambda m: m["frame"]):
            f, n = m["frame"], m["frames"]
            targets = list(self.parts) if m["part"] == "all" else [m["part"]]
            for pid in targets:
                root, kids, p = self.parts[pid]
                at = Vector(p["at"])
                if m["do"] == "drop":
                    key(root, "location", [(f, tuple(at + Vector((0, 0, 2.6)))), (f + int(n * 0.7), tuple(at))],
                        "BEZIER", "EASE_IN")
                    key(root, "location", [(f + int(n * 0.85), tuple(at + Vector((0, 0, 0.07)))), (f + n, tuple(at))],
                        "SINE", "EASE_IN_OUT")
                    key(root, "scale", [(f + int(n * 0.7), (1.08, 1.08, 0.86)), (f + n, (1, 1, 1))], "SINE", "EASE_OUT")
                    key(root, "scale", [(f, (1, 1, 1))], "CONSTANT")
                elif m["do"] in ("snap", "slide"):
                    if m.get("from") is not None:
                        start = Vector(m["from"])
                    else:
                        d = at - c
                        d = d.normalized() if d.length > 1e-3 else Vector((0, 0, 1))
                        start = at + (d * 0.8 if m["do"] == "snap" else Vector((-1.6, 0, 0)))
                    key(root, "location", [(f, tuple(start)), (f + n, tuple(at))], "BACK" if m["do"] == "snap" else "SINE",
                        "EASE_OUT" if m["do"] == "snap" else "EASE_IN_OUT")
                elif m["do"] == "explode":
                    d = at - c
                    d = d.normalized() if d.length > 1e-3 else Vector((0, 0, 1))
                    far = at + d * (0.55 + 0.5 * max(p["dims"]))
                    key(root, "location", [(f, tuple(at)), (f + n, tuple(far))], "BACK", "EASE_OUT")
                    if m.get("back"):
                        hold = f + n + 24
                        key(root, "location", [(hold, tuple(far)), (hold + n, tuple(at))], "BACK", "EASE_OUT")

    # .............................................................. effects
    def effects(self):
        rnd = random.Random(7)
        for e in self.s["effects"]:
            root, kids, p = self.parts[e["part"]]
            f = e["frame"]
            if e["kind"] == "glow":
                halo = mesh_shape("sphere")
                halo.parent = root
                halo.scale = [d * 1.35 for d in p["dims"]]
                mat = toon(p["color"], self.style, f"glow_{p['id']}", "glow")
                set_material(halo, mat)
                a = mat.node_tree.nodes["alpha"].outputs[0]
                a.default_value = 0.0
                for fr, v in ((f, 0.0), (f + 6, 0.55), (f + 26, 0.0)):
                    a.default_value = v
                    a.keyframe_insert("default_value", frame=fr)
                key(halo, "hide_render", [(1, True), (f, False), (f + 27, True)], "CONSTANT")
            elif e["kind"] == "spark":
                top = Vector(p["at"]) + Vector((0, 0, p["dims"][2] / 2))
                mat = toon("#FFD23F", self.style, f"spark_{p['id']}", "glow")
                for i in range(12):
                    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.025)
                    s = bpy.context.object
                    s.data.materials.append(mat)
                    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.2, 1.2))).normalized()
                    key(s, "location", [(f, tuple(top)), (f + 10, tuple(top + d * rnd.uniform(0.35, 0.7)))], "BEZIER",
                        "EASE_OUT")
                    key(s, "scale", [(f, (1, 1, 1)), (f + 10, (0.1, 0.1, 0.1))], "LINEAR")
                    key(s, "hide_render", [(1, True), (f, False), (f + 11, True)], "CONSTANT")
            elif e["kind"] == "current":
                a = Vector(p["at"])
                b = Vector(self.parts[e["to"]][2]["at"])
                mat = toon("#4FD1A5", self.style, f"current_{p['id']}", "glow")
                period = 24
                for i in range(5):
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03)
                    s = bpy.context.object
                    s.data.materials.append(mat)
                    f0 = f + i * period // 5
                    key(s, "location", [(f0, tuple(a)), (f0 + period, tuple(b))], "LINEAR", cycles="REPEAT")
                    key(s, "hide_render", [(1, True), (f0, False)], "CONSTANT")

    # .............................................................. captions (bold words in front of the camera)
    def captions(self):
        half_h = 2.0 * 12 / 50                               # visible half-height 2 units in front, 50 mm lens
        aspect = self.s["w"] / self.s["h"]
        for c in self.s["captions"]:
            cu = bpy.data.curves.new("cap", "FONT")
            cu.body = c["text"]
            cu.align_x, cu.align_y = "CENTER", "CENTER"
            cu.size = half_h * 0.2
            cu.extrude = 0.01
            f = self.font()
            if f:
                cu.font = f
            ob = link(bpy.data.objects.new("caption", cu))
            self.words.objects.link(ob)
            ob.parent = self.cam
            ob.location = (0, half_h * 0.68, -2.0)                 # top of the frame, clear of the parts
            width = len(c["text"]) * cu.size * 0.62
            if width > 2 * half_h * aspect * 0.9:
                k = 2 * half_h * aspect * 0.9 / width
                cu.size *= k
            ob.data.materials.append(toon("#F4F1EA", "flat", "caption", "matte"))
            f0, f1 = c["frame"], c["until"]
            key(ob, "scale", [(f0, (0.2, 0.2, 0.2)), (f0 + 5, (1.12, 1.12, 1.12)), (f0 + 8, (1, 1, 1))], "SINE",
                "EASE_OUT")
            key(ob, "hide_render", [(1, True), (f0, False), (f1 + 1, True)], "CONSTANT")

    # .............................................................. camera
    def camera(self):
        keys = self.s["camera"]
        cuts = {k["frame"] - 1 for k in keys if k["cut"]}
        for k in keys:
            yaw, pitch = math.radians(k["yaw"]), math.radians(k["pitch"])
            d = k["dist"]
            self.rig.location = k["target"]
            self.rig.rotation_euler = (0, 0, yaw)
            self.cam.location = (0, -d * math.cos(pitch), d * math.sin(pitch))
            self.cam.data.lens = k["lens"]
            for ob, path in ((self.rig, "location"), (self.rig, "rotation_euler"), (self.cam, "location")):
                ob.keyframe_insert(path, frame=k["frame"])
            self.cam.data.keyframe_insert("lens", frame=k["frame"])
        for ob, path in ((self.rig, "location"), (self.rig, "rotation_euler"), (self.cam, "location")):
            ease(ob, path, "BEZIER", "EASE_IN_OUT")
            ease(ob, path, "CONSTANT", "AUTO", cuts)            # hold the old shot until the cut frame
        ease(self.cam.data, "lens", "CONSTANT", "AUTO", cuts)

    # .............................................................. check
    def check(self):
        sc = bpy.context.scene
        report = {"frames": []}
        for fr in self.s.get("check_frames") or [1]:
            sc.frame_set(fr)
            bpy.context.view_layer.update()
            entry = {"frame": fr, "out_of_frame": [], "overlaps": []}
            boxes = {}
            shot = [k for k in self.s["camera"] if k["frame"] <= fr]
            only = shot[-1].get("only") if shot else None      # a close shot needs only its own parts in frame
            if isinstance(only, str):
                only = [only]
            # a part on its way in (drop from above, snap or slide from the side) may be outside the picture
            moving = {m["part"] for m in self.s["moves"] if m["do"] in ("drop", "snap", "slide")
                      and m["frame"] <= fr < m["frame"] + m["frames"]}
            for pid, (root, kids, p) in self.parts.items():
                if root.hide_render:
                    continue
                pts = [o.matrix_world @ Vector(cn) for o in kids if not o.hide_render and o.type == "MESH"
                       for cn in o.bound_box]
                if not pts:
                    continue
                ndc = [world_to_camera_view(sc, self.cam, q) for q in pts]
                inside = sum(1 for v in ndc if -0.02 <= v.x <= 1.02 and -0.02 <= v.y <= 1.02 and v.z > 0)
                need = 0.95 if only else 0.75                   # a close shot's own parts: (almost) whole
                if inside < len(ndc) * need and (only is None or pid in only) and pid not in moving:
                    entry["out_of_frame"].append(pid)
                lo = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
                hi = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
                boxes[pid] = (lo, hi)
            ids = sorted(boxes)
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    (al, ah), (bl, bh) = boxes[a], boxes[b]
                    inter = 1.0
                    for j in range(3):
                        inter *= max(0.0, min(ah[j], bh[j]) - max(al[j], bl[j]))
                    small = min((ah - al).x * (ah - al).y * (ah - al).z, (bh - bl).x * (bh - bl).y * (bh - bl).z)
                    if small > 0 and inter / small > 0.2:
                        entry["overlaps"].append([a, b])
            sc.render.filepath = str(self.out / f"still_{fr:04d}.png")
            bpy.ops.render.render(write_still=True)
            report["frames"].append(entry)
        (self.out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    spec = json.loads(Path(argv[argv.index("--spec") + 1]).read_text(encoding="utf-8"))
    out = Path(argv[argv.index("--out") + 1])
    mode = argv[argv.index("--mode") + 1] if "--mode" in argv else "render"
    a = Assembly(spec, out)
    a.setup(check=mode == "check")
    a.build()
    a.moves()
    a.effects()
    a.captions()
    a.camera()
    print(f"[blender_assembly] {spec['style']}: {len(spec['parts'])} parts, {len(spec['moves'])} moves, "
          f"{len(spec['shots'])} shots, {spec['frames']} frames, mode {mode}", flush=True)
    if mode == "check":
        a.check()
    else:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
