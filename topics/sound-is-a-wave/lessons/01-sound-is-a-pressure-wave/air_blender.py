"""Topic 1 lesson 01 world, modelled and animated in Blender 5.x (headless): a loudspeaker, a column of air drawn as
small particles, an ear in cross-section. Phase 9 by hand (plan/roadmap-v3.md): the shots, cuts and labels follow
shotplan.json; colours, label sizes, safe area and camera rules follow ../../continuity.json.

Physics (one model for every shot, so nothing on screen contradicts the narration):
  displacement along x   xi(x, t) = A * sin(k (x - XC) - w T(t)) * env(x, t)
  env = clamp((front(t) - x) / 0.4, 0, 1): only air the wave front has reached moves
  compression (colour)   -d xi / dx, scaled to -1..1: coral = squeezed (above normal pressure), blue = spread out
Each particle keeps its own resting spot; nothing drifts. The rope (shot K) uses the same wave across (z), not along.
Slowed far below real sound (the narration says so); no number is shown.

The wave clock T, the front and the amplitude are keyed on every frame from the shot plan ("wave" of each shot:
clock run|restart, speed, front full|from_cone|off), so a shot can slow the wave down or start it again at the cone.
wave.json (per frame: T, front, amp, the pressure at the microphone) lets the Manim graph draw the same wave.

  blender -b --factory-startup --python-exit-code 1 -P air_blender.py -- --script script.en.json
      --timing build/en/timing.json --fps 30 --out <dir> --shots shotplan.json --continuity ../../continuity.json
      [--stills 1,90] [--size 1920x1080] [--samples 8] [--frames A-B] [--check-only]
"""

import argparse
import json
import math
import random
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
a.add_argument("--size", default="1920x1080")
a.add_argument("--samples", type=int, default=8)
a.add_argument("--frames", default="")
a.add_argument("--shots", required=True)
a.add_argument("--continuity", required=True)
a.add_argument("--check-only", action="store_true")
args = a.parse_args(sys.argv[sys.argv.index("--") + 1:])

SCRIPT = json.loads(Path(args.script).read_text(encoding="utf-8-sig"))
LANG = SCRIPT.get("language", "en")
TIMING = json.loads(Path(args.timing).read_text(encoding="utf-8"))
FPS = args.fps
PLAN = json.loads(Path(args.shots).read_text(encoding="utf-8-sig"))
BIBLE = json.loads(Path(args.continuity).read_text(encoding="utf-8-sig"))
SEGS = TIMING["segments"]
SEG_I = {s["id"]: i for i, s in enumerate(SEGS)}
TOTAL = TIMING.get("total_s") or sum(s["fit_s"] for s in SEGS)
N_FRAMES = int(math.ceil(TOTAL * FPS)) + 2
PAL = BIBLE["palette"]
LB = BIBLE["labels"]
SAFE_X, SAFE_Y = LB["safe_area"]["x"], LB["safe_area"]["y"]


def F(t):
    return 1 + round(t * FPS)


def seg_start(sid):
    return SEGS[SEG_I[sid]]["start_s"]


def seg_end(sid):
    s = SEGS[SEG_I[sid]]
    nxt = SEG_I[sid] + 1
    return SEGS[nxt]["start_s"] if nxt < len(SEGS) else TOTAL


def labels_of(sid):
    for s in SCRIPT.get("segments", []):
        if s.get("id") == sid:
            return [str(x) for x in (s.get("on_screen") or [])]
    return []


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
world = scene.world or bpy.data.worlds.new("w")
scene.world = world
world.node_tree.nodes.get("Background").inputs[0].default_value = (0.012, 0.016, 0.028, 1)
world.node_tree.nodes.get("Background").inputs[1].default_value = 1.0


