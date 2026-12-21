"""A small amateur home studio, modelled and animated in Blender (runs inside Blender 5.x, headless).

Every shot of this lesson happens in this one room: walls, floor, ceiling, desk, two monitors, a screen,
a MIDI keyboard, a chair, a mic on a stand at the listening spot. Three acts follow the script's segments:
  1. reflections: rings leave the left monitor, a pulse takes the direct path to the mic and another one
     bounces off the side wall and arrives later;
  2. bass build-up: the camera moves to a corner, a standing wave swings between the side walls, the floor
     shows the pressure of a room mode (strong in the corners, weak in the middle) and the corner glows;
  3. treatment: panels land at the reflection points, bass traps rise in the corners, the reflection fades,
     the corner glow dims and the floor evens out.

Written by the agent for this lesson (not by the pipeline's brain). Timing comes from build/<lang>/timing.json,
labels from the script's on_screen words.

Phase 9 redo (2026-12-20): the camera, the cuts and the labels follow shotplan.json (one camera move per shot, hard
cuts, a lens per shot) and continuity.json (palette, label height, safe area, nearest prop). Labels are sized from
the camera distance and leave on the cut. The checks of the bible are measured here on the camera and written to
<out>/shot-checks.json; --check-only writes them without rendering.

  blender -b --factory-startup --python-exit-code 1 -P room_blender.py -- --script script.es.json
      --timing build/es/timing.json --fps 30 --out <abs dir> [--stills 1,90,200] [--size 1080x1920]
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

a = argparse.ArgumentParser()
a.add_argument("--script", required=True)
a.add_argument("--timing", required=True)
a.add_argument("--fps", type=int, default=30)
a.add_argument("--out", required=True)
a.add_argument("--stills", default="")
a.add_argument("--size", default="1080x1920")
a.add_argument("--samples", type=int, default=12)
a.add_argument("--frames", default="", help="A-B: render only these frames (the caller writes done.json)")
a.add_argument("--shots", required=True, help="shotplan.json")
a.add_argument("--continuity", required=True, help="continuity.json")
a.add_argument("--check-only", action="store_true")
args = a.parse_args(sys.argv[sys.argv.index("--") + 1:])

SCRIPT = json.loads(Path(args.script).read_text(encoding="utf-8-sig"))
TIMING = json.loads(Path(args.timing).read_text(encoding="utf-8"))
FPS = args.fps
PLAN = json.loads(Path(args.shots).read_text(encoding="utf-8-sig"))
BIBLE = json.loads(Path(args.continuity).read_text(encoding="utf-8-sig"))
SEGS = TIMING["segments"]
TOTAL = TIMING.get("total_s") or sum(s["fit_s"] for s in SEGS)
N_FRAMES = int(math.ceil(TOTAL * FPS)) + 2


def seg_t(i):
    """(start, length) in seconds of act i (0..2); extra segments are folded into the last act."""
    i = min(i, len(SEGS) - 1)
    if i == 2 and len(SEGS) > 3:
        return SEGS[2]["start_s"], TOTAL - SEGS[2]["start_s"]
    return SEGS[i]["start_s"], SEGS[i]["fit_s"]


def F(t):
    """Frame of a time in seconds (frame 1 = t 0)."""
    return 1 + round(t * FPS)


def at(act, frac):
    s, d = seg_t(act)
    return F(s + d * frac)


def labels(i):
    segs = SCRIPT.get("segments", [])
    return [str(x) for x in (segs[i].get("on_screen") or [])] if i < len(segs) else []


def lab(i, k, default):
    ls = labels(i)
    return ls[k] if k < len(ls) and ls[k].strip() else default


# ------------------------------------------------------------------ scene setup
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
W, H = (int(v) for v in args.size.lower().split("x"))
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, N_FRAMES
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = args.samples
try:
    scene.eevee.use_raytracing = False
except AttributeError:
    pass
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scene.render.image_settings.media_type = "IMAGE"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
world = scene.world or bpy.data.worlds.new("w")
scene.world = world
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.03, 0.035, 0.05, 1)
bg.inputs[1].default_value = 1.0


def lin(hexs):
    hexs = hexs.lstrip("#")
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def solid(name, hexs, rough=0.7, metal=0.0, emit=None, emit_s=0.0):
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = lin(hexs)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = lin(emit)
        p.inputs["Emission Strength"].default_value = emit_s
    return m


def glow(name, hexs, strength=4.0, alpha=1.0, fade=False):
    """Emission material; with fade=True its "alpha" Value node can be keyed (0 hidden .. 1 full)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = lin(hexs)
    em.inputs[1].default_value = strength
    if not fade:
        nt.links.new(em.outputs[0], out.inputs[0])
        return m
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    v = nt.nodes.new("ShaderNodeValue")
    v.name = "alpha"
    v.outputs[0].default_value = alpha
    nt.links.new(v.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    return m


def key_alpha(m, pairs):
    for f, v in pairs:
        m.node_tree.nodes["alpha"].outputs[0].default_value = v
        m.node_tree.keyframe_insert('nodes["alpha"].outputs[0].default_value', frame=f)


def key_value(m, node, pairs):
    for f, v in pairs:
        m.node_tree.nodes[node].outputs[0].default_value = v
        m.node_tree.keyframe_insert(f'nodes["{node}"].outputs[0].default_value', frame=f)


def box(name, size, loc, mat, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = bevel, 2
    o.data.materials.append(mat)
    return o


def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def sphere(name, r, loc, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def plane(name, size, loc, rot, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o


def key_scale(o, pairs, interp=None):
    for f, s in pairs:
        o.scale = (s, s, s) if isinstance(s, (int, float)) else s
        o.keyframe_insert("scale", frame=f)
    if interp:
        set_interp(o, interp)


def set_interp(idblock, interp, easing=None):
    from bpy_extras import anim_utils
    ad = idblock.animation_data
    if not ad or not ad.action:
        return
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            if easing:
                kp.easing = easing


# ------------------------------------------------------------------ the room
RW, RD, RH = 3.4, 4.6, 2.6          # width (x -1.7..1.7), depth (y -1..3.6), height
X0, X1, Y0, Y1 = -RW / 2, RW / 2, -1.0, 3.6
wall_m = solid("wall", "#4A5262", 0.9)
wall_front_m = solid("wall_front", "#525B6C", 0.9)
floor_m = solid("floor", "#6B4A30", 0.45)
ceil_m = solid("ceiling", "#6A7280", 0.95)
box("floor", (RW, RD, 0.05), (0, (Y0 + Y1) / 2, -0.025), floor_m, 0)
box("ceiling", (RW, RD, 0.05), (0, (Y0 + Y1) / 2, RH + 0.025), ceil_m, 0)
box("wall_L", (0.05, RD, RH), (X0 - 0.025, (Y0 + Y1) / 2, RH / 2), wall_m, 0)
box("wall_R", (0.05, RD, RH), (X1 + 0.025, (Y0 + Y1) / 2, RH / 2), wall_m, 0)
box("wall_F", (RW, 0.05, RH), (0, Y1 + 0.025, RH / 2), wall_front_m, 0)
box("wall_B", (RW, 0.05, RH), (0, Y0 - 0.025, RH / 2), wall_m, 0)
skirt = solid("skirting", "#2C3038", 0.6)
box("skirt_L", (0.02, RD, 0.08), (X0 + 0.01, (Y0 + Y1) / 2, 0.04), skirt, 0)
box("skirt_R", (0.02, RD, 0.08), (X1 - 0.01, (Y0 + Y1) / 2, 0.04), skirt, 0)
box("skirt_F", (RW, 0.02, 0.08), (0, Y1 - 0.01, 0.04), skirt, 0)
# floor boards: thin dark lines
gap_m = solid("gap", "#3B2819", 0.6)
for i in range(1, 14):
    x = X0 + i * RW / 14
    box(f"board_{i}", (0.008, RD, 0.004), (x, (Y0 + Y1) / 2, 0.002), gap_m, 0)
# rug
rug = cyl("rug", 1.0, 0.01, (0, 1.9, 0.006), solid("rug", "#2E3A4A", 1.0), verts=64)
rug.scale = (1.15, 0.85, 1)
# door on the right wall
box("door", (0.03, 0.9, 2.05), (X1 - 0.015, 0.2, 1.025), solid("door", "#6E5A46", 0.6), 0.005)
box("handle", (0.05, 0.12, 0.03), (X1 - 0.05, -0.12, 1.0), solid("metal", "#B8BCC4", 0.3, 0.9), 0.005)
# ceiling light panel
box("ceiling_lamp", (0.6, 0.4, 0.03), (0, -0.35, RH - 0.02), solid("lamp", "#FFFFFF", 0.5, 0, "#FFE7C4", 1.6), 0)
# a framed poster on the front wall
box("poster", (0.62, 0.02, 0.82), (1.1, Y1 - 0.02, 1.75), solid("frame", "#1C1F26", 0.5), 0.005)
box("poster_art", (0.54, 0.01, 0.74), (1.1, Y1 - 0.035, 1.75), solid("art", "#C9643F", 0.8, 0, "#C9643F", 0.15), 0)
# shelf with a few records/books on the left of the front wall
box("shelf", (0.7, 0.22, 0.03), (-1.1, Y1 - 0.11, 1.75), solid("shelf", "#5A4330", 0.6), 0.004)
for k, c in enumerate(("#B83B3B", "#E0B341", "#3B7FB8", "#DDDDDD", "#4FA36B")):
    box(f"book_{k}", (0.05, 0.18, 0.26 - 0.02 * (k % 3)), (-1.35 + 0.07 * k, Y1 - 0.12, 1.9 - 0.01 * (k % 3)),
        solid(f"book{k}", c, 0.7), 0.003)

# ------------------------------------------------------------------ the studio corner
dark = solid("desk", "#1E1F23", 0.5)
wood = solid("desktop", "#3B2C22", 0.4)
DESK_Y = 3.2
box("desk_top", (2.0, 0.75, 0.04), (0, DESK_Y, 0.74), wood, 0.006)
for sx in (-0.95, 0.95):
    box(f"desk_leg_{sx}", (0.05, 0.7, 0.72), (sx, DESK_Y, 0.36), dark, 0.004)
mon_m = solid("monitor", "#151517", 0.45)
cone_m = solid("cone", "#2A2B30", 0.35, 0.2)
ring_m = solid("cone_ring", "#9AA0A8", 0.3, 0.8)
MON = {}
for side, mx in (("L", -0.72), ("R", 0.72)):
    box(f"stand_{side}", (0.16, 0.16, 0.14), (mx, DESK_Y + 0.05, 0.83), dark, 0.004)
    body = box(f"monitor_{side}", (0.22, 0.26, 0.34), (mx, DESK_Y + 0.05, 1.07), mon_m, 0.012)
    body.rotation_euler = (0, 0, math.radians(-12 if side == "L" else 12))
    front = DESK_Y + 0.05 - 0.131
    woofer = cyl(f"woofer_{side}", 0.075, 0.012, (mx, front, 1.0), cone_m, (math.radians(90), 0, 0))
    tweet = cyl(f"tweeter_{side}", 0.03, 0.012, (mx, front, 1.17), cone_m, (math.radians(90), 0, 0))
    for c, rr, z in ((woofer, 0.08, 1.0), (tweet, 0.034, 1.17)):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.006, location=(mx, front - 0.004, z),
                                         rotation=(math.radians(90), 0, 0))
        bpy.context.active_object.data.materials.append(ring_m)
    MON[side] = Vector((mx, front - 0.02, 1.1))
# computer screen with a DAW on it
box("screen_stand", (0.06, 0.06, 0.22), (0, DESK_Y + 0.15, 0.87), dark, 0.004)
box("screen", (0.78, 0.035, 0.44), (0, DESK_Y + 0.15, 1.17), solid("screen_frame", "#0D0E10", 0.4), 0.008)
box("screen_glass", (0.74, 0.01, 0.40), (0, DESK_Y + 0.13, 1.17), solid("screen_ui", "#101826", 0.3, 0, "#13203A", 2.0), 0)
for k, (c, w) in enumerate((("#FF9F1C", 0.5), ("#4FD1A5", 0.34), ("#6AA9FF", 0.58), ("#FF6B6B", 0.26), ("#4FD1A5", 0.44))):
    box(f"track_{k}", (w, 0.004, 0.035), (-0.3 + w / 2, DESK_Y + 0.122, 1.31 - k * 0.065),
        glow(f"trk{k}", c, 2.2), 0)
# MIDI keyboard
box("keys_body", (0.9, 0.22, 0.05), (0, DESK_Y - 0.22, 0.785), solid("keys_body", "#202227", 0.5), 0.006)
box("keys_white", (0.82, 0.13, 0.012), (0, DESK_Y - 0.25, 0.815), solid("white_keys", "#EDEDED", 0.4), 0)
blk = solid("black_keys", "#0A0A0A", 0.4)
for k in range(24):
    if k % 7 in (2, 6):
        continue
    box(f"bk_{k}", (0.014, 0.075, 0.012), (-0.39 + k * 0.0343, DESK_Y - 0.225, 0.826), blk, 0)
# chair
chair = solid("chair", "#26282E", 0.6)
CH = Vector((0.95, 2.05, 0))
cyl("chair_seat", 0.25, 0.08, (CH.x, CH.y, 0.5), chair)
box("chair_back", (0.06, 0.46, 0.5), (CH.x + 0.27, CH.y, 0.85), chair, 0.03)
cyl("chair_post", 0.03, 0.45, (CH.x, CH.y, 0.24), solid("chrome", "#9DA2AA", 0.25, 1.0))
for k in range(5):
    ang = k * 2 * math.pi / 5
    o = box(f"chair_foot_{k}", (0.32, 0.04, 0.03), (CH.x + 0.16 * math.cos(ang), CH.y + 0.16 * math.sin(ang), 0.04), chair, 0.005)
    o.rotation_euler = (0, 0, ang)
# mic on a stand at the listening spot
metal = solid("mic_metal", "#B9BDC5", 0.25, 1.0)
MIC = Vector((0.0, 2.35, 1.22))
cyl("mic_base", 0.14, 0.02, (MIC.x, MIC.y, 0.01), dark)
cyl("mic_pole", 0.012, 1.1, (MIC.x, MIC.y, 0.56), metal)
cyl("mic_body", 0.03, 0.17, (MIC.x, MIC.y + 0.06, MIC.z), solid("mic_body", "#2B2D33", 0.35, 0.6), (math.radians(90), 0, 0))
sphere("mic_grille", 0.036, (MIC.x, MIC.y + 0.15, MIC.z), solid("grille", "#8E939B", 0.4, 0.9))
MIC_TIP = Vector((MIC.x, MIC.y + 0.17, MIC.z))

# lights
bpy.ops.object.light_add(type="AREA", location=(0, 1.6, RH - 0.06))
L = bpy.context.active_object
L.data.energy, L.data.size, L.data.color = 320, 1.4, (1.0, 0.92, 0.82)
bpy.ops.object.light_add(type="AREA", location=(0, 0.0, 2.0), rotation=(math.radians(-70), 0, 0))
F_ = bpy.context.active_object
F_.data.energy, F_.data.size, F_.data.color = 90, 2.5, (0.75, 0.82, 1.0)
bpy.ops.object.light_add(type="POINT", location=(-1.2, 3.3, 1.5))
lamp = bpy.context.active_object
lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 25, (1.0, 0.75, 0.5), 0.2

# ------------------------------------------------------------------ text labels (face the camera)
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 16
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = 36 * 1.25
target = bpy.data.objects.new("cam_target", None)
scene.collection.objects.link(target)
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"

plate_m = solid("plate", "#0B0F18", 0.8)


def label(text, loc, colour, frames, size=0.11):
    """A bold word in the room, facing the camera, popping in at frames[0] and out at frames[1]."""
    cu = bpy.data.curves.new(f"lab_{text}", "FONT")
    cu.body = text
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = size
    cu.extrude = 0.004
    o = bpy.data.objects.new(f"lab_{text}", cu)
    scene.collection.objects.link(o)
    o.location = loc
    o.data.materials.append(glow(f"labm_{text}", colour, 3.0))
    tr = o.constraints.new("COPY_ROTATION")   # flat to the screen and upright (TRACK_TO rolled labels near the edges)
    tr.target = cam
    bpy.context.view_layer.update()
    w, h = o.dimensions.x, o.dimensions.y
    p = plane(f"plate_{text}", (w + size * 0.9, h + size * 0.7), (0, 0, -0.012), (0, 0, 0), plate_m)
    p.parent = o
    p.location = (0, 0, -0.012)
    f_in, f_out = frames
    pairs = [(1, 0.0), (max(1, f_in), 0.0), (f_in + 6, 1.0)]
    if f_out:
        pairs += [(f_out - 5, 1.0), (f_out, 0.0)]
    key_scale(o, pairs)
    set_interp(o, "BACK", "EASE_OUT")
    return o


def tube(name, pts, colour, radius=0.014, strength=5.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (v.x, v.y, v.z, 1)
    o = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(o)
    m = glow(f"{name}_m", colour, strength, 1.0, fade=True)
    o.data.materials.append(m)
    return o, m


def draw_on(o, f0, f1):
    o.data.bevel_factor_end = 0.0
    o.data.keyframe_insert("bevel_factor_end", frame=1)
    o.data.keyframe_insert("bevel_factor_end", frame=f0)
    o.data.bevel_factor_end = 1.0
    o.data.keyframe_insert("bevel_factor_end", frame=f1)


def pulse(name, pts, colour, f0, speed, stop_at=None):
    """A bright ball travelling along pts at speed m/s from frame f0; hidden before and after."""
    m = glow(f"{name}_m", colour, 12.0)
    o = sphere(name, 0.06, pts[0], m)
    legs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    t = 0.0
    o.location = pts[0]
    o.keyframe_insert("location", frame=f0)
    for a_, b_ in legs:
        t += (b_ - a_).length / speed
        o.location = b_
        o.keyframe_insert("location", frame=f0 + round(t * FPS))
    end = f0 + round(t * FPS)
    set_interp(o, "LINEAR")
    for f, s in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (end, 1.0), (end + 3, 0.0)):
        o.scale = (s, s, s)
        o.keyframe_insert("scale", frame=max(1, f))
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(o.animation_data.action, o.animation_data.action_slot)
    for fc in cb.fcurves:
        if fc.data_path == "scale":
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    return end


def ring(name, centre, colour, f0, speed, r_max, thick=0.012, strength=4.0, alpha0=0.9):
    """A horizontal ring of sound growing from centre at speed m/s; walls hide what passes them."""
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=thick, location=centre,
                                     major_segments=96, minor_segments=8)
    o = bpy.context.active_object
    o.name = name
    m = glow(f"{name}_m", colour, strength, 0.0, fade=True)
    o.data.materials.append(m)
    f1 = f0 + round(r_max / speed * FPS)
    for f, s in ((1, 0.001), (f0, 0.001), (f1, r_max)):
        o.scale = (s, s, 1.0)
        o.keyframe_insert("scale", frame=f)
    set_interp(o, "LINEAR")
    key_alpha(m, [(1, 0.0), (f0, 0.0), (f0 + 1, alpha0), (f1 - round(0.35 * FPS), alpha0 * 0.55), (f1, 0.0)])
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(m.node_tree.animation_data.action, m.node_tree.animation_data.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return o, m


# ------------------------------------------------------------------ geometry of the sound paths
SRC = MON["L"] + Vector((0, 0, 0.07))
mirror = Vector((2 * X0 - MIC_TIP.x, MIC_TIP.y, MIC_TIP.z))
t_hit = (X0 - SRC.x) / (mirror.x - SRC.x)
REF = SRC.lerp(mirror, t_hit)
REF.x = X0 + 0.03
SRC_R = MON["R"] + Vector((0, 0, 0.07))
mirror_r = Vector((2 * X1 - MIC_TIP.x, MIC_TIP.y, MIC_TIP.z))
REF_R = SRC_R.lerp(mirror_r, (X1 - SRC_R.x) / (mirror_r.x - SRC_R.x))
REF_R.x = X1 - 0.03
MINT, CORAL, AMBER, BLUE, INK = "#4FD1A5", "#FF6B6B", "#FF9F1C", "#6AA9FF", "#F4F1EA"
SPEED = 1.6                       # m/s on screen: slowed down a lot so the delay can be seen

# ---- act 1: reflections
s0, d0 = seg_t(0)
direct, direct_m = tube("direct_path", [SRC, MIC_TIP], MINT, 0.018, 4.5)
reflect, reflect_m = tube("reflect_path", [SRC, REF, MIC_TIP], CORAL, 0.018, 4.5)
reflect_r, reflect_r_m = tube("reflect_path_r", [SRC_R, REF_R, MIC_TIP], CORAL, 0.009, 3.0)
draw_on(direct, at(0, 0.10), at(0, 0.22))
draw_on(reflect, at(0, 0.24), at(0, 0.48))
draw_on(reflect_r, at(0, 0.55), at(0, 0.75))
key_alpha(reflect_r_m, [(1, 0.55)])
for k in range(3):
    f = at(0, 0.08 + 0.27 * k)
    ring(f"ring1_{k}", SRC, AMBER, f, SPEED * 1.4, 4.6, 0.010, 4.0, 0.85)
    pulse(f"pd_{k}", [SRC, MIC_TIP], MINT, f + 2, SPEED)
    pulse(f"pr_{k}", [SRC, REF, MIC_TIP], CORAL, f + 2, SPEED)
# a flash on the wall where the reflection happens
flash_m = glow("wall_flash_m", CORAL, 6.0, 0.0, fade=True)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.22, fill_type="NGON", location=(X0 + 0.006, REF.y, REF.z),
                                  rotation=(0, math.radians(90), 0))
flash = bpy.context.active_object
flash.data.materials.append(flash_m)
hit_t = (REF - SRC).length / SPEED
fl = []
for k in range(3):
    f = at(0, 0.08 + 0.27 * k) + 2 + round(hit_t * FPS)
    fl += [(f - 2, 0.0), (f, 0.9), (f + 9, 0.0)]
key_alpha(flash_m, [(1, 0.0)] + fl)
# the tubes step back while act 2 plays, come back for act 3
for m, v in ((direct_m, 1.0), (reflect_m, 1.0), (reflect_r_m, 0.55)):
    key_alpha(m, [(at(0, 0.97), v), (at(1, 0.06), 0.0), (at(2, 0.02), 0.0), (at(2, 0.12), v)])

# ---- act 2: bass build-up in the corner
CORNER = Vector((X0 + 0.02, Y1 - 0.02, 0))
# floor overlay: pressure of a room mode, strong in the corners and weak in the middle
fo_m = bpy.data.materials.new("mode_floor")
nt = fo_m.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
tcn = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tcn.outputs["Generated"], sep.inputs[0])


def math_node(op, a_in, b_val=None, b_in=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    nt.links.new(a_in, n.inputs[0])
    if b_in is not None:
        nt.links.new(b_in, n.inputs[1])
    elif b_val is not None:
        n.inputs[1].default_value = b_val
    return n.outputs[0]


cx = math_node("ABSOLUTE", math_node("COSINE", math_node("MULTIPLY", sep.outputs[0], math.pi)))
cy = math_node("ABSOLUTE", math_node("COSINE", math_node("MULTIPLY", sep.outputs[1], math.pi)))
pat = math_node("POWER", math_node("MULTIPLY", cx, b_in=cy), 1.6)
even = nt.nodes.new("ShaderNodeValue")
even.name = "even"
amp = nt.nodes.new("ShaderNodeValue")
amp.name = "amp"
vis = nt.nodes.new("ShaderNodeValue")
vis.name = "alpha"
mixv = nt.nodes.new("ShaderNodeMix")
mixv.data_type = "FLOAT"
nt.links.new(even.outputs[0], mixv.inputs["Factor"])
nt.links.new(pat, mixv.inputs["A"])
mixv.inputs["B"].default_value = 0.32
val = math_node("MULTIPLY", mixv.outputs["Result"], b_in=amp.outputs[0])
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = lin(BLUE)
ramp.color_ramp.elements[1].color = lin(CORAL)
mid = ramp.color_ramp.elements.new(0.55)
mid.color = lin(AMBER)
nt.links.new(val, ramp.inputs[0])
em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(ramp.outputs[0], em.inputs[0])
nt.links.new(math_node("ADD", math_node("MULTIPLY", val, 5.0), 0.4), em.inputs[1])
tr = nt.nodes.new("ShaderNodeBsdfTransparent")
mx = nt.nodes.new("ShaderNodeMixShader")
fac = math_node("MULTIPLY", math_node("ADD", math_node("MULTIPLY", val, 0.8), 0.12), b_in=vis.outputs[0])
nt.links.new(fac, mx.inputs[0])
nt.links.new(tr.outputs[0], mx.inputs[1])
nt.links.new(em.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs[0])
fo_m.surface_render_method = "BLENDED"
floor_ov = plane("mode_floor", (RW - 0.04, Y1 - (-0.2) - 0.04), (0, (Y1 - 0.2) / 2, 0.012), (0, 0, 0), fo_m)
s1, d1 = seg_t(1)
s2, d2 = seg_t(2)
key_value(fo_m, "alpha", [(1, 0.0), (at(1, 0.02), 0.0), (at(1, 0.15), 1.0), (N_FRAMES, 1.0)])
key_value(fo_m, "even", [(1, 0.0), (at(2, 0.55), 0.0), (at(2, 0.90), 1.0)])
amp_pairs = []
f = at(1, 0.02)
while f <= N_FRAMES:
    t = (f - 1) / FPS
    level = 0.55 + 0.45 * abs(math.sin(2 * math.pi * 0.9 * (t - s1)))
    if f >= at(2, 0.55):
        level *= max(0.45, 1 - 0.55 * min(1.0, (f - at(2, 0.55)) / max(1, at(2, 0.90) - at(2, 0.55))))
    amp_pairs.append((f, level))
    f += 3
key_value(fo_m, "amp", amp_pairs)

# standing wave between the side walls: antinodes at the walls, a node in the middle
n = 64
verts, faces = [], []
for i in range(n + 1):
    x = X0 + 0.03 + (RW - 0.06) * i / n
    verts += [(x, 0, -0.025), (x, 0, 0.025)]
for i in range(n):
    faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
me = bpy.data.meshes.new("standing")
me.from_pydata(verts, [], faces)
sw = bpy.data.objects.new("standing_wave", me)
scene.collection.objects.link(sw)
sw.location = (0, 2.75, 1.45)
sw_m = glow("standing_m", BLUE, 6.0, 0.0, fade=True)
sw.data.materials.append(sw_m)
sw.shape_key_add(name="basis")
up = sw.shape_key_add(name="up")
for i in range(n + 1):
    x = X0 + 0.03 + (RW - 0.06) * i / n
    dz = 0.45 * math.cos(math.pi * (x - X0) / RW)
    for j in (0, 1):
        up.data[2 * i + j].co.z += dz
up.slider_min = -1.0
f = at(1, 0.05)
while f <= at(2, 0.9):
    t = (f - 1) / FPS
    damp = 1.0 if f < at(2, 0.50) else max(0.0, 1 - (f - at(2, 0.50)) / max(1, at(2, 0.85) - at(2, 0.50)))
    up.value = math.sin(2 * math.pi * 0.8 * (t - s1)) * damp
    up.keyframe_insert("value", frame=f)
    f += 2
key_alpha(sw_m, [(1, 0.0), (at(1, 0.04), 0.0), (at(1, 0.14), 0.9), (at(2, 0.70), 0.9), (at(2, 0.95), 0.0)])
# slow, wide bass rings from both monitors
for k in range(3):
    ring(f"ring2_{k}", SRC - Vector((0, 0, 0.35)), BLUE, at(1, 0.03 + 0.3 * k), SPEED * 1.1, 3.2, 0.022, 3.0, 0.45)
# the corner glows: a column of light up the corner and a warm light
cg_m = glow("corner_m", CORAL, 9.0, 0.0, fade=True)
col = cyl("corner_glow", 0.06, 1.7, (CORNER.x + 0.04, CORNER.y - 0.04, 0.85), cg_m, verts=16)   # stops under the title band
ball_m = glow("corner_ball_m", CORAL, 7.0, 0.0, fade=True)
ball = sphere("corner_ball", 0.32, (CORNER.x + 0.18, CORNER.y - 0.18, 0.22), ball_m)
bpy.ops.object.light_add(type="POINT", location=(CORNER.x + 0.3, CORNER.y - 0.3, 0.5))
cl = bpy.context.active_object
cl.data.color, cl.data.shadow_soft_size = (1.0, 0.42, 0.38), 0.3
pairs_c, pairs_b, pairs_l = [(1, 0.0)], [(1, 0.0)], [(1, 0.0)]
f = at(1, 0.15)
while f <= N_FRAMES:
    t = (f - 1) / FPS
    beat = 0.6 + 0.4 * abs(math.sin(2 * math.pi * 0.9 * (t - s1)))
    grow = min(1.0, (f - at(1, 0.15)) / max(1, at(1, 0.6) - at(1, 0.15)))
    fade = 1.0 if f < at(2, 0.55) else max(0.08, 1 - (f - at(2, 0.55)) / max(1, at(2, 0.9) - at(2, 0.55)))
    pairs_c.append((f, 0.85 * beat * grow * fade))
    pairs_b.append((f, 0.55 * beat * grow * fade))
    pairs_l.append((f, 140 * beat * grow * fade))
    f += 3
key_alpha(cg_m, pairs_c)
key_alpha(ball_m, pairs_b)
for f, v in pairs_l:
    cl.data.energy = v
    cl.data.keyframe_insert("energy", frame=f)

# ---- act 3: panels and bass traps
foam_m = solid("foam", "#2F3440", 1.0)
foam_tip = solid("foam_tip", "#3D4454", 1.0)
panels = []
for side, ref in (("L", REF), ("R", REF_R)):
    sx = 1 if side == "L" else -1
    p = box(f"panel_{side}", (0.10, 0.62, 1.0), (ref.x + sx * 0.05, ref.y, ref.z + 0.05), foam_m, 0.02)
    for r in range(5):                     # wedge ridges on the face
        box(f"panel_{side}_ridge{r}", (0.03, 0.6, 0.06), (ref.x + sx * 0.11, ref.y, ref.z - 0.35 + r * 0.2),
            foam_tip, 0.01).parent = None
    panels.append(p)
ridges = [o for o in bpy.data.objects if "_ridge" in o.name]
for o in ridges:
    side = "L" if "panel_L" in o.name else "R"
    o.parent = bpy.data.objects[f"panel_{side}"]
    o.matrix_parent_inverse = o.parent.matrix_world.inverted()
for k, p in enumerate(panels):
    sx = 1 if k == 0 else -1
    home = p.location.copy()
    p.location = home + Vector((-sx * 0.9, 0, 0))
    p.keyframe_insert("location", frame=1)
    p.keyframe_insert("location", frame=at(2, 0.04 + 0.08 * k))
    p.location = home
    p.keyframe_insert("location", frame=at(2, 0.18 + 0.08 * k))
    key_scale(p, [(1, 0.0), (at(2, 0.04 + 0.08 * k) - 1, 0.0), (at(2, 0.04 + 0.08 * k), 1.0)])
    set_interp(p, "BACK", "EASE_OUT")
# a ceiling cloud over the listening spot
cloud = box("cloud", (1.1, 0.8, 0.08), (0, 2.6, RH - 0.25), foam_m, 0.02)
key_scale(cloud, [(1, 0.0), (at(2, 0.47), 0.0), (at(2, 0.57), 1.0)])
set_interp(cloud, "BACK", "EASE_OUT")
# bass traps: triangular columns rising in both front corners
trap_m = solid("trap", "#4A3A5A", 1.0)
for side, (cxx, sgn) in (("L", (X0, 1)), ("R", (X1, -1))):
    me = bpy.data.meshes.new(f"trap_{side}")
    s = 0.55
    base = [(cxx, Y1, 0), (cxx + sgn * s, Y1, 0), (cxx, Y1 - s, 0)]
    vs = base + [(x, y, RH) for x, y, _ in base]
    fs = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
    me.from_pydata(vs, [], fs)
    me.update()
    o = bpy.data.objects.new(f"trap_{side}", me)
    scene.collection.objects.link(o)
    o.data.materials.append(trap_m)
    if sgn < 0:
        bpy.context.view_layer.objects.active = o
    f_up = at(2, 0.50 + 0.08 * (side == "R"))
    o.scale = (1, 1, 0.0)
    o.keyframe_insert("scale", frame=1)
    o.keyframe_insert("scale", frame=f_up)
    o.scale = (1, 1, 1)
    o.keyframe_insert("scale", frame=f_up + round(0.6 * FPS))
    set_interp(o, "BACK", "EASE_OUT")
# the reflection now dies in the panel: the pulse stops there, the panel flashes and the path fades
for k in range(3):
    f = at(2, (0.12, 0.27, 0.62)[k])
    ring(f"ring3_{k}", SRC, MINT, f, SPEED * 1.4, 4.4, 0.010, 3.0, 0.6)
    pulse(f"pd3_{k}", [SRC, MIC_TIP], MINT, f + 2, SPEED)
    end = pulse(f"pr3_{k}", [SRC, REF], CORAL, f + 2, SPEED)
    pm = glow(f"absorb_{k}_m", MINT, 5.0, 0.0, fade=True)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.3, fill_type="NGON", location=(REF.x + 0.12 + 0.01 * k, REF.y, REF.z),
                                      rotation=(0, math.radians(90), 0))
    bpy.context.active_object.data.materials.append(pm)
    key_alpha(pm, [(1, 0.0), (end - 1, 0.0), (end + 1, 0.7), (end + 14, 0.0)])
key_alpha(reflect_m, [(at(2, 0.20), 1.0), (at(2, 0.42), 0.12)])
key_alpha(reflect_r_m, [(at(2, 0.30), 0.55), (at(2, 0.50), 0.08)])
key_alpha(flash_m, [(at(2, 0.0), 0.0)])

# ------------------------------------------------------------------ camera: the shots of shotplan.json
SEG_INDEX = {g["id"]: i for i, g in enumerate(PLAN["segments"])}
PAL = {**BIBLE["palette"]}
LB = BIBLE["labels"]
SAFE_X, SAFE_Y = LB["safe_area"]["x"], LB["safe_area"]["y"]
SENSOR_H = cam_data.sensor_height
ANCHORS = {
    "direct_mid": (SRC + MIC_TIP) / 2 + Vector((0.05, -0.1, 0.28)),
    "reflection_mid": REF * 0.55 + MIC_TIP * 0.45 + Vector((0.0, -0.15, 0.32)),
    "wave_top": Vector((0.45, 2.15, 0.95)),
    "corner": Vector((CORNER.x + 0.33, CORNER.y - 0.95, 0.86)),
    "panel": Vector((REF.x + 0.3, REF.y - 0.15, REF.z + 0.75)),
    "trap_right": Vector((X1 - 0.5, Y1 - 0.75, 0.55)),
}


def shot_frames(sh):
    """First and last frame of a shot: its span of its segment, the next shot starts on the following frame."""
    i = SEG_INDEX[sh["segment"]]
    return at(i, sh["span"][0]), at(i, sh["span"][1])


SHOTS = []
for k, sh in enumerate(PLAN["shots"]):
    f0, f1 = shot_frames(sh)
    if k == 0:
        f0 = 1
    SHOTS.append({**sh, "f0": f0, "f1": f1})
for k in range(len(SHOTS) - 1):
    SHOTS[k]["f1"] = SHOTS[k + 1]["f0"] - 1
SHOTS[-1]["f1"] = N_FRAMES

target.location = (0, 3.0, 1.0)
for sh in SHOTS:
    c = sh["camera"]
    for f, loc, look in ((sh["f0"], c["from"], c["look_from"]), (sh["f1"], c["to"], c["look_to"])):
        cam.location, target.location = loc, look
        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam_data.lens = sh["lens_mm"]
        cam_data.keyframe_insert("lens", frame=f)
for ob in (cam, target):
    set_interp(ob, "BEZIER", "EASE_IN_OUT")
set_interp(cam_data, "CONSTANT")
# a hard cut: hold the last pose of a shot until its final frame, jump on the next one
from bpy_extras import anim_utils  # noqa: E402
cut_frames = {sh["f1"] for sh in SHOTS[:-1]}
for ob in (cam, target):
    cb = anim_utils.action_get_channelbag_for_slot(ob.animation_data.action, ob.animation_data.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in cut_frames:
                kp.interpolation = "CONSTANT"


from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

PROPS = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split("_")[0] in
         ("mic", "chair", "keys", "desk", "screen", "stand", "monitor", "bk", "woofer", "tweeter")]
SOLID = {"desk", "keys", "monitor", "stand", "screen", "mic", "chair", "wall", "panel", "trap", "cloud", "shelf", "book", "door", "poster"}
BRIGHT = [bpy.data.objects[n] for n in ("ceiling_lamp", "cloud", "corner_glow", "standing_wave") if n in bpy.data.objects]


def proj(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    mw = oe.matrix_world
    if max(oe.dimensions) < 1e-4 or min(abs(x) for x in mw.to_scale()) < 1e-3:
        return []
    return [world_to_camera_view(scene, cam, mw @ Vector(v)) for v in oe.bound_box]



def shot_label(sh, spec):
    seg, idx = spec["slot"]
    texts = labels(SEG_INDEX[seg])
    text = (texts[idx] if idx < len(texts) else "").strip()
    if not text:
        return None
    anchor = ANCHORS[spec["anchor"]]
    c = sh["camera"]
    mid = (Vector(c["from"]) + Vector(c["to"])) / 2
    d = (anchor - mid).length
    frame_h = d * SENSOR_H / sh["lens_mm"]
    size = LB["min_height_frac"] * 1.35 * frame_h / 0.72      # cap height is about 0.72 of the font size
    colour = PAL.get(spec["colour"], PAL["label_text"])
    o = label(text, anchor, colour, (sh["f0"] + 6, sh["f1"] + 1), size)
    cb = anim_utils.action_get_channelbag_for_slot(o.animation_data.action, o.animation_data.action_slot)
    for fc in cb.fcurves:                      # gone on the cut, never shrinking on screen
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) >= sh["f1"] - 5:
                kp.interpolation = "CONSTANT"
    fit_label(o, sh)
    return {"shot": sh["id"], "text": text, "object": o.name}


def fit_label(o, sh):
    """Size the label to the bible's height on this shot's camera and slide it into the safe area (measured at the
    middle frame, where the check reads it). Font size, plate and position move together."""
    mid_f = (sh["f0"] + sh["f1"]) // 2
    want = LB["min_height_frac"] * 1.2
    for _ in range(3):
        scene.frame_set(mid_f)
        pts = proj(o)
        if not pts:
            return
        xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
        h, w = max(ys) - min(ys), max(xs) - min(xs)
        k = want / max(h, 1e-4)
        k = min(k, (SAFE_X[1] - SAFE_X[0]) * 0.9 / max(w * k, 1e-4) * k)      # never wider than the safe area
        o.data.size *= k
        for ch in o.children:
            ch.scale = (ch.scale[0] * k, ch.scale[1] * k, 1)
            ch.location = ch.location * k
        dx = dy = 0.0
        for fr in (sh["f0"] + 8, mid_f, sh["f1"]):          # the safe area holds for the whole shot
            scene.frame_set(fr)
            pts = proj(o)
            xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
            ddx = max(0.0, SAFE_X[0] - min(xs)) - max(0.0, max(xs) - SAFE_X[1])
            ddy = max(0.0, SAFE_Y[0] - min(ys)) - max(0.0, max(ys) - SAFE_Y[1])
            dx = ddx if abs(ddx) > abs(dx) else dx
            dy = ddy if abs(ddy) > abs(dy) else dy
        scene.frame_set(mid_f)
        pts = proj(o)
        if abs(dx) < 1e-3 and abs(dy) < 1e-3 and abs(k - 1) < 0.03:
            return
        depth = sum(p.z for p in pts) / len(pts)
        frame_h = depth * SENSOR_H / cam_data.lens
        frame_w = frame_h * W / H
        m = cam.matrix_world.to_3x3()
        o.location = o.location + m.col[0] * (dx * frame_w * 1.05) - m.col[1] * (dy * frame_h * 1.05)


LABELS = [x for sh in SHOTS for spec in sh.get("labels", []) for x in [shot_label(sh, spec)] if x]

# ------------------------------------------------------------------ checks of the continuity bible, on the camera
def check_shot(sh):
    out_ = {"shot": sh["id"], "frames": [sh["f0"], sh["f1"]], "problems": [], "labels": []}
    for f in (sh["f0"], (sh["f0"] + sh["f1"]) // 2, sh["f1"]):
        scene.frame_set(f)
        for o in PROPS:
            pts = proj(o)
            inside = [p for p in pts if p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1]
            if inside and min(p.z for p in inside) < BIBLE["camera"]["min_prop_distance_m"]:
                out_["problems"].append(f"frame {f}: {o.name} is {min(p.z for p in inside):.2f} m from the camera")
        mic = [p for n in ("mic_pole", "mic_base", "mic_grille") for p in proj(bpy.data.objects[n])]
        mic_in = [p for p in mic if p.z > 0]
        head = world_to_camera_view(scene, cam, bpy.data.objects["mic_grille"].matrix_world.translation)
        if mic_in and head.z > 0 and 0 <= head.x <= 1 and 0 <= head.y <= 1:      # only when the mic is in the frame
            ys_ = [min(1.0, max(0.0, p.y)) for p in mic_in]
            mh = max(ys_) - min(ys_)
            if mh > BIBLE["camera"]["max_mic_stand_height_frac"]:
                out_["problems"].append(f"frame {f}: the mic stand is {mh:.2f} of the frame high")
        for o in BRIGHT:
            pts = [p for p in proj(o) if p.z > 0]
            if pts and any(0 <= p.x <= 1 and p.y > 0.86 for p in pts) and min(p.y for p in pts) < 1.0:
                out_["problems"].append(f"frame {f}: {o.name} is under the title band")
    for lb in [x for x in LABELS if x["shot"] == sh["id"]]:
        for fr in (sh["f0"] + 8, sh["f1"]):
            scene.frame_set(fr)
            pts = proj(bpy.data.objects[lb["object"]])
            if pts and (min(p.x for p in pts) < SAFE_X[0] - 0.01 or max(p.x for p in pts) > SAFE_X[1] + 0.01):
                out_["problems"].append(f"frame {fr}: label '{lb['text']}' leaves the safe area")
    scene.frame_set((sh["f0"] + sh["f1"]) // 2)
    for lb in [x for x in LABELS if x["shot"] == sh["id"]]:
        pts = proj(bpy.data.objects[lb["object"]])
        if not pts:
            out_["problems"].append(f"label '{lb['text']}' is not shown at the middle of the shot")
            continue
        xs, ys = [p.x for p in pts], [1 - p.y for p in pts]          # y from the top, like the bible
        h = max(ys) - min(ys)
        r = {"text": lb["text"], "height_frac": round(h, 4), "x": [round(min(xs), 3), round(max(xs), 3)],
             "y": [round(min(ys), 3), round(max(ys), 3)]}
        out_["labels"].append(r)
        dg = bpy.context.evaluated_depsgraph_get()
        lo = bpy.data.objects[lb["object"]]
        le = lo.evaluated_get(dg)
        cpos = cam.matrix_world.translation
        blocked, crossed = [], set()
        bb = [Vector(c) for c in le.bound_box]
        x0_, x1_ = min(c.x for c in bb), max(c.x for c in bb)
        y0_, y1_ = min(c.y for c in bb), max(c.y for c in bb)
        grid = [Vector((x0_ + (x1_ - x0_) * i / 4, y0_ + (y1_ - y0_) * j / 2, 0)) for i in range(5) for j in range(3)]
        for v in grid:                                                       # a 5 x 3 grid on the label's face
            ray = le.matrix_world @ v - cpos
            d, start = ray.normalized(), cpos.copy()
            left = ray.length - 0.05
            for _ in range(12):                        # step past glows, waves and other see-through effects
                hit, loc, _, _, hob, _ = scene.ray_cast(dg, start, d, distance=max(0.01, left))
                if not hit:
                    break
                if hob.type == "MESH" and hob.name.split("_")[0] in SOLID:
                    blocked.append(hob.name)
                    break
                if hob.name == "standing_wave":
                    crossed.add(v.to_tuple(3))
                step = (loc - start).length + 0.002
                start, left = loc + d * 0.002, left - step
                if left <= 0:
                    break
        if len(crossed) >= 0.3 * len(grid):
            out_["problems"].append(f"label '{lb['text']}': the bass wave crosses it")
        if len(blocked) >= 0.2 * len(grid):
            out_["problems"].append(f"label '{lb['text']}' is partly hidden behind {', '.join(sorted(set(blocked)))}")
        if h < LB["min_height_frac"]:
            out_["problems"].append(f"label '{lb['text']}' is {h:.3f} of the frame high, under {LB['min_height_frac']}")
        if min(xs) < SAFE_X[0] or max(xs) > SAFE_X[1] or min(ys) < SAFE_Y[0] or max(ys) > SAFE_Y[1]:
            out_["problems"].append(f"label '{lb['text']}' leaves the safe area (x {r['x']}, y {r['y']})")
    return out_


# ------------------------------------------------------------------ render
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
CHECKS = [check_shot(sh) for sh in SHOTS]
(out / "shot-checks.json").write_text(json.dumps({"ok": not any(c["problems"] for c in CHECKS), "shots": CHECKS},
                                                 indent=2, ensure_ascii=False), encoding="utf-8")
for c in CHECKS:
    print(f"[room] {c['shot']} frames {c['frames']}: " + ("; ".join(c["problems"]) or "ok"))
if args.check_only:
    sys.exit(0)
if args.stills:
    for f in [int(x) for x in args.stills.split(",") if x.strip()]:
        scene.frame_set(min(f, N_FRAMES))
        scene.render.filepath = str(out / f"still_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.render.filepath = str(out / "f_")
    scene.render.use_overwrite = False         # resume after a stop: finished frames are kept
    scene.render.use_placeholder = True
    if args.frames:                            # one chunk: the caller locks the GPU per chunk
        fa, fb = (int(x) for x in args.frames.split("-"))
        scene.frame_start, scene.frame_end = max(1, fa), min(fb, N_FRAMES)
    bpy.ops.render.render(animation=True)
    if args.frames:
        print(f"[room] chunk {args.frames} done")
        sys.exit(0)
(out / "done.json").write_text(json.dumps({"frames": N_FRAMES, "fps": FPS, "total_s": TOTAL,
                                           "stills": args.stills}), encoding="utf-8")
print(f"[room] {N_FRAMES} frames at {FPS} fps -> {out}")
