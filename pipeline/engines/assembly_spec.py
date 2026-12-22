"""3D assembly scenes: toon-shaded parts that drop in, snap into place, slide, explode apart or change material,
with macro and orbit camera moves, glow / spark / current-flow effects and bold caption words, timed to the
narration's words. Rendered headless by engines/blender_assembly.py (Blender 5.x, EEVEE).

The brain writes a small plan per narration beat (the "assembly" beat, DOC below); this module checks it,
fills every default, turns words into frames and computes the camera keys, so the Blender script only builds what
it is told. Plain Python (no bpy), so all of it is tested without Blender.

Borrowed ideas (MIT, credited):
- qualixar/brief2mp4 (Copyright (c) 2026 Varun Pratap Bhardwaj): the orbit rig (an empty at the target with the
  camera parented and tracking it), scene size from the parts' bounding boxes, `blender -b --factory-startup -P
  script -- config.json` with the config in a file because JSON on a Windows command line gets mangled.
- manfye/blender-film-making (Copyright (c) 2026 manfye and contributors): smootherstep easing and the
  "back" overshoot, the EEVEE engine-name fallback and Blender 5 layered-action f-curves, checking a few stills per
  shot before the full render.
Toon shading, outlines (Freestyle), the in-frame and overlap checks and the effects are ours: neither repo has them.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from engines.blender_spec import SPEAKER

SCRIPT = Path(__file__).with_name("blender_assembly.py")
FPS = 24
STYLES = ("toon", "flat")
SHAPES = ("cube", "block", "plate", "cylinder", "rod", "disc", "sphere", "cone", "torus", "ring", "gear", "coin",
          "capsule", "wedge", "model")
MOVES = ("drop", "snap", "slide", "explode", "swap")
CAMERAS = ("static", "orbit", "macro", "push_in", "pull_out")
EFFECTS = ("glow", "spark", "current")
MATERIALS = ("matte", "metal", "glass", "glow", "rubber")
NUDGE = 0.6                                  # a slide this short moves a part already in the picture
MAX_PARTS, MAX_MOVES, MAX_SHOTS, MAX_EFFECTS, MAX_CAPTIONS = 12, 16, 4, 6, 6
COLOURS = {"amber": "#FF9F1C", "mint": "#4FD1A5", "coral": "#FF6B6B", "blue": "#6AA9FF", "yellow": "#FFD23F",
           "purple": "#B38CFF", "ink": "#F4F1EA", "muted": "#9AA6B8", "gold": "#E8B04B", "steel": "#8E9AAF",
           "copper": "#C8763B", "black": "#1B1F2A", "white": "#F4F1EA"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
ID = re.compile(r"^[a-z][a-z0-9_]{0,23}$")

DOC = """  {"type":"assembly","style":"toon|flat","label":"optional caption under the box","parts":[...],
   "moves":[...],"shots":[...],"effects":[...],"captions":[...]}
     A 3D build-up in Blender for how a device or system is put together: parts drop in, snap into place,
     slide, explode apart; macro and orbit camera; glow, sparks, current flowing. Use 2-8 parts.
     parts (max 12): {"id":"lid","shape":"cube|block|plate|cylinder|rod|disc|sphere|cone|torus|ring|gear|coin|
       capsule|wedge|model","size":[w,d,h] (or one number; 0.1-2, the whole build fits about 2 wide),
       "at":[x,y,z] (where it ends up; z up, 0,0,0 the centre), "color":"amber|mint|coral|blue|steel|copper|...|#hex",
       "material":"matte|metal|glass|glow|rubber", "label":"max 3 words", "model":"2-3 words (shape model only:
       one main object from the CC0 library, or our "woofer" / "dynamic microphone"), "turn":[x,y,z] (model only,
       degrees; a woofer lies face up, [0,90,0] faces right; a model keeps its real materials)}
     moves (max 16): {"part":"lid","do":"drop|snap|slide|explode|swap","at":WHEN,
       "from":[x,y,z] (snap/slide: where it starts, default a little out), "material":"metal" (swap only),
       "back":true (explode: come back together)}  explode with "part":"all" moves every part out from the centre.
       A part with no drop, snap or slide is there from the start; so is one whose first slide starts 0.6 or less
       from its place (a push, a wiggle: more slides on the same part move it out and back).
     shots (max 4): {"camera":"static|orbit|macro|push_in|pull_out","target":"part id or all","at":WHEN}
     effects (max 6): {"kind":"glow|spark|current","part":"id","to":"id (current: flows from part to to)","at":WHEN}
     captions (max 6): {"text":"1-3 BOLD WORDS","at":WHEN}
     WHEN is a word of this segment's narration (the move happens as it is said) or a fraction 0-0.9 of it."""