def lin(hexs):
    hexs = hexs.lstrip("#")
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def solid(name, hexs, rough=0.6, metal=0.0, emit=None, emit_s=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = lin(hexs)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = lin(emit)
        p.inputs["Emission Strength"].default_value = emit_s
    if alpha < 1.0:
        p.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
        m.use_backface_culling = False
    return m


def glow(name, hexs, strength=4.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = lin(hexs)
    em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def link(o):
    if o.name not in scene.collection.objects:
        scene.collection.objects.link(o)
    return o


def active(name, mat=None, smooth=True):
    o = bpy.context.active_object
    o.name = name
    if mat:
        o.data.materials.append(mat)
    if smooth:
        bpy.ops.object.shade_smooth()
    return o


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


# ------------------------------------------------------------------ the stage
XC = -3.0                      # cone face at rest
X_END = 4.4                    # end of the open air column
EAR_X0, EAR_DRUM = 4.55, 5.3   # canal opening, eardrum
SPACING = 0.13
A0 = 0.055                     # displacement amplitude (a bit under half the spacing: bands are clear, no overlap)
LAMBDA = 1.3
K = 2 * math.pi / LAMBDA
C_WAVE = 1.25                  # on-screen wave speed, m/s
OMEGA = K * C_WAVE
ENV_W = 0.4

floor_m = solid("floor", PAL["stage"], 0.85)
bpy.ops.mesh.primitive_plane_add(size=60, location=(1, 0, -1.3))
active("floor", floor_m, smooth=False)
bpy.ops.mesh.primitive_plane_add(size=60, location=(1, 9, 10), rotation=(math.pi / 2, 0, 0))
active("backdrop", solid("backdrop", "#0A0E18", 0.95), smooth=False)

# speaker: cabinet, surround, cone, dust cap (the moving parts are one parent)
cab_m = solid("cabinet", PAL["speaker"], 0.5)
bpy.ops.mesh.primitive_cube_add(size=1, location=(XC - 0.55, 0, -0.05))
cab = active("speaker_cabinet", cab_m, smooth=False)
cab.scale = (1.0, 1.9, 2.4)
bev = cab.modifiers.new("bevel", "BEVEL")
bev.width, bev.segments = 0.06, 3
bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.07, location=(XC - 0.05, 0, 0), rotation=(0, math.pi / 2, 0))
active("speaker_surround", solid("surround", "#1A1F2B", 0.9))
cone_m = solid("cone", "#3A4256", 0.45)
bpy.ops.mesh.primitive_cone_add(radius1=0.74, radius2=0.18, depth=0.42, location=(XC - 0.2, 0, 0), rotation=(0, -math.pi / 2, 0), vertices=64)
cone = active("speaker_cone", cone_m)
cone.data.materials[0].use_backface_culling = False
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(XC - 0.02, 0, 0))
cap = active("speaker_cap", solid("cap", "#5A6478", 0.3, 0.4))
cap.scale = (0.45, 1, 1)
cone_rig = bpy.data.objects.new("cone_rig", None)
link(cone_rig)
for o in (cone, cap):
    o.parent = cone_rig

# ear in cross-section: outer ear (ring), see-through canal, eardrum, inner ear coil
skin = solid("skin", PAL["skin"], 0.55)
bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.2, location=(EAR_X0, 0, 0.1), rotation=(0, math.pi / 2, 0))
pinna = active("ear_outer", skin)
pinna.scale = (1, 0.9, 1.25)
bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=EAR_DRUM - EAR_X0 + 0.05, location=((EAR_X0 + EAR_DRUM) / 2, 0, 0),
                                    rotation=(0, math.pi / 2, 0), vertices=48, end_fill_type="NOTHING")
active("ear_canal", solid("canal", PAL["skin"], 0.5, alpha=0.22))
drum_m = solid("eardrum", "#F2C9B5", 0.4, emit="#FFD9C8", emit_s=0.6)
bpy.ops.mesh.primitive_cylinder_add(radius=0.48, depth=0.025, location=(EAR_DRUM, 0, 0), rotation=(0, math.pi / 2, 0), vertices=48)
drum = active("eardrum", drum_m)
bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.09, location=(EAR_DRUM + 0.75, 0, 0.0), rotation=(math.pi / 2, 0, 0))
coil = active("inner_ear", solid("cochlea", "#D98C7A", 0.5))
coil.scale = (1, 1, 1)

# ------------------------------------------------------------------ the air: one Geometry Nodes wave
ng = bpy.data.node_groups.new("air_wave", "GeometryNodeTree")
iface = ng.interface
iface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
iface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
SOCK = {}
for name, typ, dv in (("Amp", "NodeSocketFloat", A0), ("T", "NodeSocketFloat", 0.0), ("Front", "NodeSocketFloat", 99.0),
                      ("Axis", "NodeSocketFloat", 0.0), ("Radius", "NodeSocketFloat", 0.034),
                      ("Material", "NodeSocketMaterial", None)):
    s = iface.new_socket(name, in_out="INPUT", socket_type=typ)
    if dv is not None:
        s.default_value = dv
    SOCK[name] = s.identifier
N = ng.nodes
Lk = ng.links.new
gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
pos = N.new("GeometryNodeInputPosition")
sep = N.new("ShaderNodeSeparateXYZ")
Lk(pos.outputs[0], sep.inputs[0])


