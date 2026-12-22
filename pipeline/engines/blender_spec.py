"""Blender scenes from a small JSON spec: one vocabulary for 2D, 2.5D and 3D shots, written by any brain model.

Why a spec and not Blender code: the brain may be Claude, a local LM Studio/Ollama model or anything else, and it
never gets tools (CLAUDE.md). A model that writes bpy code needs to know Blender 5's API (it changed in 4.3, 4.4
and 5.0), its output can do anything on this PC, and small models get it wrong. A spec built from named choices
(shape "coin", enter "pop", camera "orbit") is easy for any model, checked here before Blender starts, and rendered
by our own reviewed script (engines/blender_scene.py). research/11-blender-animation.md has the reasoning and
sources; .claude/skills/blender-animation/ teaches agents to extend it.

Styles
- "2d":   orthographic camera, flat colours (emission, Standard view transform), Grease Pencil strokes for lines
          that draw themselves. The look of the Manim stage, with Blender's easing and drawing.
- "2.5d": flat cut-outs at different depths (depth 0 front .. 3 back) and a moving perspective camera: parallax.
- "3d":   solid shapes, extruded text, Poly Haven models, toon or metal finish, lights, a camera that can orbit.

Coordinates are the shot's own: "at" [x, y] from -1 (left/bottom) to 1 (right/top), "size" a fraction of the short
side. Times are fractions of the shot ("start" 0.3 = 30 % in), so a spec fits any segment length.
This module is plain Python (no bpy): the checks, defaults, cache key and the command that runs Blender.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("blender_scene.py")
FPS = 24
MAX_ITEMS = 12

STYLES = ("2d", "2.5d", "3d")
KINDS = {"shape": [], "text": ["text"], "icon": ["name"], "image": ["query"], "model": ["model"],
         "line": ["points"], "arrow": ["from", "to"], "air": ["wave"]}
AIR_WAVES = ("none", "play", "push", "pull")            # air.WAVES (numpy stays out of this module)
SPEAKER = re.compile(r"\b(loud ?speaker|speaker|(sub)?woofer|altavoz|parlante|bocina)\b", re.I)
SHAPES_2D = ("circle", "square", "rounded", "triangle", "star", "ring", "hexagon", "pill")
SOLIDS = ("sphere", "cube", "cylinder", "cone", "torus", "coin", "block")
SHAPES = SHAPES_2D + SOLIDS
ENTERS = ("pop", "fade", "grow", "drop", "slide_left", "slide_right", "slide_up", "draw", "none")
MOTIONS = ("none", "spin", "float", "pulse", "bounce", "orbit", "play")
CAMERAS = ("static", "push_in", "pull_out", "pan_left", "pan_right", "rise", "orbit")
FINISHES = ("flat", "toon", "soft", "metal", "glass")
COLOURS = {"amber": "#FF9F1C", "mint": "#4FD1A5", "coral": "#FF6B6B", "blue": "#6AA9FF", "yellow": "#FFD23F",
           "purple": "#B497FF", "ink": "#F4F1EA", "white": "#F4F1EA", "muted": "#9AA6B8", "grey": "#9AA6B8",
           "gray": "#9AA6B8", "dark": "#1C2638", "gold": "#E8B04B", "green": "#4FD1A5", "red": "#FF6B6B"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
DEFAULT_FINISH = {"2d": "flat", "2.5d": "flat", "3d": "toon"}
DEFAULT_SIZE = {"shape": 0.3, "text": 0.12, "icon": 0.3, "image": 0.6, "model": 0.6, "line": 0.02, "arrow": 0.02, "air": 0.016}
DEFAULT_ENTER = {"line": "draw", "arrow": "draw", "text": "fade", "image": "fade", "model": "pop"}
# 3d lighting: a Poly Haven HDRI (CC0) lights the objects and fills reflections; the background stays transparent.
# word -> (Poly Haven id, world strength). Checked against api.polyhaven.com on 2026-12-13.
LIGHTS = {"studio": ("studio_small_09", 1.0), "soft": ("studio_small_08", 1.0),
          "warm": ("brown_photostudio_02", 1.2), "sunset": ("venice_sunset", 1.0),
          "daylight": ("kloofendal_48d_partly_cloudy_puresky", 0.8), "night": ("moonless_golf", 3.0)}
LIGHT_WORDS = ("auto", "none", *LIGHTS)
LIT_FINISHES = ("soft", "metal", "glass")              # toon and flat are emission: an HDRI changes nothing

DOC = """  {"type":"scene","style":"2d|2.5d|3d","camera":"static","label":"optional caption","items":[...]}
     An animated scene rendered in Blender when the idea needs real motion or depth that the beats above can't
     show: a coin spinning, layers sliding apart, a path drawing itself, objects in 3D. Use few items (2-6).
     style: "2d" flat shapes and drawn lines; "2.5d" flat cut-outs at depths with a moving camera (parallax);
            "3d" solid objects, models and lights. camera: static, push_in, pull_out, pan_left, pan_right, rise,
            orbit (3d only). light (3d only): studio, soft, warm, sunset, daylight, night or none (default:
            studio when an item is soft, metal, glass or a model; metal and glass need it to look like metal).
     items (max 12), each one of:
       {"kind":"shape","shape":"circle|square|rounded|triangle|star|ring|hexagon|pill|sphere|cube|cylinder|cone|torus|coin|block"}
       {"kind":"text","text":"max 6 words"}            {"kind":"icon","name":"iconify id, as in icon beats"}
       {"kind":"image","query":"Wikimedia search"}     {"kind":"model","model":"2-3 words, e.g. vintage car"}
            (our own measured models, best for audio gear: "dynamic microphone", "woofer"); "turn":[x,y,z] degrees
            turns a model: it stands upright, a woofer lies face up, [65,0,25] shows its cone, [0,90,-37] points it
            right with the cone in view. A speaker is always the model "woofer", never a shape.
       {"kind":"air","wave":"play|push|pull|none","box":[x0,y0,x1,y1],"count":900}   (3d only: hundreds of air
            particles with the real sound wave crossing them; use it whenever the topic is sound in air. play: a tone;
            push: one compression; pull: one rarefaction. amber = high pressure, blue = low. Options: "track":"label"
            marks one particle that only swings in place, "graph":"label" draws the pressure curve under the box,
            "mark":"WORD" follows the pulse. Put it right of a woofer with "motion":"play": its cone drives the wave.
            In a vertical video use "dir":"up": woofer at the bottom with "turn":[40,0,0], the wave climbs, the
            curve runs beside it and the scene takes the whole 9:16 frame; the model "human ear" is a listener)
       {"kind":"line","points":[[-0.8,-0.5],[0,0.4],[0.8,0.1]]}   (2-12 points; draws itself)
       {"kind":"arrow","from":0,"to":2}                (item indices; draws itself)
     and optionally on any item: "at":[x,y] (-1..1, 0,0 is the centre), "size" (0.05-1 of the short side),
     "color" (amber, mint, coral, blue, yellow, purple, ink, muted, gold or #hex), "label" (max 4 words, under it),
     "depth" (2.5d: 0 front .. 3 back), "enter" (pop, fade, grow, drop, slide_left, slide_right, slide_up, draw,
     none), "start" (0-0.9: when it enters, as a fraction of the segment), "motion" (spin, float, pulse, bounce,
     orbit, play: a woofer's cone moves), "finish" (3d: toon, soft, metal, glass)."""


def schema() -> dict:
    """JSON Schema for a scene beat (brain/schemas.py builds the script schema from beats.beat_schema)."""
    pt = {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}
    item = {"type": "object", "required": ["kind"], "properties": {
        "kind": {"enum": list(KINDS)}, "shape": {"enum": list(SHAPES)}, "text": {"type": "string"},
        "name": {"type": "string"}, "query": {"type": "string"}, "model": {"type": "string"},
        "points": {"type": "array", "items": pt, "minItems": 2, "maxItems": 12},
        "from": {"type": "integer"}, "to": {"type": "integer"}, "at": pt, "size": {"type": "number"},
        "depth": {"type": "number"}, "color": {"type": "string"}, "label": {"type": "string"},
        "enter": {"enum": list(ENTERS)}, "start": {"type": "number"}, "motion": {"enum": list(MOTIONS)},
        "finish": {"enum": list(FINISHES)}, "wave": {"enum": list(AIR_WAVES)}}}
    return {"style": {"enum": list(STYLES)}, "camera": {"enum": list(CAMERAS)}, "light": {"enum": list(LIGHT_WORDS)},
            "items": {"type": "array", "items": item, "minItems": 1, "maxItems": MAX_ITEMS}}


def colour(c, i: int = 0) -> str:
    order = ("amber", "mint", "blue", "coral", "purple", "yellow")
    if isinstance(c, str):
        if HEX.match(c):
            return c.upper()
        if c.lower() in COLOURS:
            return COLOURS[c.lower()]
    return COLOURS[order[i % len(order)]]


def check(beat: dict) -> list[str]:
    """Problems that stop the scene from rendering as the writer meant (unknown words, missing fields, bad links).
    Numbers out of range are not problems: normalize() clamps them."""
    errs = []
    if beat.get("style", "2d") not in STYLES:
        errs.append(f"style {beat.get('style')!r} is not one of {', '.join(STYLES)}")
    if beat.get("camera", "static") not in CAMERAS:
        errs.append(f"camera {beat.get('camera')!r} is not one of {', '.join(CAMERAS)}")
    items = beat.get("items")
    if not isinstance(items, list) or not items:
        return errs + ["needs items (1 to 12)"]
    if len(items) > MAX_ITEMS:
        errs.append(f"{len(items)} items; at most {MAX_ITEMS}")
    for i, it in enumerate(items):
        where = f"item {i}"
        if not isinstance(it, dict):
            errs.append(f"{where} is not an object")
            continue
        k = it.get("kind")
        if k not in KINDS:
            errs.append(f"{where}: kind {k!r} is not one of {', '.join(KINDS)}")
            continue
        for f in KINDS[k]:
            if it.get(f) in (None, "", []):
                errs.append(f"{where} ({k}) needs {f}")
        if k == "shape" and it.get("shape") not in SHAPES:
            errs.append(f"{where}: shape {it.get('shape')!r} is not one of {', '.join(SHAPES)}")
        if k == "air":
            if it.get("wave") not in AIR_WAVES:
                errs.append(f"{where}: wave {it.get('wave')!r} is not one of {', '.join(AIR_WAVES)}")
            if it.get("dir", "right") not in ("right", "up"):
                errs.append(f"{where}: dir {it['dir']!r} is not right or up")
            if beat.get("style", "2d") != "3d":
                errs.append(f"{where}: air needs style 3d")
        if k == "shape" and SPEAKER.search(str(it.get("label") or "")):
            errs.append(f'{where}: a speaker is the realistic model, not a shape: {{"kind": "model", "model": "woofer"}}')
        if k == "text" and len(str(it.get("text", "")).split()) > 8:
            errs.append(f"{where}: text over 8 words")
        if k == "arrow":
            for f in ("from", "to"):
                v = it.get(f)
                if not isinstance(v, int) or not 0 <= v < len(items) or v == i:
                    errs.append(f"{where}: {f} must be the index of another item (0-{len(items) - 1})")
                elif isinstance(items[v], dict) and items[v].get("kind") == "arrow":
                    errs.append(f"{where}: {f} points at another arrow")
            if it.get("from") == it.get("to") and isinstance(it.get("from"), int):
                errs.append(f"{where}: from and to are the same item")
        if k == "line":
            pts = it.get("points")
            if not isinstance(pts, list) or not 2 <= len(pts) <= 12 or \
                    not all(isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(v, (int, float)) for v in p)
                            for p in pts):
                errs.append(f"{where}: points must be 2-12 [x, y] pairs")
        for f, allowed in (("enter", ENTERS), ("motion", MOTIONS), ("finish", FINISHES)):
            if f in it and it[f] not in allowed:
                errs.append(f"{where}: {f} {it[f]!r} is not one of {', '.join(allowed)}")
        if it.get("color") and not (HEX.match(str(it["color"])) or str(it["color"]).lower() in COLOURS):
            errs.append(f"{where}: color {it['color']!r} is not a known name or #RRGGBB")
    if beat.get("camera") == "orbit" and beat.get("style", "2d") != "3d":
        errs.append("camera orbit needs style 3d")
    lt = beat.get("light", "auto")
    if lt not in LIGHT_WORDS:
        errs.append(f"light {lt!r} is not one of {', '.join(LIGHT_WORDS)}")
    elif lt not in ("auto", "none") and beat.get("style", "2d") != "3d":
        errs.append(f"light {lt} needs style 3d")
    return errs


def light_for(beat: dict) -> str:
    """The lighting a scene gets: "none" (area lights only) or a LIGHTS word. 2d and 2.5d are flat colour, so
    never lit; a 3d scene with only toon/flat items gets no HDRI unless the writer asked for one."""
    if beat.get("style") != "3d":
        return "none"
    lt = beat.get("light", "auto")
    if lt in LIGHTS or lt == "none":
        return lt
    items = [i for i in beat.get("items") or [] if isinstance(i, dict)]
    lit = any(i.get("kind") == "model" or i.get("finish") in LIT_FINISHES for i in items)
    return "studio" if lit else "none"


def _num(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def _auto_at(i: int, n: int) -> list[float]:
    """Items without "at": a row (or two) across the middle."""
    if n == 1:
        return [0.0, 0.0]
    per_row = n if n <= 4 else (n + 1) // 2
    row, col = divmod(i, per_row)
    cols = min(per_row, n - row * per_row)
    x = -0.7 + 1.4 * col / max(1, cols - 1) if cols > 1 else 0.0
    y = 0.0 if n <= 4 else (0.35 if row == 0 else -0.35)
    return [round(x, 3), y]


def turn(v) -> list[float]:
    """Degrees around x, y, z for a model; [0, 0, 0] when the writer gave none or something else."""
    v = v if isinstance(v, (list, tuple)) and len(v) == 3 else (0, 0, 0)
    return [_num(a, -360, 360, 0.0) for a in v]


def clear_labels(items: list[dict], w: int, h: int) -> None:
    """A label goes under its item; where a text item already sits there, above it (it was drawn across the text)."""
    unit = min(w, h) / (h / 2 * 0.86)                      # a size is a share of the short side; "at" is -1..1
    texts = [t for t in items if t["kind"] == "text"]
    for o in items:
        if not o["label"] or o["kind"] in ("text", "line", "arrow"):
            continue
        y = o["at"][1] - (o["size"] / 2 + 0.07) * unit
        o["label_above"] = any(abs(t["at"][1] - y) < (t["size"] + 0.055) * 0.65 * unit
                               and abs(t["at"][0] - o["at"][0]) < 0.6 for t in texts)


def climbs(it) -> bool:
    """An air item whose wave goes up: a scene with one is made for the whole 9:16 frame (core/build.clip_px)."""
    return isinstance(it, dict) and it.get("kind") == "air" and it.get("dir") == "up"


def normalize(beat: dict, seconds: float, w: int, h: int, assets: dict | None = None) -> dict:
    """The full render spec blender_scene.py reads: every default filled, numbers clamped, times in frames,
    colours as hex, files resolved (assets: {"icons": {name: png}, "images": {query: path}, "models": {words: gltf}}).
    Items whose file is missing become a labelled circle, so a scene still renders offline."""
    assets = assets or {}
    style = beat.get("style") if beat.get("style") in STYLES else "2d"
    camera = beat.get("camera") if beat.get("camera") in CAMERAS else "static"
    if camera == "orbit" and style != "3d":
        camera = "push_in"
    frames = max(24, min(int(round(_num(seconds, 1, 15, 4) * FPS)), 15 * FPS))
    raw = [it for it in (beat.get("items") or []) if isinstance(it, dict) and it.get("kind") in KINDS][:MAX_ITEMS]
    placed = [it for it in raw if it["kind"] not in ("arrow", "line", "air")]
    items = []
    for i, it in enumerate(raw):
        k = it["kind"]
        o = {"kind": k, "color": colour(it.get("color"), i), "label": str(it.get("label") or "")[:40]}
        o["size"] = _num(it.get("size"), 0.03 if k in ("line", "arrow") else 0.05, 1.0, DEFAULT_SIZE[k])
        o["at"] = [_num(v, -1, 1, 0.0) for v in (it.get("at") or [])][:2]
        if len(o["at"]) != 2:
            o["at"] = _auto_at(placed.index(it), len(placed)) if it in placed else [0.0, 0.0]
        o["depth"] = _num(it.get("depth"), 0, 3, 0.0) if style == "2.5d" else 0.0
        o["enter"] = it.get("enter") if it.get("enter") in ENTERS else DEFAULT_ENTER.get(k, "pop")
        if o["enter"] == "draw" and k not in ("line", "arrow"):
            o["enter"] = "grow"
        start = _num(it.get("start"), 0, 0.9, round(0.08 + 0.6 * i / max(1, len(raw)), 3))
        o["start_frame"] = 1 + int(round(start * frames))
        o["enter_frames"] = max(6, int(round((0.9 if o["enter"] == "draw" else 0.5) * FPS)))
        o["motion"] = it.get("motion") if it.get("motion") in MOTIONS else "none"
        o["finish"] = it.get("finish") if it.get("finish") in FINISHES else DEFAULT_FINISH[style]
        if style != "3d" and o["finish"] not in ("flat",):
            o["finish"] = "flat"
        if k == "shape":
            o["shape"] = it.get("shape") if it.get("shape") in SHAPES else "circle"
        elif k == "text":
            o["text"] = " ".join(str(it.get("text", "")).split()[:8])
        elif k == "icon":
            o["file"] = (assets.get("icons") or {}).get(str(it.get("name")))
        elif k == "image":
            o["file"] = (assets.get("images") or {}).get(str(it.get("query")))
        elif k == "model":
            o["file"] = (assets.get("models") or {}).get(str(it.get("model")))
            o["turn"] = turn(it.get("turn"))
        elif k == "line":
            o["points"] = [[_num(p[0], -1, 1, 0), _num(p[1], -1, 1, 0)] for p in it.get("points", [])
                           if isinstance(p, (list, tuple)) and len(p) == 2][:12]
        elif k == "air":
            o["wave"] = it.get("wave") if it.get("wave") in AIR_WAVES else "play"
            b = [_num(v, -1.1, 1.1, 0.0) for v in it.get("box") or []]
            o["box"] = b if len(b) == 4 and b[2] - b[0] > 0.2 and b[3] - b[1] > 0.1 else [-0.5, -0.45, 1.0, 0.6]
            o["dir"] = "up" if climbs(it) else "right"
            o["count"] = int(_num(it.get("count"), 50, 3000, 900))
            o["start"] = round(_num(it.get("start"), 0, 0.9, 0.0) * frames / FPS, 3)
            o.update({f: str(it.get(f) or "")[:40] for f in ("track", "graph", "mark")})
            o.update(enter="none", start_frame=1)
        elif k == "arrow":
            o["from"], o["to"] = it.get("from"), it.get("to")
        if k in ("icon", "image", "model") and not (o.get("file") and Path(o["file"]).exists()):
            o.update(kind="shape", shape="sphere" if style == "3d" else "circle", file=None,
                     label=o["label"] or str(it.get("name") or it.get("query") or it.get("model") or "")[:24])
        items.append(o)
    for o in items:                                     # arrows join items that exist and are not arrows
        if o["kind"] == "arrow":
            ok = all(isinstance(o.get(f), int) and 0 <= o[f] < len(items) and items[o[f]]["kind"] != "arrow"
                     for f in ("from", "to")) and o["from"] != o["to"]
            if not ok:
                o["kind"], o["drop"] = "skip", True
    items = [o for o in items if o["kind"] != "skip"] if any(o.get("drop") for o in items) else items
    clear_labels(items, w, h)
    light = light_for({**beat, "style": style})
    hdri = assets.get("hdri") if light in LIGHTS else None
    if not (hdri and Path(hdri).exists()):
        hdri = None                                     # offline: the three area lights alone, as before
    return {"style": style, "camera": camera, "frames": frames, "fps": FPS, "w": int(w), "h": int(h),
            "samples": {"2d": 8, "2.5d": 12, "3d": 16}[style], "items": items,
            "light": light if hdri else "none", "hdri": hdri,
            "hdri_strength": LIGHTS[light][1] if hdri else 0.0}


def wanted(beat: dict) -> dict:
    """Icons, photos, models and the HDRI a scene beat asks for (assets.py fetches the first two)."""
    lt = light_for(beat)
    out = {"icons": {}, "images": [], "models": [], "hdri": LIGHTS[lt][0] if lt in LIGHTS else None}
    for it in beat.get("items") or []:
        if not isinstance(it, dict):
            continue
        if it.get("kind") == "icon" and it.get("name"):
            out["icons"].setdefault(str(it["name"]), str(it.get("label") or ""))
        elif it.get("kind") == "image" and it.get("query") and it["query"] not in out["images"]:
            out["images"].append(str(it["query"]))
        elif it.get("kind") == "model" and it.get("model") and it["model"] not in out["models"]:
            out["models"].append(str(it["model"]))
    return out


def key(spec: dict) -> str:
    """Cache key: the render spec, the contents of every file it uses and the scene script itself."""
    raw = json.loads(json.dumps(spec))
    for it in raw["items"]:
        f = it.get("file")
        if f and Path(f).is_file():
            it["file"] = hashlib.sha256(Path(f).read_bytes()).hexdigest()[:16]
    if raw.get("hdri") and Path(raw["hdri"]).is_file():
        raw["hdri"] = hashlib.sha256(Path(raw["hdri"]).read_bytes()).hexdigest()[:16]
    raw["script"] = hashlib.sha256(SCRIPT.read_bytes() + SCRIPT.with_name("air.py").read_bytes()).hexdigest()[:12]
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:16]


def command(blender: str, spec_file: Path, out: Path) -> list[str]:
    return [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(SCRIPT), "--",
            "--spec", str(spec_file), "--out", str(out)]


def render_spec(blender: str, spec: dict, cache: Path, lock=None, log=print, timeout: int = 3600) -> dict | None:
    """Render a normalized spec to cache/<key>/f_0001.png...; returns the clip record or None on failure."""
    out = cache / key(spec)
    last = out / f"f_{spec['frames']:04d}.png"
    if not last.exists():
        tmp = out.with_name(out.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        (tmp / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
        log(f"blender: rendering {spec['style']} scene, {len(spec['items'])} items, {spec['frames']} frames")
        try:
            from contextlib import nullcontext
            with (lock() if lock else nullcontext()):
                r = subprocess.run(command(blender, tmp / "spec.json", tmp), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=timeout)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"blender: failed ({e})")
            return None
        (tmp / "blender.log").write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
        if r.returncode or not (tmp / last.name).exists():
            tail = "\n".join(((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-8:])
            log(f"blender: scene render failed (exit {r.returncode}):\n{tail}")
            return None
        shutil.rmtree(out, ignore_errors=True)
        tmp.rename(out)
    return {"frames": str(out / "f_%04d.png"), "fps": spec["fps"], "w": spec["w"], "h": spec["h"], "loop": False,
            "start_number": 1, "records": [{
                "path": str(out), "licence": "own-render", "commercial_ok": True, "engine": "blender",
                "source_url": "https://www.blender.org/about/license/",
                "note": "rendered by Blender (GPL tool; output is ours) from our own scene script"}]}


def prepare(beat: dict, lib: Path, cfg: dict, get=None, log=print) -> tuple[dict, list[dict]]:
    """Fetch what a scene beat uses: icons as transparent PNGs (Iconify, rasterised by visuals/raster_icons.py),
    photos (Wikimedia Commons), models and the lighting HDRI (Poly Haven, CC0). Returns ({"icons", "images",
    "models", "hdri"}, licence records). Anything that can't be fetched is left out; normalize() then draws a labelled circle instead."""
    import sys
    from core import config
    sys.path.insert(0, str(config.ROOT / "pipeline"))
    from engines import blender_shot
    from visuals import assets
    get = get or assets.http_get
    need = wanted(beat)
    got, records, jobs = {"icons": {}, "images": {}, "models": {}, "hdri": None}, [], []
    for name, hint in need["icons"].items():
        try:
            r = assets.resolve_icon(name, lib, get, hint)
        except Exception as e:                                  # noqa: BLE001 - offline: drawn as a circle
            log(f"scene: icon {name} skipped ({e})")
            r = None
        if r:
            colour_ = None if r["colour"] else COLOURS["ink"]
            png = Path(r["svg"]).with_suffix(f".{(colour_ or 'own').lstrip('#').lower()}-alpha.png")
            got["icons"][name] = str(png)
            records.append(r["record"])
            if not png.exists():
                jobs.append({"svg": r["svg"], "png": str(png), "colour": colour_, "px": 768})
    for q in need["images"]:
        try:
            r = assets.resolve_image(q, lib, get)
        except Exception as e:                                  # noqa: BLE001
            log(f"scene: photo {q!r} skipped ({e})")
            r = None
        if r:
            got["images"][q] = r["path"]
            records.append(r["record"])
    for words in need["models"]:
        try:
            m = blender_shot.find_model(words, lib, get)
        except Exception as e:                                  # noqa: BLE001
            log(f"scene: model {words!r} skipped ({e})")
            m = None
        if m:
            got["models"][words] = m["gltf"]
            records.append(m["record"])
    if need["hdri"]:
        try:
            hd = blender_shot.find_hdri(need["hdri"], lib, get)
        except Exception as e:                                  # noqa: BLE001 - offline: area lights only
            log(f"scene: HDRI {need['hdri']} skipped ({e})")
            hd = None
        if hd:
            got["hdri"] = hd["hdr"]
            records.append(hd["record"])
    if jobs:
        jf = lib / "renders" / "scene-icon-jobs.json"
        jf.parent.mkdir(parents=True, exist_ok=True)
        jf.write_text(json.dumps(jobs), encoding="utf-8")
        try:
            subprocess.run([config.render_python(cfg), str(config.ROOT / "pipeline" / "visuals" / "raster_icons.py"),
                            str(jf)], capture_output=True, text=True, timeout=600)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"scene: icons not rasterised ({e})")
    got["icons"] = {k: v for k, v in got["icons"].items() if Path(v).exists()}
    return got, records


def render(cfg: dict, beat: dict, seconds: float, w: int, h: int, lib: Path, get=None, lock=None,
           log=print) -> dict | None:
    """A scene beat as a transparent clip: {"frames", "fps", "w", "h", "loop": False, "records"} or None."""
    from engines import blender_shot
    blender = blender_shot.exe(cfg)
    if not blender:
        return None
    problems = check(beat)
    if problems:
        log("scene: not rendered: " + "; ".join(problems))
        return None
    got, records = prepare(beat, lib, cfg, get, log)
    spec = normalize(beat, seconds, w, h, got)
    clip = render_spec(blender, spec, lib / "renders" / "scenes", lock, log)
    if clip:
        clip["records"] = records + clip["records"]
    return clip