# ----------------------------------------------------------------------------- schema and checks
def schema() -> dict:
    """Kept small: it rides on claude's command line with every script reply (cmd.exe caps it). The schema names
    the shapes and moves; check() below does the rest (ids, references, sizes, words in the narration)."""
    arr = {"type": "array"}
    return {"parts": {"type": "array", "minItems": 1, "items": {
                "type": "object", "required": ["shape"], "properties": {"shape": {"enum": list(SHAPES)}}}},
            "moves": arr, "shots": arr, "effects": arr, "captions": arr}


def _num(v, lo, hi, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(x) else max(lo, min(hi, x))


def dims(p: dict) -> list[float]:
    """Width, depth, height of a part (world units), from "size" (one number or three) and the shape."""
    s = p.get("size")
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        n = _num(s, 0.05, 2.0, 0.5)
        base = {"plate": [n, n, n * 0.12], "rod": [n * 0.18, n * 0.18, n], "disc": [n, n, n * 0.15],
                "coin": [n, n, n * 0.12], "torus": [n, n, n * 0.3], "ring": [n, n, n * 0.25],
                "gear": [n, n, n * 0.25], "block": [n, n * 0.6, n * 0.4], "capsule": [n * 0.4, n * 0.4, n]}
        return base.get(p.get("shape"), [n, n, n])
    if isinstance(s, (list, tuple)) and len(s) == 3:
        return [_num(x, 0.03, 2.0, 0.4) for x in s]
    return dims({**p, "size": 0.5})


def box(p: dict, at=None) -> tuple[list[float], list[float]]:
    """Axis-aligned bounds (lo, hi) of a part at its resting place (or at `at`)."""
    c = at if at is not None else [_num(v, -2, 2, 0.0) for v in (p.get("at") or [0, 0, 0])][:3]
    c = (list(c) + [0, 0, 0])[:3]
    d = dims(p)
    return [c[i] - d[i] / 2 for i in range(3)], [c[i] + d[i] / 2 for i in range(3)]


def overlap(a: dict, b: dict) -> float:
    """How much two resting parts sink into each other, as a share of the smaller one's volume (0 = apart or
    just touching). Parts meant to sit inside another (ring on a rod) need a size that clears it."""
    (alo, ahi), (blo, bhi) = box(a), box(b)
    inter = 1.0
    for i in range(3):
        d = min(ahi[i], bhi[i]) - max(alo[i], blo[i])
        if d <= 0:
            return 0.0
        inter *= d
    vol = min(math.prod(x - y for x, y in zip(ahi, alo)), math.prod(x - y for x, y in zip(bhi, blo)))
    return inter / vol if vol > 0 else 0.0


def _ids(beat: dict) -> list[str]:
    return [str(p.get("id")) for p in beat.get("parts") or [] if isinstance(p, dict)]


def check(beat: dict, narration: str | None = None) -> list[str]:
    """Problems the writer has to fix (they go back in the revision prompt). Numbers out of range are clamped
    later, not problems; parts sinking into each other are (they look broken in every shot)."""
    errs = []
    if beat.get("style", "toon") not in STYLES:
        errs.append(f"style {beat.get('style')!r} is not one of {', '.join(STYLES)}")
    parts = [p for p in beat.get("parts") or [] if isinstance(p, dict)]
    if not parts:
        errs.append("assembly needs parts")
    elif len(parts) < 2:                    # a local model wrote a one-disc "assembly" (2026-12-15): nothing to build
        errs.append("an assembly builds something from at least two named parts; for one object use a scene beat: "
                    '{"type": "scene", "style": "3d", "items": [{"kind": "model", "model": "<the object>"}]}')
    ids = _ids(beat)
    for p in parts:
        if not ID.match(str(p.get("id", ""))):
            errs.append(f"part id {p.get('id')!r}: use a short lowercase word (a-z, 0-9, _)")
        if p.get("shape") not in SHAPES:
            errs.append(f"part {p.get('id')}: shape {p.get('shape')!r} is not one of {', '.join(SHAPES)}")
        name = f"{p.get('id')} {p.get('label') or ''}".replace("_", " ")
        if p.get("shape") != "model" and SPEAKER.search(name):
            errs.append(f"part {p.get('id')}: a speaker is the realistic model, not a {p.get('shape')}: "
                        '"shape": "model", "model": "woofer"')
        if p.get("shape") == "model" and not str(p.get("model") or "").strip():
            errs.append(f"part {p.get('id')}: a model part needs \"model\" (2-3 words)")
    if len(set(ids)) != len(ids):
        errs.append("two parts share an id")
    if sum(1 for p in parts if p.get("shape") == "model") > 1:
        errs.append("only one model part (the main object); build the rest from shapes")
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            o = overlap(a, b)
            if o > 0.15:
                errs.append(f"parts {a.get('id')} and {b.get('id')} sink {o:.0%} into each other at rest; "
                            "move one or make it smaller")
    for m in beat.get("moves") or []:
        if not isinstance(m, dict) or m.get("do") not in MOVES:
            errs.append(f"move {m!r}: do must be one of {', '.join(MOVES)}")
        elif m.get("part") not in ids and not (m.get("do") == "explode" and m.get("part") == "all"):
            errs.append(f"move {m.get('do')}: no part {m.get('part')!r}")
        elif m.get("do") == "swap" and m.get("material") not in MATERIALS:
            errs.append(f"swap of {m.get('part')}: material must be one of {', '.join(MATERIALS)}")
    for s in beat.get("shots") or []:
        if not isinstance(s, dict) or s.get("camera") not in CAMERAS:
            errs.append(f"shot camera must be one of {', '.join(CAMERAS)}")
        elif s.get("target") not in (None, "all", *ids):
            errs.append(f"shot target {s.get('target')!r} is not a part")
    for e in beat.get("effects") or []:
        if not isinstance(e, dict) or e.get("kind") not in EFFECTS:
            errs.append(f"effect kind must be one of {', '.join(EFFECTS)}")
        elif e.get("part") not in ids or (e.get("kind") == "current" and e.get("to") not in ids):
            errs.append(f"effect {e.get('kind')}: unknown part {e.get('part') if e.get('part') not in ids else e.get('to')!r}")
    for c in beat.get("captions") or []:
        n = len(str((c or {}).get("text", "")).split()) if isinstance(c, dict) else 0
        if not 1 <= n <= 3:
            errs.append("caption words: 1 to 3 words each")
    if narration is not None:
        for thing in [*(beat.get("moves") or []), *(beat.get("shots") or []), *(beat.get("effects") or []),
                      *(beat.get("captions") or [])]:
            w = thing.get("at") if isinstance(thing, dict) else None
            if isinstance(w, str) and word_index(narration, w) is None:
                errs.append(f"\"at\":{w!r} is not a word of this segment's narration")
    return errs


# ----------------------------------------------------------------------------- time from narration words
def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def words_of(narration: str) -> list[str]:
    return [w for w in (_fold(x) for x in str(narration).split()) if w]


def word_index(narration: str, word: str) -> int | None:
    """Index of the first narration word that matches `word` (case, accents and punctuation ignored; a phrase
    matches by its first word). None when it isn't said."""
    want = words_of(word)
    if not want:
        return None
    ws = words_of(narration)
    for i in range(len(ws)):
        if ws[i:i + len(want)] == want:
            return i
    for i, w in enumerate(ws):                    # "click" also finds "clicks"
        if w.startswith(want[0]) and len(want[0]) >= 4:
            return i
    return None


def when(at, narration: str, seconds: float, starts: list[float] | None = None, offset: float = 0.0,
         default: float = 0.0) -> float:
    """Seconds into the clip for an "at": a fraction of the segment, or a narration word. starts: the word start
    times of the take (seconds from the take's start; captions.words_for); without them a word is placed by its
    share of the narration's characters. offset: the clip's start, in the take's time."""
    if isinstance(at, (int, float)) and not isinstance(at, bool):
        return _num(at, 0, 0.9, default) * seconds
    i = word_index(narration, at) if isinstance(at, str) else None
    if i is None:
        return default * seconds
    ws = str(narration).split()
    if starts and len(starts) == len(words_of(narration)) and i < len(starts):
        t = float(starts[i])
    else:
        chars = sum(len(w) + 1 for w in ws[:i])
        t = chars / max(1, sum(len(w) + 1 for w in ws)) * max(0.5, seconds)
    return max(0.0, min(seconds * 0.95, t - offset))


# ----------------------------------------------------------------------------- normalize
def colour(c, i: int = 0) -> str:
    order = ("amber", "mint", "blue", "coral", "steel", "copper", "purple", "yellow")
    if isinstance(c, str):
        if HEX.match(c):
            return c.upper()
        if c.lower() in COLOURS:
            return COLOURS[c.lower()]
    return COLOURS[order[i % len(order)]]


def ease(t: float, kind: str = "io") -> float:
    """manfye/blender-film-making's easing (MIT): smootherstep, plus "out", "in" and "back" (overshoot)."""
    t = max(0.0, min(1.0, t))
    if kind == "lin":
        return t
    if kind == "in":
        return t * t * t
    if kind == "out":
        return 1 - (1 - t) ** 3
    if kind == "back":
        c = 1.9
        return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
    return t * t * t * (t * (6 * t - 15) + 10)


def _bounds(parts: list[dict], only=None) -> tuple[list[float], list[float]]:
    """Resting bounds (lo, hi) of the parts named by only (one id, a list of ids, or None/"all" for every part)."""
    want = None if only in (None, "all") else ({only} if isinstance(only, str) else set(only))
    sel = [p for p in parts if want is None or p["id"] in want] or parts
    lo = [min(p["at"][i] - p["dims"][i] / 2 for p in sel) for i in range(3)]
    hi = [max(p["at"][i] + p["dims"][i] / 2 for p in sel) for i in range(3)]
    return lo, hi


def _centre(parts: list[dict], only=None) -> tuple[list[float], float]:
    """Centre and size (diagonal) of the parts' resting bounds (brief2mp4's import_glb idea)."""
    lo, hi = _bounds(parts, only)
    return [(a + b) / 2 for a, b in zip(lo, hi)], max(0.2, math.dist(lo, hi))


LENS, SENSOR = 50.0, 24.0                    # mm; the sensor fits the frame's height (blender_assembly.py)


def fit_distance(radius: float, w: int, h: int, margin: float = 0.95) -> float:
    """How far a 50 mm camera stands so a ball of this radius fits the narrower side of the frame (margin < 1: the
    ball is bigger than the parts it holds; the stills check pulls back when a part still leaves the frame)."""
    half_v = math.atan(SENSOR / 2 / LENS)
    half_h = math.atan(SENSOR / 2 * (w / max(1, h)) / LENS)
    return radius / math.sin(min(half_v, half_h)) * margin


def fit_box(lo: list[float], hi: list[float], w: int, h: int, pitch: float = 22.0, margin: float = 1.1,
            yaws=None) -> float:
    """How far a 50 mm camera stands so this box fills the frame without leaving it: width and height are fitted
    on their own (a tall stack in a wide frame, a flat disc in a tall one) instead of one ball around the
    diagonal, which left exploded parts small. The near side of the box is closer than its centre: that depth is
    added. margin > 1 keeps a little air around the parts. yaws: the only angles (degrees) the shot is seen from; a
    row of parts then fills a wide frame, where "any yaw" left it at half the width."""
    half_v = math.atan(SENSOR / 2 / LENS)
    half_h = math.atan(SENSOR / 2 * (w / max(1, h)) / LENS)
    ex, ey, ez = [max(0.05, (b - a) / 2) for a, b in zip(lo, hi)]
    rxy, p = math.hypot(ex, ey), math.radians(pitch)
    if yaws:
        need = 0.0
        for y in map(math.radians, yaws):
            for sx, sy, sz in itertools.product((-ex, ex), (-ey, ey), (-ez, ez)):       # each corner, seen by the camera
                x, back = sx * math.cos(y) + sy * math.sin(y), sy * math.cos(y) - sx * math.sin(y)
                near, up = sz * math.sin(p) - back * math.cos(p), sz * math.cos(p) + back * math.sin(p)
                need = max(need, near + margin * max(abs(x) / math.tan(half_h), abs(up) / math.tan(half_v)))
        return need
    across = rxy                                          # any yaw: the widest the footprint gets on screen
    up = ez * math.cos(p) + rxy * math.sin(p)
    depth = rxy * math.cos(p) + ez * math.sin(p)
    return max(across / math.tan(half_h), up / math.tan(half_v)) * margin + depth


def in_shot(shot: dict, moves: list[dict], f0: int, f1: int) -> list[str]:
    """The parts a close shot must show: its target and every part that moves or changes during the shot (a
    magnet that glows while the camera is close on the coil was cut off at the edge)."""
    ids = [shot["target"]]
    for m in moves or []:
        if m.get("part") not in (None, "all") and m["part"] not in ids and f0 <= m.get("frame", 0) <= f1:
            ids.append(m["part"])
    return ids


def spread(parts: list[dict]) -> list[dict]:
    """The parts where an explode leaves them (blender_assembly.py moves each away from the centre of all the
    parts by 0.55 + half its largest side): the wide shots frame these too."""
    c = [sum(p["at"][i] for p in parts) / len(parts) for i in range(3)]
    out = []
    for p in parts:
        d = [p["at"][i] - c[i] for i in range(3)]
        n = math.sqrt(sum(x * x for x in d))
        u = [x / n for x in d] if n > 1e-3 else [0.0, 0.0, 1.0]
        k = 0.55 + 0.5 * max(p["dims"])
        out.append({**p, "at": [p["at"][i] + u[i] * k for i in range(3)]})
    return out


def camera_keys(shots: list[dict], parts: list[dict], frames: int, w: int, h: int, zoom: float = 1.0,
                moves: list[dict] | None = None) -> list[dict]:
    """Camera keys per shot: {frame, target, only, yaw, pitch, dist, lens, cut}. A new shot cuts (cut=True on its
    first key); within a shot the camera eases from the first key to the second. A wide shot (target "all") frames
    every part, and where the shot holds an explode, every part where the explode leaves it; a close shot frames
    its target ("only": the one part the stills check needs in the picture). zoom > 1 pulls every shot back (the
    in-frame check uses it when a part leaves the picture)."""
    out = []
    booms = [m["frame"] for m in moves or [] if m.get("do") == "explode"]
    for n, s in enumerate(shots):
        f0 = s["frame"]
        f1 = shots[n + 1]["frame"] - 1 if n + 1 < len(shots) else frames
        wide = s["target"] in (None, "all")
        only = None if wide else in_shot(s, moves, f0, f1)
        lo, hi = _bounds(parts, only)
        if wide and any(f0 <= f <= f1 for f in booms):
            lo, hi = _bounds(parts + spread(parts))
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        yaw, pitch = -30.0, 22.0
        turn_to = {"orbit": 70, "macro": 12}.get(s["camera"], 0)
        base = fit_box(lo, hi, w, h, pitch=10.0 if s["camera"] == "macro" else pitch,
                       margin=1.0, yaws=[yaw + turn_to * i / 7 for i in range(8)]) * zoom     # box corners are air
        a = {"yaw": yaw, "pitch": pitch, "dist": base}
        b = dict(a)
        cam = s["camera"]
        if cam == "orbit":
            b["yaw"] = yaw + 70
        elif cam == "macro":                     # close and low on the target, a slow creep in and around; the
            a.update(dist=base * 1.15, pitch=10.0)   # creep ends at the fitted distance, never inside it
            b.update(a, dist=base, yaw=yaw + 12)
        elif cam == "push_in":
            a["dist"], b["dist"] = base * 1.18, base
        elif cam == "pull_out":                  # starts close on the middle, ends where everything fits
            a["dist"], b["dist"] = base * 0.8, base
        for f, k, first in ((f0, a, True), (max(f0 + 1, f1), b, False)):
            out.append({"frame": f, "target": [round(x, 4) for x in c], "only": only,
                        "yaw": round(k["yaw"], 3), "pitch": round(k["pitch"], 3), "dist": round(k["dist"], 4),
                        "lens": LENS, "cut": first and n > 0})
    return out


def normalize(beat: dict, seconds: float, w: int, h: int, narration: str = "", starts: list[float] | None = None,
              offset: float = 0.0, style: str | None = None, assets: dict | None = None, zoom: float = 1.0) -> dict:
    """The full render spec blender_assembly.py reads: defaults filled, numbers clamped, every "at" in frames.
    style: the topic guide's default when the beat names none. assets: {"models": {words: gltf}}."""
    assets = assets or {}
    seconds = _num(seconds, 1.5, 30, 6)
    frames = max(36, int(round(seconds * FPS)))
    st = beat.get("style") if beat.get("style") in STYLES else (style if style in STYLES else "toon")
    T = lambda at, d: 1 + int(round(when(at, narration, seconds, starts, offset, d) * FPS))  # noqa: E731
    parts = []
    for i, p in enumerate([p for p in beat.get("parts") or [] if isinstance(p, dict)][:MAX_PARTS]):
        if not ID.match(str(p.get("id", ""))) or p.get("shape") not in SHAPES:
            continue
        o = {"id": p["id"], "shape": p["shape"], "dims": [round(x, 4) for x in dims(p)],
             "at": [round(_num(v, -2, 2, 0.0), 4) for v in ((p.get("at") or []) + [0, 0, 0])[:3]],
             "color": colour(p.get("color"), i),
             "material": p.get("material") if p.get("material") in MATERIALS else "matte",
             "label": " ".join(str(p.get("label") or "").split()[:3])}
        if p["shape"] == "model":
            f = (assets.get("models") or {}).get(str(p.get("model") or ""))
            if f and Path(f).exists():
                o["file"] = str(f)
                v = p.get("turn") if isinstance(p.get("turn"), (list, tuple)) and len(p["turn"]) == 3 else (0, 0, 0)
                o["turn"] = [_num(a, -360, 360, 0.0) for a in v]
            else:                                     # offline / not found: a rounded block stands in
                o["shape"] = "block"
        parts.append(o)
    ids = [p["id"] for p in parts]
    moves = []
    for m in [m for m in beat.get("moves") or [] if isinstance(m, dict)][:MAX_MOVES]:
        if m.get("do") not in MOVES or (m.get("part") not in ids and not (m.get("do") == "explode" and m.get("part") == "all")):
            continue
        o = {"part": m["part"], "do": m["do"], "frame": T(m.get("at"), 0.1 + 0.6 * len(moves) / max(1, MAX_MOVES)),
             "frames": {"drop": 14, "snap": 10, "slide": 16, "explode": 20, "swap": 8}[m["do"]]}
        if m.get("from") is not None and m["do"] in ("snap", "slide"):
            o["from"] = [round(_num(v, -4, 4, 0.0), 4) for v in (list(m["from"]) + [0, 0, 0])[:3]]
        if m["do"] == "swap":
            if m.get("material") not in MATERIALS:
                continue
            o["material"] = m["material"]
        if m["do"] == "explode":
            o["back"] = bool(m.get("back"))
        moves.append(o)
    entered = {m["part"] for m in moves if m["do"] in ("drop", "snap", "slide")}
    for p in parts:
        first = min((m["frame"] for m in moves if m["part"] == p["id"] and m["do"] in ("drop", "snap", "slide")),
                    default=None)
        nudged = any(m["part"] == p["id"] and m["frame"] == first and m["do"] == "slide" and m.get("from")
                     and math.dist(m["from"], p["at"]) <= NUDGE for m in moves)
        p["appear"] = first if p["id"] in entered and not nudged else 1
    shots = []
    for s in [s for s in beat.get("shots") or [] if isinstance(s, dict) and s.get("camera") in CAMERAS][:MAX_SHOTS]:
        tgt = s.get("target") if s.get("target") in ids else "all"
        shots.append({"camera": s["camera"], "target": tgt, "frame": T(s.get("at"), 0.0)})
    shots = sorted(shots or [{"camera": "orbit", "target": "all", "frame": 1}], key=lambda s: s["frame"])
    shots[0]["frame"] = 1
    dedup = []
    for s in shots:                                  # two shots on one frame: the later one wins
        if dedup and s["frame"] - dedup[-1]["frame"] < 12:
            if s["frame"] == dedup[-1]["frame"] or len(dedup) > 1:
                dedup[-1] = {**s, "frame": dedup[-1]["frame"]}
                continue
            s = {**s, "frame": dedup[-1]["frame"] + 12}
        dedup.append(s)
    effects = []
    for e in [e for e in beat.get("effects") or [] if isinstance(e, dict)][:MAX_EFFECTS]:
        if e.get("kind") not in EFFECTS or e.get("part") not in ids:
            continue
        if e["kind"] == "current" and e.get("to") not in ids:
            continue
        o = {"kind": e["kind"], "part": e["part"], "frame": T(e.get("at"), 0.5)}
        if e["kind"] == "current":
            o["to"] = e["to"]
        effects.append(o)
    captions = []
    for c in [c for c in beat.get("captions") or [] if isinstance(c, dict)][:MAX_CAPTIONS]:
        text = " ".join(str(c.get("text", "")).split()[:3]).upper()
        if text:
            captions.append({"text": text, "frame": T(c.get("at"), 0.2)})
    captions.sort(key=lambda c: c["frame"])
    for a, b in zip(captions, captions[1:] + [None]):
        a["until"] = (b["frame"] - 1) if b else frames
    return {"style": st, "frames": frames, "fps": FPS, "w": int(w), "h": int(h), "samples": 16,
            "parts": parts, "moves": moves, "shots": dedup, "effects": effects, "captions": captions,
            "camera": camera_keys(dedup, parts, frames, int(w), int(h), zoom, moves) if parts else [],
            "label": str(beat.get("label") or "")[:60]}


# ----------------------------------------------------------------------------- render
def key(spec: dict) -> str:
    raw = json.loads(json.dumps(spec))
    for p in raw["parts"]:
        if p.get("file") and Path(p["file"]).is_file():
            p["file"] = hashlib.sha256(Path(p["file"]).read_bytes()).hexdigest()[:16]
    raw["script"] = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()[:12] if SCRIPT.exists() else ""
    return hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:16]