def math_(op, x=None, y=None, clamp=False):
    n = N.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((x, y)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            Lk(v, n.inputs[i])
    return n.outputs[0]


X = sep.outputs[0]
phase = math_("SUBTRACT", math_("MULTIPLY", math_("SUBTRACT", X, XC), K), math_("MULTIPLY", gi.outputs["T"], OMEGA))
env = math_("DIVIDE", math_("SUBTRACT", gi.outputs["Front"], X), ENV_W, clamp=True)
disp = math_("MULTIPLY", math_("MULTIPLY", math_("SINE", phase), gi.outputs["Amp"]), env)
comp = math_("MULTIPLY", math_("MULTIPLY", math_("COSINE", phase), -1.0 / A0), math_("MULTIPLY", gi.outputs["Amp"], env))
cxyz = N.new("ShaderNodeCombineXYZ")
Lk(math_("MULTIPLY", disp, math_("SUBTRACT", 1.0, gi.outputs["Axis"])), cxyz.inputs[0])
Lk(math_("MULTIPLY", disp, gi.outputs["Axis"]), cxyz.inputs[2])
setp = N.new("GeometryNodeSetPosition")
Lk(gi.outputs["Geometry"], setp.inputs["Geometry"])
Lk(cxyz.outputs[0], setp.inputs["Offset"])
store = N.new("GeometryNodeStoreNamedAttribute")
store.data_type = "FLOAT"
store.domain = "POINT"
store.inputs["Name"].default_value = "comp"
Lk(setp.outputs[0], store.inputs["Geometry"])
Lk(comp, store.inputs["Value"])
ico = N.new("GeometryNodeMeshIcoSphere")
ico.inputs["Subdivisions"].default_value = 2
Lk(gi.outputs["Radius"], ico.inputs["Radius"])
inst = N.new("GeometryNodeInstanceOnPoints")
Lk(store.outputs[0], inst.inputs["Points"])
Lk(ico.outputs["Mesh"], inst.inputs["Instance"])
real = N.new("GeometryNodeRealizeInstances")
Lk(inst.outputs[0], real.inputs[0])
smat = N.new("GeometryNodeSetMaterial")
Lk(real.outputs[0], smat.inputs["Geometry"])
Lk(gi.outputs["Material"], smat.inputs["Material"])
smooth = N.new("GeometryNodeSetShadeSmooth")
Lk(smat.outputs[0], smooth.inputs["Geometry"])
Lk(smooth.outputs[0], go.inputs[0])

# particle material: compression colour from the "comp" attribute; "dim" darkens it in the tracer shots
air_m = bpy.data.materials.new("air")
nt = air_m.node_tree
pr = nt.nodes.get("Principled BSDF")
att = nt.nodes.new("ShaderNodeAttribute")
att.attribute_name = "comp"
att.attribute_type = "GEOMETRY"
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
nt.links.new(att.outputs["Fac"], mr.inputs["Value"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.0, lin(PAL["rarefaction"])
cr.elements[1].position, cr.elements[1].color = 1.0, lin(PAL["compression"])
mid = cr.elements.new(0.5)
mid.color = lin(PAL["air"])
nt.links.new(mr.outputs[0], ramp.inputs[0])
dimv = nt.nodes.new("ShaderNodeValue")
dimv.name = "dim"
dimv.outputs[0].default_value = 1.0
mul = nt.nodes.new("ShaderNodeMix")
mul.data_type = "RGBA"
mul.blend_type = "MULTIPLY"
mul.inputs["Factor"].default_value = 1.0
nt.links.new(ramp.outputs[0], mul.inputs[6])
comb = nt.nodes.new("ShaderNodeCombineColor")
for i in range(3):
    nt.links.new(dimv.outputs[0], comb.inputs[i])
nt.links.new(comb.outputs[0], mul.inputs[7])
nt.links.new(mul.outputs[2], pr.inputs["Base Color"])
nt.links.new(mul.outputs[2], pr.inputs["Emission Color"])
pr.inputs["Emission Strength"].default_value = 0.35
pr.inputs["Roughness"].default_value = 0.45

random.seed(7)


def gn_in(o, name):
    """A Geometry Nodes modifier input (Blender 5.x: modifier.properties.inputs.<identifier>)."""
    return getattr(o.modifiers["wave"].properties.inputs, SOCK[name])


def gn_set(o, name, value, frame=None):
    x = gn_in(o, name)
    x.value = value
    if frame is not None:
        o.keyframe_insert(x.path_from_id("value"), frame=frame)


def lattice(name, pts, radius, mat, axis=0.0, amp=A0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], [])
    o = bpy.data.objects.new(name, me)
    link(o)
    md = o.modifiers.new("wave", "NODES")
    md.node_group = ng
    for k, v in (("Radius", radius), ("Material", mat), ("Axis", axis), ("Amp", amp)):
        gn_set(o, k, v)
    return o


pts = []
nx = int((5.25 - (XC + 0.12)) / SPACING)
for i in range(nx):
    x = XC + 0.12 + i * SPACING
    for j in range(10):
        for kz in range(10):
            y, z = -0.585 + j * SPACING, -0.585 + kz * SPACING
            if x > X_END and (y * y + z * z) > 0.42 ** 2:      # inside the ear canal: a round column
                continue
            if x > EAR_DRUM - 0.08:
                continue
            if x < XC + 0.6 and (y * y + z * z) > 0.8 ** 2:
                continue
            if abs(x - 0.4) < 0.07 and abs(y + 0.585) < 0.01 and abs(z) < 0.07:   # the tracer's own spot
                continue
            pts.append((x + random.uniform(-0.025, 0.025), y + random.uniform(-0.025, 0.025), z + random.uniform(-0.025, 0.025)))
air = lattice("air", pts, 0.034, air_m)
TRACER_REST = Vector((0.4, -0.585, 0.0))
tracer = lattice("tracer", [tuple(TRACER_REST)], 0.05, glow("tracer_m", PAL["tracer"], 1.8))
rope = lattice("rope", [(x / 100, 0.0, 1.55) for x in range(-260, 421, 10)], 0.045,
               solid("rope_m", PAL["rope"], 0.4, emit=PAL["rope"], emit_s=1.2), axis=1.0, amp=0.16)

# resting-spot marker for the tracer: a thin upright line and a ring on the floor of the column
bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=1.35, location=(TRACER_REST.x, TRACER_REST.y - 0.07, 0.0), vertices=12)
rest_line = active("rest_line", glow("rest_m", PAL["tracer"], 0.7))

# microphone on a stand, pointing into the side of the column
mic_m = solid("mic", "#C9CED8", 0.25, 0.9)
MIC = Vector((2.4, -0.98, 0.0))
bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.42, location=MIC, rotation=(math.pi / 2, 0, 0), vertices=32)
mic_body = active("mic_body", mic_m)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.115, location=MIC + Vector((0, 0.2, 0)))
mic_tip = active("mic_tip", solid("mic_tip_m", "#E6E9EF", 0.3, 0.2, emit=PAL["air"], emit_s=0.0))
bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=1.1, location=(MIC.x, MIC.y - 0.05, -0.75), vertices=12)
mic_stand = active("mic_stand", mic_m)
bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.04, location=(MIC.x, MIC.y - 0.05, -1.28), vertices=32)
mic_base = active("mic_base", mic_m)
MIC_PARTS = [mic_body, mic_tip, mic_stand, mic_base]


