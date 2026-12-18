"""3D explainer clips from a plan (see ``plan.py``): Blender renders, sound, overlay, MP4.

A plan is a short list of beats ("whole", "apart", "close", "together"), each with a title,
labels, and parts that move (vibrate, spin or slide), either steadily or with the clip's
sound. Every frame is a Cycles render; the sound is a numpy preset or the plan's own file;
titles, labels, the sound wave and the honesty note are drawn with PIL; ffmpeg joins it all.

The older ``TEARDOWN`` setting in ``model.py`` still works: ``teardown()`` turns it into the
same plan (``plan.from_teardown``).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import time
import wave
from pathlib import Path

import numpy as np

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

from . import blend, plan as planlib, sounds

FPS = 24


# ------------------------------------------------- kept for older callers
def make_sound(path: Path, total_s: float, start_s: float, sr: int = 48000) -> np.ndarray:
    """Three drum hits, then a sung note, after ``start_s``; writes a WAV."""
    y = sounds.place(total_s, [(start_s, total_s, "drums_and_voice")], sr)
    sounds.write_wav(path, y, sr)
    return y


def envelope(y: np.ndarray, sr: int, frames: int, fps: int = FPS) -> np.ndarray:
    return sounds.envelope(y, sr, frames, fps)


smooth = planlib.smooth


def fit(pts, d: Vector, lens: float, sensor: float, aspect: float, fill: float,
        top: float = 0.0, bottom: float = 0.0):
    """Target and distance for a perspective camera looking along -d that holds every point
    inside the frame band left free by ``top`` and ``bottom`` (shares of the frame height
    kept for titles and the sound wave)."""
    up = Vector((0, 0, 1))
    right = d.cross(up).normalized() * -1
    upv = right.cross(d).normalized() * -1
    c0 = sum(pts, Vector()) / len(pts)
    xs = [(p - c0).dot(right) for p in pts]
    ys = [(p - c0).dot(upv) for p in pts]
    zs = [(p - c0).dot(d) for p in pts]
    centre = c0 + right * (max(xs) + min(xs)) / 2 + upv * (max(ys) + min(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    half_h = math.atan(sensor / (2 * lens))
    half_v = math.atan(math.tan(half_h) / aspect)
    band = max(0.2, 1 - top - bottom)
    front = max(w / 2 / math.tan(half_h), h / band / 2 / math.tan(half_v)) * fill
    vis_h = 2 * front * math.tan(half_v)
    centre = centre + upv * (top - bottom) / 2 * vis_h
    return centre, front + (max(zs) - min(zs)) / 2


# ------------------------------------------------------------- part list
def part_info(model_dir) -> dict:
    """The object's parts for a plan: name, on-screen label, whether it comes apart, its size,
    and whether the model says it moves with sound. Written to ``out/parts.json``."""
    mod, D, handle, _ = blend.build(model_dir, explode=0.0)
    root = blend.root_obj(handle)
    parts = blend.part_meshes(root.name)
    lo, hi = blend.bbox(blend.meshes())
    hint = set(getattr(mod, "MOVES_WITH_SOUND", None) or getattr(mod, "TEARDOWN", {}).get("moving", []))
    rows = []
    for name in sorted(parts):
        plo, phi = blend.bbox(parts[name])
        travel = float(mod.EXPLODE.get(name, 0.0))
        rows.append({"name": name, "label": mod.LABELS.get(name, name.replace("_", " ").capitalize()),
                     "comes_apart": travel != 0, "travel_mm": travel,
                     "size_mm": [round(v, 1) for v in (phi - plo)],
                     "moves_with_sound_in_real_life": name in hint})
    info = {"object": Path(model_dir).resolve().name, "size_mm": [round(v, 1) for v in (hi - lo)],
            "parts": rows, "has_teardown_setting": hasattr(mod, "TEARDOWN")}
    out = Path(model_dir) / "out"
    out.mkdir(exist_ok=True)
    (out / "parts.json").write_text(json.dumps(info, indent=1))
    return info


# ------------------------------------------------------------------- render
def render_plan(model_dir, out_dir, plan: dict, samples: int = 24, frames: list[int] | None = None,
                res: tuple[int, int] | None = None, view: str = "exploded") -> dict:
    """Render a checked plan. ``frames`` limits rendering to some frame numbers (for a test)."""
    out = Path(out_dir)
    (out / "frames").mkdir(parents=True, exist_ok=True)
    for old in (out / "frames").glob("*.png"):
        old.unlink()
    mod, D, handle, _ = blend.build(model_dir, explode=0.0)
    root = blend.root_obj(handle)
    v = dict(mod.VIEWS.get(view, {}))
    parts = blend.part_meshes(root.name)
    tops = {name: bpy.data.objects[name] for name in parts}
    base = {name: ob.matrix_world.copy() for name, ob in tops.items()}
    travel = {name: float(mod.EXPLODE.get(name, 0.0)) for name in parts}
    res = tuple(res or planlib.FORMATS[plan.get("format", "vertical")])
    tl = planlib.timeline(plan, travel)
    seconds = tl[-1]["end"]
    nframes = int(round(seconds * FPS))

    rest, centre_of = {}, {}
    for name, objs in parts.items():
        pts = list(blend.world_verts(objs))
        rest[name] = pts[::max(1, len(pts) // 600)]
        centre_of[name] = sum(pts, Vector()) / len(pts)

    # Sound: presets in their beats' windows, or the plan's own file for the whole clip.
    sr = sounds.SR
    if plan.get("sound") == "file":
        y = sounds.read_any(Path(plan["sound_file"]), seconds, sr)
        m = np.abs(y).max()
        y = y / m * 0.85 if m > 0 else y
    else:
        y = sounds.place(seconds, [bt["sound"] for bt in tl
                                   if bt["sound"] and bt["sound"][2] not in (None, "none")], sr)
    wav = out / "sound.wav"
    sounds.write_wav(wav, y, sr)
    env = sounds.envelope(y, sr, nframes, FPS) if np.abs(y).max() > 0 else np.zeros(nframes)

    # Scene sized to the fully apart model.
    allp = [p + Vector((0, 0, travel[n])) for n in tops for p in rest[n]]
    lo = Vector([min(p[i] for p in allp) for i in range(3)])
    hi = Vector([max(p[i] for p in allp) for i in range(3)])
    scene = blend.studio(v, lo, hi, res, samples, floor=False)
    scene.render.use_persistent_data = True
    cam_data = bpy.data.cameras.new("vc3d_cam")
    cam = bpy.data.objects.new("vc3d_cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.lens = v.get("lens", 70 if res[1] >= res[0] else 50)
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start, cam_data.clip_end = 0.5, 20000
    aspect = res[0] / res[1]

    # Glow: each glowing part gets its own copy of its materials.
    glow_inputs: dict[str, list] = {}
    for bt in tl:
        for p in bt["beat"].get("glow", []):
            if p in glow_inputs or p not in parts:
                continue
            glow_inputs[p] = []
            for o in parts[p]:
                for slot in o.material_slots:
                    if slot.material and slot.material.use_nodes:
                        m = slot.material.copy()
                        slot.material = m
                        b = m.node_tree.nodes.get("Principled BSDF")
                        if b is not None:
                            b.inputs["Emission Color"].default_value = (1.0, 0.32, 0.04, 1)
                            glow_inputs[p].append(b.inputs["Emission Strength"])

    base_dir = Vector(v.get("dir", (0.6, -1.0, 0.18)))

    def shot(bt, now_pts, d):
        b = bt["beat"]
        bottom = 0.25 if bt["sound"] else (0.08 if b.get("note") else 0.03)
        top = 0.13 if b.get("title") else 0.04
        if b["show"] == "close" and b.get("parts"):
            pts = [p for n in b["parts"] if n in now_pts for p in now_pts[n]]
            return fit(pts, d, cam_data.lens, cam_data.sensor_width, aspect, 1.25, top=top, bottom=bottom)
        pts = [p for ps in now_pts.values() for p in ps]
        return fit(pts, d, cam_data.lens, cam_data.sensor_width, aspect, 1.12, top=top, bottom=bottom)

    todo = set(frames) if frames is not None else set(range(nframes))
    trace = [n for n in os.environ.get("VC3D_TRACE", "").split(",") if n]  # parts to log per frame
    timings, track = [], []
    for f in range(nframes):
        t = f / FPS
        bt = planlib.beat_at(tl, t)
        b = bt["beat"]
        e = planlib.explode_at(tl, t)
        mv = b.get("move")
        loud = float(env[f])
        playing = (bool(bt["sound"]) and t >= bt["sound"][0]) or plan.get("sound") == "file"
        drive = (loud if playing else 0.0) if mv and mv["with"] == "sound" else 1.0
        tin = t - bt["start"]
        ramp = planlib.smooth(tin / 0.6)  # steady moves ease in, so a beat never starts with a jump
        for name, ob in tops.items():
            off = Vector((0, 0, travel[name] * e.get(name, 0.0)))
            M = Matrix.Translation(off) @ base[name]
            if mv and name in mv["parts"]:
                ax = Vector(planlib.AXES[mv.get("axis", "up")])
                if mv["how"] == "vibrate":
                    k = mv["amount"] * drive * (1.0 if mv["with"] == "sound" else ramp)
                    M = Matrix.Translation(ax * k * math.sin(2 * math.pi * mv["speed"] * tin)) @ M
                elif mv["how"] == "slide":
                    k = mv["amount"] * (drive if mv["with"] == "sound" else ramp)
                    M = Matrix.Translation(ax * k * 0.5 * (1 - math.cos(2 * math.pi * mv["speed"] * tin))) @ M
                elif mv["how"] == "spin":
                    # Angle grows with time; with sound, it turns faster when the sound is louder.
                    if mv["with"] == "sound":
                        ang = math.radians(mv["speed"]) * float(sum(env[int(bt["start"] * FPS):f + 1])) / FPS
                    else:
                        ang = math.radians(mv["speed"]) * max(0.0, tin - 0.3) * ramp
                    c = centre_of[name] + off
                    M = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-c) @ M
            ob.matrix_world = M
        for p, inputs in glow_inputs.items():
            on = p in b.get("glow", [])
            val = (3.0 * loud if playing else 0.0) if (mv and mv["with"] == "sound") else 1.6 * ramp
            for s in inputs:
                s.default_value = val if on else 0.0
        # Camera: slow turn; the shot moves from the last beat's to this beat's.
        az = math.radians(-22 + 40 * t / seconds)
        d = Vector((base_dir.x * math.cos(az) - base_dir.y * math.sin(az),
                    base_dir.x * math.sin(az) + base_dir.y * math.cos(az), base_dir.z)).normalized()
        now_pts = {n: [p + Vector((0, 0, travel[n] * e.get(n, 0.0))) for p in rest[n]] for n in tops}
        c1, d1 = shot(bt, now_pts, d)
        if bt["i"] > 0 and tin < bt["transition"]:
            c0, d0 = shot(tl[bt["i"] - 1], now_pts, d)
            w = planlib.smooth(tin / bt["transition"])
            c1, d1 = c0.lerp(c1, w), d0 * (1 - w) + d1 * w
        cam.location = c1 + d * d1
        cam.rotation_euler = (c1 - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        spots = {}
        for p in b.get("labels", {}):
            if p in parts:
                c = sum((ob.matrix_world @ Vector(cn) for ob in parts[p] for cn in ob.bound_box),
                        Vector()) / (8 * len(parts[p]))
                q = world_to_camera_view(scene, cam, c)
                spots[p] = [q.x, 1 - q.y]
        row = {"t": t, "beat": bt["i"], "env": loud, "spots": spots}
        if trace:
            row["parts"] = {n: [round(x, 3) for x in (*tops[n].matrix_world.translation,
                                                       *(tops[n].matrix_world.to_3x3() @ Vector((0, 0, 1))))]
                            for n in trace if n in tops}
        track.append(row)
        if f in todo:
            scene.render.filepath = str(out / "frames" / f"{f:04d}.png")
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            timings.append(time.time() - t0)
            print(f"frame {f}/{nframes} {timings[-1]:.1f}s", flush=True)
    (out / "plan.json").write_text(json.dumps(plan, indent=1))
    (out / "track.json").write_text(json.dumps(
        {"fps": FPS, "seconds": seconds, "beats": [{k: bt[k] for k in ("start", "end", "sound", "transition")}
                                                   for bt in tl], "frames": track}))
    return {"frames_dir": str(out / "frames"), "wav": str(wav), "track": str(out / "track.json"),
            "rendered": len(timings), "seconds": seconds,
            "mean_frame_s": round(sum(timings) / max(1, len(timings)), 2)}


def teardown(model_dir, out_dir, seconds: float = 12.0, res=(720, 1280), samples: int = 16,
             frames: list[int] | None = None, sound_start: float = 7.0, view: str = "exploded",
             keep_frames: bool = True) -> dict:
    """The older call: the model's ``TEARDOWN`` setting as a plan."""
    mod = blend.load_model(model_dir)
    p = planlib.from_teardown(getattr(mod, "TEARDOWN", {}), mod.LABELS, Path(model_dir).resolve().name,
                              seconds, sound_start)
    return render_plan(model_dir, out_dir, p, samples=samples, frames=frames, res=tuple(res), view=view)