def command(blender: str, spec_file: Path, out: Path, mode: str = "render") -> list[str]:
    return [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(SCRIPT), "--",
            "--spec", str(spec_file), "--out", str(out), "--mode", mode]


def check_frames(spec: dict) -> list[int]:
    """A few frames per shot for the stills check: just after it starts, the middle, just before it ends,
    and the frame after each move lands."""
    fr = set()
    shots = spec["shots"]
    for n, s in enumerate(shots):
        end = shots[n + 1]["frame"] - 1 if n + 1 < len(shots) else spec["frames"]
        fr.update({s["frame"] + 2, (s["frame"] + end) // 2, max(s["frame"], end - 2)})
    for m in spec["moves"]:
        fr.add(min(spec["frames"], m["frame"] + m["frames"] + 2))
    return sorted(f for f in fr if 1 <= f <= spec["frames"])


def problems_in(report: dict) -> list[str]:
    """Parts out of frame in the stills check (blender_assembly.py --mode check writes report.json). The camera
    pulling back fixes these, so render_spec retries on them."""
    return [f"frame {f['frame']}: {pid} is out of frame" for f in report.get("frames", [])
            for pid in f.get("out_of_frame", [])]


def overlaps_in(report: dict) -> list[str]:
    """Parts sinking into each other at a checked frame, after their moves (a camera move can't fix it: noted)."""
    seen, out = set(), []
    for f in report.get("frames", []):
        for a, b in f.get("overlaps", []):
            if (a, b) not in seen:
                seen.add((a, b))
                out.append(f"frame {f['frame']}: {a} and {b} overlap")
    return out


def _run(blender: str, spec: dict, folder: Path, mode: str, lock, log, timeout: int) -> tuple[int, str]:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    from contextlib import nullcontext
    with (lock() if lock else nullcontext()):
        r = subprocess.run(command(blender, folder / "spec.json", folder, mode), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    text = (r.stdout or "") + (r.stderr or "")
    (folder / f"blender-{mode}.log").write_text(text, encoding="utf-8")
    return r.returncode, text


def render_spec(blender: str, make_spec, cache: Path, lock=None, log=print, timeout: int = 3600,
                tries: int = 3) -> dict | None:
    """Check stills first, then render the whole clip to cache/<key>/f_0001.png...
    make_spec(zoom) returns a spec; when the check finds a part out of frame the camera pulls back (zoom 1.25,
    1.55) and the check runs again. Returns the clip record (with "checks") or None."""
    zoom, report, spec = 1.0, {}, None
    for attempt in range(tries):
        spec = make_spec(zoom)
        spec["check_frames"] = check_frames(spec)
        out = cache / key(spec)
        if (out / f"f_{spec['frames']:04d}.png").exists():
            rep = json.loads((out / "report.json").read_text(encoding="utf-8")) if (out / "report.json").exists() else {}
            return _clip(spec, out, problems_in(rep) + overlaps_in(rep))
        chk = out.with_name(out.name + ".check")
        shutil.rmtree(chk, ignore_errors=True)
        log(f"assembly: checking {len(spec['check_frames'])} stills ({len(spec['parts'])} parts, "
            f"{len(spec['shots'])} shots{', camera pulled back' if zoom > 1 else ''})")
        try:
            code, text = _run(blender, spec, chk, "check", lock, log, 900)
        except (subprocess.SubprocessError, OSError) as e:
            log(f"assembly: check failed ({e})")
            return None
        if code or not (chk / "report.json").exists():
            log("assembly: check failed:\n" + "\n".join(text.strip().splitlines()[-8:]))
            return None
        report = json.loads((chk / "report.json").read_text(encoding="utf-8"))
        bad = problems_in(report)
        if not bad:
            break
        log(f"assembly: {len(bad)} problem(s) in the stills: {'; '.join(bad[:3])}")
        zoom = (1.25, 1.55, 1.55)[attempt]
    tmp = out.with_name(out.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    log(f"assembly: rendering {spec['frames']} frames ({spec['style']})")
    try:
        code, text = _run(blender, spec, tmp, "render", lock, log, timeout)
    except (subprocess.SubprocessError, OSError) as e:
        log(f"assembly: render failed ({e})")
        return None
    if code or not (tmp / f"f_{spec['frames']:04d}.png").exists():
        log(f"assembly: render failed (exit {code}):\n" + "\n".join(text.strip().splitlines()[-8:]))
        return None
    (tmp / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for f in sorted((out.with_name(out.name + ".check")).glob("still_*.png")):
        shutil.copyfile(f, tmp / f.name)                # keep the stills next to the clip for review
    shutil.rmtree(out.with_name(out.name + ".check"), ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    tmp.rename(out)
    return _clip(spec, out, problems_in(report) + overlaps_in(report))


def _clip(spec: dict, out: Path, problems: list[str]) -> dict:
    return {"frames": str(out / "f_%04d.png"), "fps": spec["fps"], "w": spec["w"], "h": spec["h"], "loop": False,
            "start_number": 1, "checks": problems, "records": [{
                "path": str(out), "licence": "own-render", "commercial_ok": True, "engine": "blender",
                "source_url": "https://www.blender.org/about/license/",
                "note": "rendered by Blender (GPL tool; output is ours) from our own assembly script"}]}


def wanted(beat: dict) -> list[str]:
    return [str(p["model"]) for p in beat.get("parts") or []
            if isinstance(p, dict) and p.get("shape") == "model" and p.get("model")][:1]


def render(cfg: dict, beat: dict, seconds: float, w: int, h: int, lib: Path, narration: str = "",
           starts: list[float] | None = None, offset: float = 0.0, style: str | None = None, get=None, lock=None,
           log=print) -> dict | None:
    """An assembly beat as a transparent clip ({"frames", "fps", "w", "h", "loop", "checks", "records"}) or None."""
    from engines import blender_shot
    blender = blender_shot.exe(cfg)
    if not blender:
        return None
    problems = check(beat)
    if problems:
        log("assembly: not rendered: " + "; ".join(problems))
        return None
    assets, records = {"models": {}}, []
    for words in wanted(beat):
        try:
            m = blender_shot.find_model(words, lib, get)
        except Exception as e:                                  # noqa: BLE001 - offline: a block stands in
            log(f"assembly: model {words!r} skipped ({e})")
            m = None
        if m:
            assets["models"][words] = m["gltf"]
            records.append(m["record"])
    clip = render_spec(blender, lambda z: normalize(beat, seconds, w, h, narration, starts, offset, style, assets, z),
                       lib / "renders" / "assembly", lock, log)
    if clip:
        clip["records"] = records + clip["records"]
    return clip