def arrow(name, p0, p1, colour, r=0.03, both=False):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    mat = glow(name + "_m", colour, 3.0)
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length - (0.36 if both else 0.18), location=(p0 + p1) / 2, vertices=16)
    o = active(name + "_shaft", mat)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    parts.append(o)
    for tip, dirn in ((p1, d.normalized()),) + (((p0, -d.normalized()),) if both else ()):
        bpy.ops.mesh.primitive_cone_add(radius1=r * 3, radius2=0, depth=0.2, location=tip - dirn * 0.1, vertices=24)
        c = active(name + "_tip", mat)
        c.rotation_mode = "QUATERNION"
        c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dirn)
        parts.append(c)
    return parts


ARROWS = arrow("arrow_wave", (-1.6, -1.05, 0.75), (3.2, -1.05, 0.75), PAL["label_text"]) + \
    arrow("arrow_air", (TRACER_REST.x - 0.32, -1.05, -0.75), (TRACER_REST.x + 0.32, -1.05, -0.75), PAL["tracer"], both=True)

# lights: a soft key from the front left, a cool rim from behind
bpy.ops.object.light_add(type="AREA", location=(-2.0, -6.0, 5.0))
key = bpy.context.active_object
key.data.energy, key.data.size = 2200, 6.0
key.rotation_euler = (math.radians(50), 0, math.radians(-15))
bpy.ops.object.light_add(type="AREA", location=(2.0, 6.0, 4.0))
rim = bpy.context.active_object
rim.data.energy, rim.data.size, rim.data.color = 900, 5.0, (0.6, 0.75, 1.0)
rim.rotation_euler = (math.radians(-55), 0, math.radians(10))