# ------------------------------------------------------------- overlay + mux
CENTRE_BAND = 0.04  # a part this close to the middle counts as centred


def label_sides(frames: list[dict], beats: list[dict]) -> dict[str, str]:
    """Pick once which side of the frame each part's label sits on, and keep it for the whole clip.

    The side comes from where the part is when its label first appears: a part on the right gets its
    label on the left and the other way round. A centred part gets the left side. Deciding per frame
    made labels of centred parts jump from side to side as the parts moved by a pixel."""
    first: dict[str, tuple[int, list[float]]] = {}
    for fr in frames:
        b = beats[fr["beat"]]
        for part, (x, yy) in fr["spots"].items():
            if not b.get("labels", {}).get(part) or not (0 < x < 1 and 0 < yy < 1):
                continue
            if part not in first:
                first[part] = (fr["beat"], [])
            if first[part][0] == fr["beat"]:
                first[part][1].append(x)
    sides = {}
    for part, (_, xs) in first.items():
        x = sorted(xs)[len(xs) // 2]
        sides[part] = "right" if x < 0.5 - CENTRE_BAND else "left"
    return sides


def contact_sheet(out_dir, cfg: dict | None = None) -> Path:
    """Overlay the frames that were rendered and tile them side by side (for a quick check)."""
    from PIL import Image
    out = Path(out_dir)
    finish(out, None)
    ims = [Image.open(f) for f in sorted((out / "comp").glob("*.png"))]
    W, H = ims[0].size
    sheet = Image.new("RGB", (W * len(ims), H))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * W, 0))
    sheet.save(out / "sheet.png")
    return out / "sheet.png"