# ------------------------------------------------------------------ shots (frames)
SHOTS = []
for sh in PLAN["shots"]:
    a0, a1 = sh["segments"]
    SHOTS.append({**sh, "t0": seg_start(a0), "t1": seg_end(a1)})
SHOTS[0]["t0"] = 0.0
SHOTS[-1]["t1"] = TOTAL + 2.0 / FPS
for sh in SHOTS:
    sh["f0"], sh["f1"] = F(sh["t0"]), F(sh["t1"]) - 1
SHOTS[-1]["f1"] = N_FRAMES


def shot_at(f):
    for sh in SHOTS:
        if sh["f0"] <= f <= sh["f1"]:
            return sh
    return SHOTS[-1]


# ------------------------------------------------------------------ the wave schedule, keyed on every frame
def wave_state(f):
    """(T, front, amp, dim) at frame f from its shot's "wave" and "show"."""
    sh = shot_at(f)
    w, show = sh["wave"], sh.get("show", {})
    t = (f - 1) / FPS
    local = (f - sh["f0"]) / FPS
    speed = float(w.get("speed", 1.0))
    if w.get("clock") == "restart":
        T = local * speed
    else:                                      # one running clock, slowed per shot but never jumping back
        T = 0.0
        for s2 in SHOTS:
            if s2["f0"] > f:
                break
            end = min(f, s2["f1"])
            T += max(0, end - s2["f0"]) / FPS * float(s2["wave"].get("speed", 1.0))
    front = {"full": 99.0, "off": XC}.get(w.get("front"), XC + ENV_W + C_WAVE * T)
    if w.get("clock") != "restart" and w.get("front") == "from_cone":
        front = XC + ENV_W + C_WAVE * local * speed
    amp = A0 * float(w.get("amp_scale", 1.0))
    dim = 0.42 if show.get("dim") else 1.0
    return T, front, amp, dim


def xi(x, T, front, amp):
    env = max(0.0, min(1.0, (front - x) / ENV_W))
    return amp * math.sin(K * (x - XC) - OMEGA * T) * env


def comp_at(x, T, front, amp):
    env = max(0.0, min(1.0, (front - x) / ENV_W))
    return -math.cos(K * (x - XC) - OMEGA * T) * env * amp / A0


coil_m = coil.data.materials[0].node_tree.nodes.get("Principled BSDF")
coil_m.inputs["Emission Color"].default_value = lin(PAL["tracer"])
for sh in SHOTS:
    coil_m.inputs["Emission Strength"].default_value = 2.5 if sh.get("show", {}).get("nerve") else 0.0
    coil_m.inputs["Emission Strength"].keyframe_insert("default_value", frame=sh["f0"])
set_interp(coil_m.id_data, "CONSTANT")
VIS = {"tracer": [tracer], "rest": [rest_line], "rope": [rope], "sensor": MIC_PARTS, "arrows": ARROWS}
cone_shot_only = [air]                                 # hidden in the cone-only shot
waves = []
mic_mat = mic_tip.data.materials[0].node_tree.nodes.get("Principled BSDF")
drum_amp = 2.2
for f in range(1, N_FRAMES + 1):
    T, front, amp, dim = wave_state(f)
    sh = shot_at(f)
    show = sh.get("show", {})
    cone_only = bool(show.get("cone_only"))
    cone_amp = A0 if (sh["wave"].get("front") != "off" or cone_only) else 0.0
    for o in (air, tracer, rope):
        gn_set(o, "T", T, f)
        gn_set(o, "Front", front if not cone_only else XC, f)
        gn_set(o, "Amp", 0.16 if o is rope else amp, f)
    cone_rig.location = (cone_amp * math.sin(-OMEGA * T) * 1.6, 0, 0)
    cone_rig.keyframe_insert("location", frame=f)
    d = xi(EAR_DRUM - 0.1, T, front, amp) * drum_amp
    drum.location = (EAR_DRUM + d, 0, 0)
    drum.keyframe_insert("location", frame=f)
    p = comp_at(MIC.x, T, front, amp)
    air_m.node_tree.nodes["dim"].outputs[0].default_value = dim
    air_m.node_tree.keyframe_insert('nodes["dim"].outputs[0].default_value', frame=f)
    waves.append({"f": f, "T": round(T, 5), "front": round(front, 4), "amp": amp, "p_mic": round(p, 4)})
# the microphone tip glows with the pressure it feels (keyed through its inputs by name)
em_col = mic_mat.inputs["Emission Color"]
em_str = mic_mat.inputs["Emission Strength"]
for w_ in waves:
    p = w_["p_mic"]
    em_col.default_value = lin(PAL["compression"] if p > 0 else PAL["rarefaction"])
    em_str.default_value = 3.0 * abs(p)
    em_col.keyframe_insert("default_value", frame=w_["f"])
    em_str.keyframe_insert("default_value", frame=w_["f"])
for o in (air, tracer, rope, cone_rig, drum):
    set_interp(o, "LINEAR")
set_interp(air_m.node_tree, "LINEAR")
set_interp(mic_mat.id_data, "LINEAR")

# visibility per shot (hard switches on the cuts)
for key_, objs in VIS.items():
    for o in objs:
        for sh in SHOTS:
            on = bool(sh.get("show", {}).get(key_))
            o.hide_render = not on
            o.hide_viewport = not on
            o.keyframe_insert("hide_render", frame=sh["f0"])
            o.keyframe_insert("hide_viewport", frame=sh["f0"])
for sh in SHOTS:
    on = not sh.get("show", {}).get("cone_only")
    air.hide_render = not on
    air.keyframe_insert("hide_render", frame=sh["f0"])

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
link(cam)
scene.camera = cam
cam_data.sensor_fit = "HORIZONTAL"
cam_data.sensor_width = 36
cam_data.clip_start = 0.05
target = bpy.data.objects.new("cam_target", None)
link(target)
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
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
from bpy_extras import anim_utils  # noqa: E402
cut_frames = {sh["f1"] for sh in SHOTS[:-1]}
for ob in (cam, target):
    cb = anim_utils.action_get_channelbag_for_slot(ob.animation_data.action, ob.animation_data.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in cut_frames:
                kp.interpolation = "CONSTANT"
# top-down shots: the camera's up is +y in the picture (TRACK_TO keeps it stable near vertical)

# ------------------------------------------------------------------ labels (per segment, facing the camera)
plate_m = solid("plate", PAL["label_plate"], 0.8)
ANCHORS = {
    "tracer_up": TRACER_REST + Vector((0, -0.02, 0.2)),
    "tracer_down": TRACER_REST + Vector((0, -0.1, -0.85)),
    "rest_top": TRACER_REST + Vector((0, -0.08, 0.82)),
    "speaker_top": Vector((XC - 0.5, 0, 1.55)),
    "ear_top": Vector((EAR_X0 + 0.3, 0, 1.65)),
    "column_top_mid": Vector((0.7, 0, 1.05)),
    "column_top_mid_far": Vector((0.6, 1.25, 0.8)),
    "cone_top": Vector((XC + 0.35, -0.95, 0.95)),
    "cone_front": Vector((XC + 0.75, -0.3, 0.95)),
    "first_compression": Vector((XC + 1.1, -0.3, 0.95)),
    "first_rarefaction": Vector((XC + 0.9, -0.3, 0.95)),
    "front_top": Vector((1.2, -0.2, 0.95)),
    "front_top_right": Vector((2.2, -0.2, 0.95)),
    "column_low_right": Vector((3.4, -0.75, -0.85)),
    "comp_band": Vector((-1.4, 0, 0.95)),
    "rare_band": Vector((2.6, 0, 0.95)),
    "arrow_wave": Vector((2.4, -1.5, 0.75)),
    "arrow_air": Vector((TRACER_REST.x, -1.5, -0.75)),
    "rope_top": Vector((0.6, 0, 2.15)),
    "sensor_top": MIC + Vector((0, -0.05, 0.55)),
    "eardrum_top": Vector((EAR_DRUM + 0.15, -0.35, 1.6)),
    "inner_ear_top": Vector((EAR_DRUM + 0.75, -0.3, 0.8)),
}


def label(text, loc, colour, f_in, f_out, size=0.12):
    cu = bpy.data.curves.new(f"lab_{text}", "FONT")
    cu.body = text
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = size
    cu.extrude = 0.003
    o = bpy.data.objects.new(f"lab_{text}", cu)
    link(o)
    o.location = loc
    o.data.materials.append(glow(f"labm_{text}", colour, 3.0))
    cr_ = o.constraints.new("COPY_ROTATION")
    cr_.target = cam
    bpy.context.view_layer.update()
    w, h = o.dimensions.x, o.dimensions.y
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    p = active(f"plate_{text}", plate_m, smooth=False)
    p.scale = (w + size * 0.9, h + size * 0.7, 1)
    p.parent = o
    p.location = (0, 0, -0.01)
    for fr, s in ((1, 0.0), (max(1, f_in), 0.0), (f_in + 6, 1.0), (f_out - 1, 1.0), (f_out, 0.0)):
        o.scale = (s, s, s)
        o.keyframe_insert("scale", frame=fr)
    set_interp(o, "BACK", "EASE_OUT")
    cb = anim_utils.action_get_channelbag_for_slot(o.animation_data.action, o.animation_data.action_slot)
    for fc in cb.fcurves:                       # gone at once at its end: never shrinking on screen
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) >= f_out - 1:
                kp.interpolation = "CONSTANT"
    return o