def finish(out_dir, mp4: str | Path | None, cfg: dict | None = None) -> dict:
    """Draw each beat's title, labels, the sound wave and the note on the frames, then join the
    frames and the sound into an MP4 with ffmpeg."""
    from PIL import Image, ImageDraw
    from .compose import _font

    out = Path(out_dir)
    tr = json.loads((out / "track.json").read_text())
    plan = json.loads((out / "plan.json").read_text())
    beats = plan["beats"]
    with wave.open(str(out / "sound.wav")) as w:
        sr = w.getframerate()
        y = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32767
    comp = out / "comp"
    if comp.exists():
        shutil.rmtree(comp)
    comp.mkdir()
    sides = label_sides(tr["frames"], beats)
    for i, fr in enumerate(tr["frames"]):
        src = out / "frames" / f"{i:04d}.png"
        if not src.exists():
            continue
        im = Image.open(src).convert("RGB")
        W, H = im.size
        t = fr["t"]
        bi = fr["beat"]
        b, bt = beats[bi], tr["beats"][bi]
        tin = t - bt["start"]
        snd = bt["sound"]
        a_lab = int(255 * min(1, max(0, (tin - bt["transition"] * 0.7) / 0.5)))
        a_snd = int(255 * min(1, max(0, (t - (snd[0] - 0.6)) / 0.5))) if snd else 0
        sc = np.asarray(im).astype(np.float32)
        rows = np.arange(H) / H
        k = np.clip(1 - rows / 0.15, 0, 1) * 0.8
        if snd:
            k = np.maximum(k, np.clip((rows - 0.74) / 0.06, 0, 1) * 0.82 * a_snd / 255)
        elif b.get("note"):
            k = np.maximum(k, np.clip((rows - 0.88) / 0.04, 0, 1) * 0.7)
        sc = sc * (1 - k[:, None, None]) + np.array([14, 16, 21]) * k[:, None, None]
        im = Image.fromarray(sc.astype(np.uint8))
        dr = ImageDraw.Draw(im, "RGBA")
        ft, fs, fn = _font(int(min(W, H) * 0.062)), _font(int(min(W, H) * 0.036)), _font(int(min(W, H) * 0.03))
        title = b.get("title", "")
        if title:
            ta = 255 if bi == 0 else int(255 * min(1, tin / 0.3))
            tw = dr.textlength(title, font=ft)
            dr.text(((W - tw) / 2, H * 0.05), title, font=ft, fill=(240, 242, 245, ta))
        for p, (x, yy) in fr["spots"].items():
            label = b.get("labels", {}).get(p)
            if not label or not (0 < x < 1 and 0 < yy < 1) or a_lab == 0:
                continue
            px, py = x * W, yy * H
            lw = dr.textlength(label, font=fs)
            bx = W * 0.06 if sides.get(p, "left") == "left" else W * 0.94 - lw - 28
            by = py - fs.size
            dr.line([(px, py), (bx + (lw + 28 if bx < px else 0), py)], fill=(255, 210, 120, a_lab), width=3)
            dr.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(255, 210, 120, a_lab))
            dr.rounded_rectangle([bx, by - 6, bx + lw + 28, by + fs.size * 2 - 6], radius=14,
                                 fill=(20, 22, 28, int(a_lab * 0.85)), outline=(255, 210, 120, a_lab), width=2)
            dr.text((bx + 14, by + 2), label, font=fs, fill=(245, 245, 245, a_lab))
        note = b.get("note")
        if snd and a_snd:
            x0, x1, yc, hh = W * 0.08, W * 0.92, H * 0.86, H * 0.045
            seg = y[int(snd[0] * sr):int(snd[1] * sr)]
            cols = int(x1 - x0)
            per = max(1, len(seg) // cols)
            for c in range(cols):
                chunk = seg[c * per:(c + 1) * per]
                pk = float(np.abs(chunk).max()) if len(chunk) else 0
                played = (snd[0] + c * per / sr) <= t
                col = (255, 190, 90, a_snd) if played else (150, 160, 175, int(a_snd * 0.6))
                dr.line([(x0 + c, yc - pk * hh), (x0 + c, yc + pk * hh)], fill=col)
            if t >= snd[0]:
                ph = x0 + min(cols, (t - snd[0]) * sr / per)
                dr.line([(ph, yc - hh * 1.2), (ph, yc + hh * 1.2)], fill=(255, 255, 255, a_snd), width=2)
            if note:
                nw = dr.textlength(note, font=fn)
                dr.text(((W - nw) / 2, yc + hh * 1.6), note, font=fn, fill=(200, 205, 215, a_snd))
        elif note and not snd:
            nw = dr.textlength(note, font=fn)
            dr.text(((W - nw) / 2, H * 0.93), note, font=fn, fill=(200, 205, 215, a_lab))
        im.save(comp / f"{i:04d}.png")
    if mp4 is None:
        return {}
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found")
    cmd = [ff, "-y", "-loglevel", "error", "-framerate", str(tr["fps"]), "-i", str(comp / "%04d.png"),
           "-i", str(out / "sound.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)]
    subprocess.run(cmd, check=True)
    return {"mp4": str(mp4)}