from bpy_extras.object_utils import world_to_camera_view  # noqa: E402


def proj(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    mw = oe.matrix_world
    if max(oe.dimensions) < 1e-4 or min(abs(x) for x in mw.to_scale()) < 1e-3:
        return []
    return [world_to_camera_view(scene, cam, mw @ Vector(v)) for v in oe.bound_box]


def fit_label(o, f0, f1, lens):
    """Size to the bible's height at the middle frame, then slide into the safe area for its whole time."""
    mid_f = (f0 + f1) // 2
    want = LB["min_height_frac"] * 1.25
    for _ in range(4):
        scene.frame_set(mid_f)
        pts = proj(o)
        if not pts:
            return
        xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
        h, w = max(ys) - min(ys), max(xs) - min(xs)
        k = want / max(h, 1e-4)
        k = min(k, (SAFE_X[1] - SAFE_X[0]) * 0.8 / max(w * k, 1e-4) * k)
        o.data.size *= k
        for ch in o.children:
            ch.scale = (ch.scale[0] * k, ch.scale[1] * k, 1)
            ch.location = ch.location * k
        dx = dy = 0.0
        for fr in (f0 + 8, mid_f, f1 - 2):
            scene.frame_set(fr)
            pts = proj(o)
            if not pts:
                continue
            xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
            ddx = max(0.0, SAFE_X[0] + 0.01 - min(xs)) - max(0.0, max(xs) - SAFE_X[1] + 0.01)
            ddy = max(0.0, SAFE_Y[0] + 0.01 - min(ys)) - max(0.0, max(ys) - SAFE_Y[1] + 0.01)
            dx = ddx if abs(ddx) > abs(dx) else dx
            dy = ddy if abs(ddy) > abs(dy) else dy
        scene.frame_set(mid_f)
        pts = proj(o)
        if abs(dx) < 1e-3 and abs(dy) < 1e-3 and abs(k - 1) < 0.03:
            return
        depth = sum(p.z for p in pts) / len(pts)
        frame_w = depth * cam_data.sensor_width / cam_data.lens
        frame_h = frame_w * H / W
        m = cam.matrix_world.to_3x3()
        o.location = o.location + m.col[0] * (dx * frame_w * 1.05) - m.col[1] * (dy * frame_h * 1.05)


LABELS = []
for sh in SHOTS:
    for spec in sh.get("labels", []):
        sid, idx = spec["slot"]
        texts = labels_of(sid)
        text = texts[idx].strip() if idx < len(texts) else ""
        if not text:
            continue
        f_in = max(sh["f0"], F(seg_start(sid))) + 6
        f_out = min(sh["f1"], F(seg_end(sid)) - 1)
        if sid == sh["segments"][1]:
            f_out = sh["f1"]
        colour = PAL.get(spec["colour"], PAL["label_text"])
        o = label(text, ANCHORS[spec["anchor"]], colour, f_in, f_out)
        fit_label(o, f_in, f_out, sh["lens_mm"])
        LABELS.append({"shot": sh["id"], "text": text, "object": o.name, "f": [f_in, f_out]})

# ------------------------------------------------------------------ checks of the continuity bible, on the camera
PROPS = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split("_")[0] in ("speaker", "ear", "mic", "eardrum", "inner")]
SOLID = {"speaker", "ear", "mic", "eardrum", "inner"}


def check_shot(sh):
    out_ = {"shot": sh["id"], "segments": sh["segments"], "frames": [sh["f0"], sh["f1"]],
            "seconds": round((sh["f1"] - sh["f0"] + 1) / FPS, 2), "problems": [], "labels": []}
    if out_["seconds"] > BIBLE["camera"]["max_shot_s"]:
        out_["problems"].append(f"shot is {out_['seconds']} s, over {BIBLE['camera']['max_shot_s']} s")
    if not (BIBLE["camera"]["lens_mm"][0] <= sh["lens_mm"] <= BIBLE["camera"]["lens_mm"][1]):
        out_["problems"].append(f"lens {sh['lens_mm']} mm outside the bible's range")
    for f in (sh["f0"], (sh["f0"] + sh["f1"]) // 2, sh["f1"]):
        scene.frame_set(f)
        for o in PROPS:
            if o.hide_render:
                continue
            pts = proj(o)
            inside = [p for p in pts if p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1]
            if inside and min(p.z for p in inside) < BIBLE["camera"]["min_prop_distance_m"]:
                out_["problems"].append(f"frame {f}: {o.name} is {min(p.z for p in inside):.2f} m from the camera")
    for lb in [x for x in LABELS if x["shot"] == sh["id"]]:
        lo = bpy.data.objects[lb["object"]]
        mid = (lb["f"][0] + lb["f"][1]) // 2
        for fr in (lb["f"][0] + 2, mid, lb["f"][1] - 2):
            scene.frame_set(fr)
            pts = proj(lo)
            if not pts:
                out_["problems"].append(f"frame {fr}: label '{lb['text']}' not shown")
                continue
            xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
            if min(xs) < SAFE_X[0] - 0.005 or max(xs) > SAFE_X[1] + 0.005 or min(ys) < SAFE_Y[0] - 0.005 or max(ys) > SAFE_Y[1] + 0.005:
                out_["problems"].append(f"frame {fr}: label '{lb['text']}' leaves the safe area")
            if fr == mid:
                h = max(ys) - min(ys)
                out_["labels"].append({"text": lb["text"], "height_frac": round(h, 4), "x": [round(min(xs), 3), round(max(xs), 3)],
                                       "y": [round(min(ys), 3), round(max(ys), 3)]})
                if h < LB["min_height_frac"]:
                    out_["problems"].append(f"label '{lb['text']}' is {h:.3f} of the frame high, under {LB['min_height_frac']}")
                dg = bpy.context.evaluated_depsgraph_get()
                le = lo.evaluated_get(dg)
                cpos = cam.matrix_world.translation
                bb = [Vector(c) for c in le.bound_box]
                x0_, x1_ = min(c.x for c in bb), max(c.x for c in bb)
                y0_, y1_ = min(c.y for c in bb), max(c.y for c in bb)
                blocked = []
                for i in range(5):
                    for j in range(3):
                        v = Vector((x0_ + (x1_ - x0_) * i / 4, y0_ + (y1_ - y0_) * j / 2, 0))
                        ray = le.matrix_world @ v - cpos
                        hit, loc, _, _, hob, _ = scene.ray_cast(dg, cpos, ray.normalized(), distance=ray.length - 0.03)
                        if hit and hob.name.split("_")[0] in SOLID and not hob.name.startswith("plate"):
                            blocked.append(hob.name)
                if len(blocked) >= 3:
                    out_["problems"].append(f"label '{lb['text']}' is partly hidden behind {', '.join(sorted(set(blocked)))}")
    per = {}
    for lb in [x for x in LABELS if x["shot"] == sh["id"]]:
        for fr in range(lb["f"][0], lb["f"][1] + 1, 15):
            per[fr] = per.get(fr, 0) + 1
    if per and max(per.values()) > LB["max_per_shot"]:
        out_["problems"].append(f"{max(per.values())} labels on screen at once, the bible allows {LB['max_per_shot']}")
    return out_


out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
(out / "wave.json").write_text(json.dumps({"fps": FPS, "xc": XC, "k": K, "omega": OMEGA, "a0": A0, "mic_x": MIC.x,
                                           "frames": waves}), encoding="utf-8")
CHECKS = [check_shot(sh) for sh in SHOTS]
(out / "shot-checks.json").write_text(json.dumps({"ok": not any(c["problems"] for c in CHECKS), "shots": CHECKS},
                                                 indent=2, ensure_ascii=False), encoding="utf-8")
for c in CHECKS:
    print(f"[air] {c['shot']} {c['segments']} {c['seconds']} s: " + ("; ".join(c["problems"]) or "ok"))
if args.check_only:
    sys.exit(0)
if args.stills:
    for f in [int(x) for x in args.stills.split(",") if x.strip()]:
        scene.frame_set(min(f, N_FRAMES))
        scene.render.filepath = str(out / f"still_{f:05d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.render.filepath = str(out / "f_")
    scene.render.use_overwrite = False
    scene.render.use_placeholder = True
    if args.frames:
        fa, fb = (int(x) for x in args.frames.split("-"))
        scene.frame_start, scene.frame_end = max(1, fa), min(fb, N_FRAMES)
    bpy.ops.render.render(animation=True)
    if args.frames:
        print(f"[air] chunk {args.frames} done")
        sys.exit(0)
(out / "done.json").write_text(json.dumps({"frames": N_FRAMES, "fps": FPS, "total_s": TOTAL}), encoding="utf-8")
print(f"[air] {N_FRAMES} frames at {FPS} fps -> {out}")
