"""Check visual beats before rendering, so the writer can fix them in its revision loop."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engines import assembly_spec  # noqa: E402  (plain Python: the 3D assembly beat's vocabulary and checks)
from engines import blender_spec  # noqa: E402  (plain Python: the scene beat's vocabulary and checks)
from engines import notation  # noqa: E402  (plain Python: the score beat's vocabulary and checks)

REQUIRED = {"statement": ["text"], "equation": ["tex"], "plot": ["expr"], "sum_of": ["terms"],
            "bars": ["labels", "values"], "compare": ["left", "right"], "steps": ["items"],
            "number": ["value"], "timeline": ["events"], "keep": [],
            "keyboard": ["notes"], "diagram": ["nodes"], "manim": ["code"],
            # pictures of real things (visuals/assets.py fetches them; engines/blender_shot.py and effectcraft_title.py)
            "icon": ["name"], "icons": ["names"], "image": ["query"], "object": [], "title": ["text"],
            # a picture of an idea drawn by a local image model through ComfyUI (engines/comfy_images.py)
            "illustration": ["prompt"],
            # an animated Blender scene (2d / 2.5d / 3d) from a small spec: engines/blender_spec.py
            "scene": ["items"],
            # toon 3D parts that drop in, snap together or explode apart (engines/assembly_spec.py)
            "assembly": ["parts"],
            # sheet music engraved by MuseScore (engines/notation.py): notes or chords
            "score": [],
            # live audio visualizers: need the segment's "demo" recipe
            "live": ["panels"], "scope": [], "spectrum": [], "spectrogram": [], "waveform": [],
            "envelope": [], "chain": [], "meter": []}
LIVE = {"live", "scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter"}
SOURCES = {"osc", "noise", "chord", "additive", "fm", "file", "synth"}
EFFECTS = {"lowpass", "highpass", "ladder", "gain", "distortion", "compressor", "limiter", "chorus", "phaser",
           "delay", "reverb", "bitcrush", "tremolo", "pan"}
SHAPES = {"coin", "block"}                     # object beats Blender builds itself; anything else is a "model" search
ANCHOR_TYPES = {"keyboard": ["notes"], "icon": ["name"], "image": ["query"]}
PLACES = {"top", "bottom", "left", "right"}
SAFE = {"sin", "cos", "tan", "exp", "log", "sqrt", "abs", "pi", "e", "sinh", "cosh", "tanh",
        "arctan", "floor", "sign", "maximum", "minimum", "x"}

DSL_DOC = """Each segment has "visual": one beat, chosen from:
  {"type":"statement","text":"max 10 words","sub":"optional, max 8 words"}
  {"type":"equation","tex":"LaTeX, e.g. E = mc^2","note":"optional short label"}  (chemical formulas upright: \\mathrm{H_2O})
  {"type":"plot","expr":"numpy expression in x, e.g. exp(-0.3*x)*sin(4*x)","x":[0,10],"label":"short"}
  {"type":"sum_of","terms":["sin(x)","0.5*sin(3*x)"],"labels":["1 Hz","3 Hz"],"x":[0,6.28]}
  {"type":"bars","labels":["A","B"],"values":[3,5],"unit":"%","colors":["blue","red"]}  (colors optional: blue, red, green, yellow, amber, purple or #hex; use them when colour carries meaning)
  {"type":"compare","left":{"title":"...","text":"..."},"right":{"title":"...","text":"..."}}
  {"type":"steps","items":["max 5 short items"]}
  {"type":"number","value":44100,"unit":"samples per second","label":"short"}
  {"type":"timeline","events":[{"at":"1807","label":"short"}]}
  {"type":"keep"}   (keep the previous picture, emphasise it)
  {"type":"keyboard","notes":["C4","E4","G4"],"label":"C major","labels":["root","third","fifth"]}  piano keys lit (theory)
  {"type":"diagram","nodes":["Mic","EQ","Compressor","Speaker"],"highlight":2}  boxes joined by arrows (signal flow, processes; max 6)
  {"type":"icon","name":"fluent-emoji-flat:coin","label":"short"}  one icon of a real thing: object, brand, person, place
  {"type":"icons","names":["fluent-emoji-flat:bank","mdi:arrow-right","fluent-emoji-flat:mobile-phone"],"labels":["Bank","","Phone"]}
     2-4 icons in a row (a flow between real things). Names are Iconify ids from these sets: fluent-emoji-flat and noto
     (colour objects, people, places, food, vehicles), mdi and tabler (line icons, arrows), simple-icons (brand logos,
     e.g. simple-icons:bitcoin), cryptocurrency-color (coins). Use the plain English name of the thing; when an id
     does not exist the closest icon is used.
  {"type":"image","query":"Wikimedia Commons search words","label":"short"}  a real photo or painting of a person,
     place or historical object, with a slow zoom. Only for things that exist in photos; never for ideas.
  {"type":"illustration","prompt":"what the picture shows, in plain words","label":"short"}  a drawn picture of an
     idea, metaphor or imagined scene (drawn in code with Code2Image, or a local image model). Describe one subject and its setting; no text, no real
     people or brands in it. Use it when no photo, icon or diagram fits; at most 3 per video.
  {"type":"object","shape":"coin","icon":"simple-icons:bitcoin","label":"short"}  a 3D object turning slowly (Blender):
     shape coin or block (a cube) with an icon on its face, or {"type":"object","model":"vintage car"} for a free 3D model
  {"type":"title","text":"max 8 words"}  animated kinetic title for the hook or the one line to remember (once per video)
SCENE_DOC_MARKER
ASSEMBLY_DOC_MARKER
SCORE_DOC_MARKER
PICTURES: when a line names a concrete thing (an object, a brand, a person, a place, a machine), show that thing with
  icon, icons, image or object before reaching for a box diagram or a statement. Use a scene when the idea moves
  (something spins, layers separate, a path draws, objects meet in 3D); at most 2-3 scenes per video (they are slow
  to render). Mix beat types across the video.
ANCHOR (optional, at most one per script, next to "segments"):
  "anchor": {"type":"keyboard","notes":["C4","E4","G4"],"from":"s02","to":"s06","place":"top"}
  keeps one object on screen from segment "from" to segment "to" (at least 2 segments) while the other pictures appear
  beside it (place top or bottom). Types: keyboard, icon (with "name"), image (with "query"). Inside its range a
  keyboard beat lights its notes on the anchored keyboard instead of drawing a new one. Use it when several lines in a
  row keep referring to the same object (a piano keyboard while explaining chords, scales or inversions), and whenever
  the TOPIC GUIDE asks for one: then the anchor is required, set "from"/"to" around those lines. Otherwise leave it out.
  {"type":"manim","code":"..."}  LAST RESORT when nothing above fits: a few lines of Manim that build mobjects and assign
     result = <mobject>. Only Manim shapes/Text/MathTex/Axes/VGroup, np.sin/cos/linspace..., colours ACC INK MUTED,
     sizes STAGE_W STAGE_H; curves only as curve("sin(x)",[0,6.3]) or graph(ax,"sin(x)"); no imports, no functions, no while; for-loops only over range(n<=200); max 40 lines.
AUDIO DEMOS (music and audio lessons). A segment may add "demo": a sound the viewer hears after the line
(or beneath it with "mode":"under"), rendered from a recipe:
  {"source":{"type":"osc","wave":"saw","freq":110,"dur":3},        types: osc (sine/square/saw/triangle), noise
                                                                    (white/pink), chord (notes ["C4","E4"]), additive
                                                                    (partials [[ratio,amp]]), fm (carrier, ratio, index),
                                                                    synth (a real instrument, below)
   "envelope":{"a":0.01,"d":0.2,"s":0.7,"r":0.3},
   "chain":[{"fx":"lowpass","cutoff":[200,4000]}],                 fx: lowpass, highpass, ladder, gain, distortion,
                                                                    compressor, limiter, chorus, phaser, delay, reverb,
                                                                    bitcrush, tremolo, pan; [start,end] = automation
   "compare":"dry_then_wet"}                                       optional: play it dry, then processed
  A real instrument (Surge XT) instead of an oscillator, when the lesson is about how an instrument sounds:
  {"source":{"type":"synth","patch":"electric piano","notes":["C4","E4","G4"],"play":"chord","dur":3}}
     patch: SYNTH_PATCHES. play: chord (together), arp (one after another
     across dur) or sequence (with "durations": seconds per note). Envelope and chain still apply after it.
  Keep demos 2-5 s.
SOUND EFFECTS: a segment may add "sfx": "impact" or ["pop","rise"] or {"tag":"rise","at":"end"} (at: start|middle|end)
  for a moment that deserves one (a reveal, a number landing). Built in: whoosh, rise, click, pop, impact; other tags
  only if the library has them. At most one cue per segment, two or three per video; never under a demo. Its visual is a live visualizer that moves with the sound:
  {"type":"scope"} {"type":"spectrum"} {"type":"spectrogram"} {"type":"waveform"} {"type":"envelope"}
  {"type":"chain"} {"type":"meter"} or {"type":"live","panels":["scope","spectrum"],"titles":["waveform","spectrum"]}
Expressions may use only x, sin, cos, tan, exp, log, sqrt, abs, pi, e, sinh, cosh, tanh, arctan, floor, sign.
On-screen text never repeats the narration; it labels. The first segment's visual must show the key idea at once."""
DSL_DOC = DSL_DOC.replace("SCENE_DOC_MARKER", blender_spec.DOC.strip("\n"))   # one source for the scene vocabulary
DSL_DOC = DSL_DOC.replace("ASSEMBLY_DOC_MARKER", assembly_spec.DOC.strip("\n"))
DSL_DOC = DSL_DOC.replace("SCORE_DOC_MARKER", notation.DOC.strip("\n"))
from sound import plugins as _plugins  # noqa: E402  (plain Python: the synth patch words)
DSL_DOC = DSL_DOC.replace("SYNTH_PATCHES", ", ".join(_plugins.PATCHES))


_S = {"type": "string", "minLength": 1}
_SS = {"type": "array", "items": {"type": "string"}}
_NUM = {"type": "number"}
FIELDS = {"text": _S, "tex": _S, "expr": _S, "code": _S, "terms": {**_SS, "minItems": 1},
          "labels": {**_SS, "minItems": 1}, "values": {"type": "array", "items": _NUM, "minItems": 1},
          "left": {"type": "object"}, "right": {"type": "object"}, "items": {**_SS, "minItems": 1},
          "value": _NUM, "events": {"type": "array", "items": {"type": "object"}, "minItems": 1},
          "notes": {"type": "array", "minItems": 1}, "nodes": {**_SS, "minItems": 2}, "panels": {**_SS, "minItems": 1},
          "name": _S, "names": {**_SS, "minItems": 2}, "query": _S, "prompt": _S}


def beat_schema() -> dict:
    """JSON Schema for one visual beat: exactly one of the types above, with the fields that type needs.
    Passed to the model with every script reply, so a backend that enforces schemas (LM Studio, Ollama,
    claude -p --json-schema) cannot invent a type ("video") or leave a beat empty; the rest is check() below."""
    # types that need no field share one branch: the schema goes on claude's command line, which cmd.exe caps
    bare = [t for t, req in REQUIRED.items() if not req and t != "scene"]
    return {"anyOf": [{"type": "object", "required": ["type", *req],
                       "properties": {"type": {"enum": [t]},
                                      **({"scene": blender_spec.schema, "assembly": assembly_spec.schema}[t]() if t in ("scene", "assembly")
                                         else {k: FIELDS[k] for k in req})}}
                      for t, req in REQUIRED.items() if t not in bare]
            + [{"type": "object", "required": ["type"], "properties": {"type": {"enum": bare}}}]}


def anchor_schema() -> dict:
    """JSON Schema for a script's optional "anchor": one object kept on screen across a range of segments."""
    return {"type": "object", "required": ["type", "from", "to"],
            "properties": {"type": {"enum": list(ANCHOR_TYPES)}, "from": {"type": "string", "pattern": r"^s\d{2,3}$"},
                           "to": {"type": "string", "pattern": r"^s\d{2,3}$"}, "place": {"enum": sorted(PLACES)},
                           "name": _S, "query": _S, "notes": {"type": "array"}}}


def anchor_range(script: dict) -> tuple[dict | None, set[str]]:
    """(anchor, ids of the segments it stays on screen for); (None, set()) when the script has none or it is broken."""
    a = script.get("anchor")
    if not isinstance(a, dict) or check_anchor(script):
        return None, set()
    ids = [s.get("id") for s in script.get("segments", [])]
    i, j = ids.index(a["from"]), ids.index(a["to"])
    return a, set(ids[i:j + 1])


def split_stage(place: str | None, full: tuple, vertical: bool) -> tuple[tuple, tuple]:
    """(anchor box, beat box) as (width, height, centre x, centre y) for an anchor's place. Phones split the stage
    top/bottom, 16:9 left/right; a place that doesn't fit the orientation is turned (top <-> left, bottom <-> right)."""
    W, H, X, Y = full
    pl = place or ("top" if vertical else "left")
    pl = {"left": "top", "right": "bottom"}.get(pl, pl) if vertical else {"top": "left", "bottom": "right"}.get(pl, pl)
    gap = 0.3
    if pl in ("top", "bottom"):
        ah = H * 0.36
        bh = H - ah - gap
        top, bottom = Y + H / 2, Y - H / 2
        if pl == "top":
            return (W, ah, X, top - ah / 2), (W, bh, X, bottom + bh / 2)
        return (W, ah, X, bottom + ah / 2), (W, bh, X, top - bh / 2)
    aw = W * 0.42
    bw = W - aw - gap
    left, right = X - W / 2, X + W / 2
    if pl == "left":
        return (aw, H, left + aw / 2, Y), (bw, H, right - bw / 2, Y)
    return (aw, H, right - aw / 2, Y), (bw, H, left + bw / 2, Y)


def check_anchor(script: dict) -> list[str]:
    a = script.get("anchor")
    if a is None:
        return []
    if not isinstance(a, dict):
        return ["anchor must be an object"]
    t = a.get("type")
    if t not in ANCHOR_TYPES:
        return [f"anchor type {t!r} is not one of {', '.join(ANCHOR_TYPES)}"]
    errs = [f"anchor {t} needs {k}" for k in ANCHOR_TYPES[t] if not a.get(k)]
    ids = [s.get("id") for s in script.get("segments", [])]
    for k in ("from", "to"):
        if a.get(k) not in ids:
            errs.append(f"anchor {k} {a.get(k)!r} is not a segment id")
    if not errs and ids.index(a["to"]) <= ids.index(a["from"]):
        errs.append("anchor must cover at least 2 segments (from before to)")
    if a.get("place") is not None and a.get("place") not in PLACES:
        errs.append(f"anchor place {a.get('place')!r} is not one of {', '.join(sorted(PLACES))}")
    if not errs and t == "keyboard":
        errs += [e.replace("anchor: keyboard", "anchor keyboard") for e in
                 check([{"id": "anchor", "visual": {"type": "keyboard", "notes": a["notes"]}}])]
    return errs


# Names models use for the beats above. Renaming is lossless; anything else is left for the revision loop.
ALIASES = {"comparison": "compare", "versus": "compare", "vs": "compare", "contrast": "compare",
           "text": "statement", "text_overlay": "statement", "caption": "statement",
           "quote": "statement", "headline": "statement", "callout": "statement", "title_card": "title",
           "kinetic_title": "title", "kinetic_text": "title", "emoji": "icon", "logo": "icon", "symbol": "icon",
           "icon_row": "icons", "photo": "image", "picture": "image", "photograph": "image", "3d": "object",
           "drawing": "illustration", "generated_image": "illustration", "artwork": "illustration",
           "model": "object", "3d_object": "object",
           "list": "steps", "bullets": "steps", "bullet_list": "steps", "bullet_points": "steps", "checklist": "steps",
           "process": "steps", "flow": "diagram", "flowchart": "diagram", "flow_diagram": "diagram",
           "network": "diagram", "chart": "bars", "bar_chart": "bars", "bar": "bars", "graph": "plot",
           "function": "plot", "curve": "plot", "formula": "equation", "math": "equation", "latex": "equation",
           "stat": "number", "big_number": "number", "counter": "number", "history": "timeline"}
FIELD_ALIASES = {"text": ["title", "label", "caption", "headline", "content", "heading"],
                 "items": ["points", "bullets", "list", "steps", "nodes"], "nodes": ["items", "steps", "boxes"],
                 "tex": ["formula", "latex", "equation"], "events": ["items"],
                 "name": ["icon", "id", "emoji", "logo"], "names": ["icons", "items"],
                 "query": ["search", "subject", "description", "prompt"]}


def short_text(seg: dict, words: int = 8) -> str:
    """A few words for a beat that has none: the line's on_screen note, else the start of its first sentence."""
    for o in seg.get("on_screen") or []:
        if str(o).strip() and len(str(o).split()) <= 12:
            return str(o).strip()
    first = re.split(r"(?<=[.!?…])\s+", str(seg.get("narration") or "").strip())[0]
    w = first.split()
    return " ".join(w[:words]).rstrip(",;:.") + ("…" if len(w) > words else "")


# Assembly part shapes that a scene beat can draw itself; any other part becomes a model search by its name.
_PART_TO_SCENE = {"cube": "cube", "block": "block", "plate": "block", "cylinder": "cylinder", "rod": "cylinder",
                  "disc": "coin", "coin": "coin", "sphere": "sphere", "cone": "cone", "torus": "torus",
                  "ring": "torus", "capsule": "cylinder"}


def fix_expr(expr: str) -> str | None:
    """A model's expression made safe without changing what it draws much: Python's "A if cond else B" keeps A
    (seen with qwen3.5-9b, 2026-12-18: the same if/else came back three revisions running), max/min become
    numpy's maximum/minimum, np./math. prefixes go, ^ becomes **. None when the result is still not allowed."""
    e = str(expr or "").strip()
    if not e:
        return None
    m = re.match(r"^(.*?)\s+if\s+.+?\s+else\s+.+$", e)
    if m:
        e = m.group(1).strip()
    e = re.sub(r"\b(np|numpy|math)\.", "", e)
    e = re.sub(r"\bmax\(", "maximum(", e)
    e = re.sub(r"\bmin\(", "minimum(", e)
    e = e.replace("^", "**")
    if e.count("(") != e.count(")") or _expr_ok(e):
        return None
    return e


def assembly_as_scene(b: dict) -> dict | None:
    """An assembly with fewer than two parts is one object: the same object as a 3D scene beat (the check's own
    advice). Its shape stays when a scene can draw it, else the part's name becomes a model search."""
    parts = [p for p in (b.get("parts") or []) if isinstance(p, dict)]
    if not parts or len(parts) >= 2:
        return None
    p = parts[0]
    shape = _PART_TO_SCENE.get(str(p.get("shape") or "").lower())
    name = str(p.get("label") or p.get("name") or b.get("label") or "").strip()
    if shape:
        item = {"kind": "shape", "shape": shape, "size": 0.5, "motion": "spin"}
    elif name:
        item = {"kind": "model", "model": " ".join(name.split()[:3])}
    else:
        return None
    if p.get("color"):
        item["color"] = p["color"]
    if p.get("material") == "metal":
        item["finish"] = "metal"
    if name and item["kind"] == "shape":
        item["label"] = " ".join(name.split()[:4])
    shots = [x for x in (b.get("shots") or []) if isinstance(x, dict)]
    cam = shots[0].get("camera") if shots else None
    out = {"type": "scene", "style": "3d", "camera": cam if cam in blender_spec.CAMERAS else "push_in", "items": [item]}
    if b.get("label"):
        out["label"] = b["label"]
    return out


def _slug(x) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", str(x or "").lower()).strip("_")
    s = re.sub(r"^[^a-z]+", "", s)[:24]
    return s or "part"


def _words_only(d: dict, keys) -> None:
    """A model sometimes writes ["orbit"] where "orbit" belongs: a one-word list becomes the word, any other
    non-text value for these keys is dropped, so the checks below compare words, not lists."""
    for k in keys:
        if k in d and not isinstance(d[k], str):
            v = d[k]
            if isinstance(v, list) and len(v) == 1 and isinstance(v[0], str):
                d[k] = v[0]
            elif not (k in ("from", "to") and isinstance(v, int)):
                d.pop(k)


def tidy_scene(b: dict) -> list[str]:
    """Optional words a scene beat got wrong, dropped or set to their default (the renderer's own defaults), so a
    wrong camera or colour word no longer costs the whole 3D picture. Items keep their content. Returns notes."""
    notes = []
    bs = blender_spec
    _words_only(b, ("style", "camera", "light", "label"))
    for it in b.get("items") or []:
        if isinstance(it, dict):
            _words_only(it, ("kind", "shape", "model", "text", "name", "query", "enter", "motion", "finish",
                             "color", "label", "from", "to"))
    if b.get("style") not in (None, *bs.STYLES):
        notes.append(f"style {b.get('style')!r} -> 3d")
        b["style"] = "3d"
    if b.get("camera") is not None and b.get("camera") not in bs.CAMERAS:
        notes.append(f"camera {b.pop('camera')!r} dropped")
    if b.get("camera") == "orbit" and b.get("style", "2d") != "3d":
        b["style"] = "3d"
    if "light" in b and b["light"] not in bs.LIGHT_WORDS:
        notes.append(f"light {b.pop('light')!r} dropped")
    if b.get("light") not in (None, "auto", "none") and b.get("style", "2d") != "3d":
        b["style"] = "3d"
    items = b.get("items")
    if not isinstance(items, list):
        return notes
    keep = []
    for it in items:
        if not isinstance(it, dict):
            continue
        if it.get("kind") not in bs.KINDS:                   # infer the kind from the field it does have
            guess = next((k for k, need in bs.KINDS.items() if need and all(it.get(f) not in (None, "", []) for f in need)), None)
            if not guess and it.get("shape") in bs.SHAPES:
                guess = "shape"
            if guess:
                notes.append(f"item kind {it.get('kind')!r} read as {guess!r}")
                it["kind"] = guess
        if it.get("kind") == "model" and not it.get("model"):
            src = next((it[k] for k in ("name", "label", "query", "object") if str(it.get(k) or "").strip()), None)
            if src:
                it["model"] = " ".join(str(src).split()[:3])
        if it.get("kind") == "shape" and it.get("shape") not in bs.SHAPES:
            nm = str(it.get("shape") or it.get("label") or "").strip()
            if nm:
                notes.append(f"shape {nm!r} searched as a model")
                it.update(kind="model", model=" ".join(nm.split()[:3]))
                it.pop("shape", None)
        if it.get("kind") == "text" and len(str(it.get("text", "")).split()) > 8:
            it["text"] = " ".join(str(it["text"]).split()[:6])
        for f, allowed in (("enter", bs.ENTERS), ("motion", bs.MOTIONS), ("finish", bs.FINISHES)):
            if f in it and it[f] not in allowed:
                notes.append(f"{f} {it.pop(f)!r} dropped")
        if it.get("color") and not (bs.HEX.match(str(it["color"])) or str(it["color"]).lower() in bs.COLOURS):
            notes.append(f"color {it.pop('color')!r} dropped")
        if it.get("kind") in bs.KINDS:
            keep.append(it)
    if keep and len(keep) != len(items):
        notes.append(f"{len(items) - len(keep)} item(s) with no kind dropped")
    if keep:
        b["items"] = keep[:bs.MAX_ITEMS]
    return notes


def tidy_assembly(b: dict, narration: str | None) -> list[str]:
    """The same for an assembly: bad ids made into short words (moves, shots and effects follow), an unknown shape
    becomes the part's model, and moves, shots, effects and captions that name nothing real are dropped. An "at"
    word the narration never says becomes a time (a third of the way in). Parts themselves are never dropped."""
    notes, A = [], assembly_spec
    _words_only(b, ("style", "label"))
    for key, ks in (("parts", ("shape", "color", "material", "label", "model")),
                    ("moves", ("part", "do", "material")), ("shots", ("camera", "target")),
                    ("effects", ("kind", "part", "to"))):
        for x in b.get(key) or []:
            if isinstance(x, dict):
                _words_only(x, ks)
    if b.get("style") not in (None, *A.STYLES):
        b["style"] = "toon"
    parts = [p for p in (b.get("parts") or []) if isinstance(p, dict)]
    rename = {}
    for p in parts:
        if p.get("id") and not (isinstance(p["id"], str) and A.ID.match(p["id"])):
            new = _slug(p["id"] if isinstance(p["id"], str) else " ".join(map(str, p["id"])) if isinstance(p["id"], list) else p["id"])
            if isinstance(p["id"], str):
                rename[p["id"]] = new
            notes.append(f"part id {p['id']!r} -> {new!r}")
            p["id"] = new
        if p.get("shape") not in A.SHAPES:
            nm = str(p.get("model") or p.get("label") or p.get("shape") or p.get("id") or "").strip()
            notes.append(f"part {p.get('id')}: shape {p.get('shape')!r} -> model {nm!r}")
            p.update(shape="model", model=" ".join(nm.split()[:3]))
        if p.get("color") and not (A.HEX.match(str(p["color"])) or str(p["color"]).lower() in A.COLOURS):
            p.pop("color")
        if p.get("material") and p["material"] not in A.MATERIALS:
            p.pop("material")
    models = [p for p in parts if p.get("shape") == "model"]
    for p in models[1:]:                                   # one model part at most: the rest as plain blocks
        p["shape"] = "block"
    ids = [p.get("id") for p in parts]

    def _at(x):
        a = x.get("at")
        if isinstance(a, str) and narration is not None and A.word_index(narration, a) is None:
            x["at"] = 0.3
            notes.append(f"\"at\" {a!r} is not said; at 0.3 of the segment")
    for key, ok in (("moves", lambda m: m.get("do") in A.MOVES and (m.get("part") in ids or
                                                                    (m.get("do") == "explode" and m.get("part") == "all"))),
                    ("shots", lambda s: s.get("camera") in A.CAMERAS),
                    ("effects", lambda e: e.get("kind") in A.EFFECTS and e.get("part") in ids and
                     (e.get("kind") != "current" or e.get("to") in ids)),
                    ("captions", lambda c: 1 <= len(str(c.get("text", "")).split()) <= 3)):
        lst = b.get(key)
        if not isinstance(lst, list):
            continue
        out = []
        for x in lst:
            if not isinstance(x, dict):
                continue
            for f in ("part", "target", "to"):
                if isinstance(x.get(f), str) and x[f] in rename:
                    x[f] = rename[x[f]]
            if key == "moves" and x.get("do") == "swap" and x.get("material") not in A.MATERIALS:
                x["material"] = "metal"
            if key == "shots" and x.get("target") not in (None, "all", *ids):
                x["target"] = "all"
            if ok(x):
                _at(x)
                out.append(x)
        if len(out) != len(lst):
            notes.append(f"{len(lst) - len(out)} of the {key} named nothing it can draw; dropped")
        b[key] = out
    return notes


def parts_as_scene(b: dict) -> dict | None:
    """Last 3D rung for an assembly that still breaks a rule (parts sinking into each other, say): the same parts
    side by side in a 3D scene, each popping in with its label. The build-up is lost, the objects are not."""
    parts = [p for p in (b.get("parts") or []) if isinstance(p, dict)][:6]
    if len(parts) < 2:
        return None
    items = []
    for i, p in enumerate(parts):
        shape = _PART_TO_SCENE.get(str(p.get("shape") or "").lower())
        name = str(p.get("model") or p.get("label") or p.get("id") or "").strip()
        it = {"kind": "shape", "shape": shape} if shape else {"kind": "model", "model": " ".join(name.split()[:3]) or "object"}
        x = round(-0.7 + 1.4 * i / (len(parts) - 1), 2)
        it.update({"at": [x, 0], "size": round(min(0.35, 1.2 / len(parts)), 2), "start": round(0.1 * i, 2)})
        if str(p.get("label") or "").strip():
            it["label"] = " ".join(str(p["label"]).split()[:4])
        if p.get("color") and (blender_spec.HEX.match(str(p["color"])) or str(p["color"]).lower() in blender_spec.COLOURS):
            it["color"] = p["color"]
        items.append(it)
    out = {"type": "scene", "style": "3d", "camera": "push_in", "items": items}
    if b.get("label"):
        out["label"] = b["label"]
    return out


def _wave_points(kind: str) -> list[list[float]]:
    if kind == "envelope":                          # attack, decay, sustain, release: the shape every ADSR has
        return [[-0.9, -0.6], [-0.55, 0.6], [-0.25, 0.15], [0.45, 0.15], [0.9, -0.6]]
    return [[round(-0.9 + 1.8 * i / 11, 3), round(0.45 * __import__("math").sin(i * 1.15), 3)] for i in range(12)]


def live_as_scene(seg: dict, b: dict) -> dict | None:
    """A sound visualizer without a sound to show (no demo in the segment) as a 3D scene that draws the shape it
    meant: a wave for waveform, scope and live; the ADSR shape for envelope. Other visualizers have no shape that
    is true without the sound, so they are left alone (None)."""
    t = b.get("type")
    if t not in ("waveform", "scope", "live", "envelope"):
        return None
    label = short_text(seg, 4) if (seg.get("on_screen") or seg.get("narration")) else ""
    item = {"kind": "line", "points": _wave_points(t), "color": "amber", "enter": "draw"}
    out = {"type": "scene", "style": "3d", "camera": "push_in", "items": [item]}
    if label:
        out["label"] = label
    return out


def repair(segments: list[dict], lossy: bool = False, scene_ok: bool = True) -> list[str]:
    """Fix beats in place without asking the model again. Always: known aliases (comparison -> compare) and
    misnamed fields (a diagram's "items" -> "nodes"), plus a statement's missing text from its on_screen note,
    a one-part assembly as a 3D scene, a plot expression written in Python (if/else, max) made safe, and icon
    names from their labels.
    With lossy=True (when the revision loop has given up): a sound visualizer with no demo becomes a 3D scene that
    draws its shape; any beat still broken becomes a statement with a few words of its line; the beat keeps
    "repaired_from" for the owner. scene_ok=False (a style without scene beats) skips the scene conversions.
    Returns what was changed."""
    notes = []
    for s in segments:
        sid, b = s.get("id"), s.get("visual")
        if not isinstance(b, dict):
            if lossy:
                s["visual"] = {"type": "statement", "text": short_text(s), "repaired_from": "none"}
                notes.append(f"{sid}: no visual; added a statement (check it)")
            continue
        t = str(b.get("type") or "").strip().lower().replace("-", "_").replace(" ", "_")
        if t not in REQUIRED and ALIASES.get(t):
            notes.append(f"{sid}: visual type {b.get('type')!r} renamed to {ALIASES[t]!r}")
            b.setdefault("repaired_from", b.get("type"))
            b["type"] = t = ALIASES[t]
        if t in REQUIRED:
            b["type"] = t
            for k in REQUIRED[t]:
                if k not in b:
                    src = next((a for a in FIELD_ALIASES.get(k, []) if b.get(a)), None)
                    if src:
                        b[k] = b.pop(src)
                        notes.append(f"{sid}: {t} field {src!r} renamed to {k!r}")
            if t == "sum_of" and b.get("terms") and any(_expr_ok(x) for x in b["terms"]):   # words, not maths
                b.setdefault("repaired_from", "sum_of")
                s["visual"] = b = {"type": "steps", "items": [str(x) for x in b["terms"]][:5],
                                   "repaired_from": b["repaired_from"]}
                notes.append(f"{sid}: sum_of terms are words, not expressions; shown as steps")
            if t == "assembly" and isinstance(b.get("parts"), list):   # a part without an id gets one
                taken = {str(x.get("id")) for x in b["parts"] if isinstance(x, dict) and x.get("id")}
                for i, part in enumerate(b["parts"], 1):
                    if isinstance(part, dict) and not part.get("id"):
                        base = re.sub(r"[^a-z0-9]+", "_", str(part.get("name") or part.get("label") or
                                                             part.get("shape") or "part").lower()).strip("_") or "part"
                        pid = base if base not in taken else f"{base}{i}"
                        part["id"] = pid
                        taken.add(pid)
                        notes.append(f"{sid}: assembly part {i} had no id; named it {pid!r}")
            if t == "statement" and not str(b.get("text") or "").strip() and short_text(s):
                b["text"] = short_text(s)
                notes.append(f"{sid}: statement had no text; used {b['text']!r}")
            if t == "plot" and isinstance(b.get("expr"), str):     # "expr, [0, 6]": the x range written into it
                m = re.match(r"^(.*?),\s*\[\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\]\s*$", b["expr"])
                if m and not _expr_ok(m.group(1)):
                    b["expr"], b["x"] = m.group(1).strip(), [float(m.group(2)), float(m.group(3))]
                    notes.append(f"{sid}: plot range moved out of the expression into x")
            if t in ("plot", "sum_of"):
                key, exprs = ("expr", [b.get("expr")]) if t == "plot" else ("terms", list(b.get("terms") or []))
                fixed = [x if not _expr_ok(str(x)) else fix_expr(x) for x in exprs]
                if exprs and all(fixed) and fixed != exprs:
                    b.setdefault("repaired_from", t)
                    b[key] = fixed[0] if t == "plot" else fixed
                    notes.append(f"{sid}: {t} expression made safe: {fixed[0] if t == 'plot' else fixed!r}")
            if t == "icons" and not b.get("names") and isinstance(b.get("labels"), list):
                names = [str(x).strip() for x in b["labels"] if str(x).strip()][:4]
                if len(names) >= 2:
                    b["names"] = names
                    notes.append(f"{sid}: icons had no names; searched by its labels")
            if t == "scene" and tidy_scene(b):
                notes.append(f"{sid}: scene words fixed")
            if t == "assembly":
                fixed = tidy_assembly(b, s.get("narration"))
                if fixed:
                    notes.append(f"{sid}: assembly: {'; '.join(fixed)[:200]}")
            if t == "assembly" and scene_ok and assembly_as_scene(b):
                old = b.get("repaired_from") or "assembly"
                s["visual"] = b = {**assembly_as_scene(b), "repaired_from": old}
                t = "scene"
                notes.append(f"{sid}: assembly with one part shown as a 3D scene of it")
        if lossy and scene_ok and isinstance(b, dict) and b.get("type") == "assembly" and check([s]):
            sc = parts_as_scene(b)
            if sc and not check([{**s, "visual": sc}]):
                s["visual"] = b = {**sc, "repaired_from": b.get("repaired_from") or "assembly"}
                t = "scene"
                notes.append(f"{sid}: assembly still broken; its parts shown side by side in a 3D scene")
        if lossy and scene_ok and isinstance(b, dict) and b.get("type") in LIVE and not s.get("demo"):
            sc = live_as_scene(s, b)
            if sc:
                s["visual"] = b = {**sc, "repaired_from": b.get("repaired_from") or b.get("type")}
                t = "scene"
                notes.append(f"{sid}: {b['repaired_from']} had no demo to show; drawn as a 3D line instead")
        first_keep = s is segments[0] and t == "keep"
        why = [e for e in check([s]) if "first visual cannot be keep" not in e] if lossy else []
        if lossy and (first_keep or why):
            old = b.get("repaired_from") or b.get("type")
            s["visual"] = {"type": "statement", "text": short_text(s), "repaired_from": old,
                           "why": (why[0] if why else "the first visual cannot be keep")[:300]}
            notes.append(f"{sid}: visual {old!r} could not be used ({s['visual']['why'][:160]}); "
                         "replaced by a statement (check it)")
    return notes


def repaired(segments: list[dict]) -> list[str]:
    """Warnings for the owner: beats the pipeline changed rather than the writer."""
    return [f"{s.get('id')}: visual was {s['visual']['repaired_from']!r}, now {s['visual'].get('type')!r} (auto-fixed)"
            for s in segments if isinstance(s.get("visual"), dict) and s["visual"].get("repaired_from")]


def _expr_ok(expr: str) -> str | None:
    names = set(re.findall(r"[A-Za-z_]\w*", str(expr)))
    bad = names - SAFE
    if bad:
        return f"names not allowed: {', '.join(sorted(bad))}"
    try:
        import safe_expr                                   # same allow-list the scene uses at render time
        safe_expr.check(expr)
    except SyntaxError as e:
        return f"syntax: {e.msg}"
    except ValueError as e:
        return str(e)
    return None


def check(segments: list[dict]) -> list[str]:
    errors = []
    for s in segments:
        sid, b = s.get("id"), s.get("visual")
        if not b:
            errors.append(f"{sid}: no visual beat")
            continue
        t = b.get("type")
        if t not in REQUIRED:
            errors.append(f"{sid}: unknown visual type {t!r}")
            continue
        missing = [k for k in REQUIRED[t] if k not in b]
        if missing:
            errors.append(f"{sid}: {t} needs {', '.join(missing)}")
            continue
        exprs = [b["expr"]] if t == "plot" else (b["terms"] if t == "sum_of" else [])
        for ex in exprs:
            why = _expr_ok(ex)
            if why:
                errors.append(f"{sid}: expression {ex!r}: {why} (one numpy expression in x: no if/else, "
                              "no max/min - use maximum(0, x) or minimum(1, x))")
        if t == "bars" and len(b["labels"]) != len(b["values"]):
            errors.append(f"{sid}: bars has {len(b['labels'])} labels but {len(b['values'])} values")
        if t in LIVE and not s.get("demo"):
            errors.append(f"{sid}: {t} needs an audio demo in this segment: add one next to its visual, e.g. "
                          '"demo": {"source": {"type": "osc", "wave": "saw", "freq": 110, "dur": 3}}, '
                          "or pick a picture that needs no sound")
        if s.get("demo"):
            d = s["demo"]
            src = d.get("source", {}).get("type", "osc")
            if src not in SOURCES:
                errors.append(f"{sid}: demo source {src!r} unknown")
            if src == "synth":
                from sound import plugins
                errors += [f"{sid}: demo {e}" for e in plugins.check(d.get("source", {}))]
            if float(d.get("source", {}).get("dur", 3)) > 8:
                errors.append(f"{sid}: demo longer than 8 s")
            for st in d.get("chain", []):
                if st.get("fx") not in EFFECTS:
                    errors.append(f"{sid}: demo effect {st.get('fx')!r} unknown")
        if t == "illustration":
            n = len(str(b["prompt"]).strip())
            if not n:
                errors.append(f"{sid}: illustration needs a prompt that says what to draw")
            elif n > 400:
                errors.append(f"{sid}: illustration prompt longer than 400 characters")
        if t == "keyboard":
            for n in b["notes"]:
                if not re.fullmatch(r"[A-Ga-g][#b]?-?\d", str(n)) and not isinstance(n, int):
                    errors.append(f"{sid}: keyboard note {n!r} must look like C4, F#3 or Bb2")
            if len(b["notes"]) > 8:
                errors.append(f"{sid}: keyboard lights at most 8 notes")
        if t == "diagram" and not (2 <= len(b["nodes"]) <= 6):
            errors.append(f"{sid}: diagram needs 2 to 6 nodes")
        if t == "manim":
            from freeform import check as ff_check
            errors += [f"{sid}: {e}" for e in ff_check(b["code"])]
        if t == "icons":
            if not 2 <= len(b["names"]) <= 4:
                errors.append(f"{sid}: icons shows 2 to 4 icons")
            if len(b.get("labels") or []) > len(b["names"]):
                errors.append(f"{sid}: icons has more labels than icons")
        if t in ("icon", "icons"):
            for n in [b["name"]] if t == "icon" else b["names"]:
                if not str(n).strip() or len(str(n)) > 80:
                    errors.append(f"{sid}: icon name {n!r} must be an Iconify id like mdi:bank")
        if t == "object":
            if b.get("shape") not in SHAPES and not str(b.get("model") or "").strip():
                errors.append(f"{sid}: object needs shape ({' or '.join(sorted(SHAPES))}) or model")
        if t == "scene":
            errors += [f"{sid}: scene {e}" for e in blender_spec.check(b)]
        if t == "assembly":
            errors += [f"{sid}: assembly {e}" for e in assembly_spec.check(b, s.get("narration"))]
        if t == "score":
            errors += [f"{sid}: {e}" for e in notation.check(b)]
        if t == "title" and len(str(b["text"]).split()) > 10:
            errors.append(f"{sid}: title text over 10 words")
        if t == "statement" and len(str(b["text"]).split()) > 12:
            errors.append(f"{sid}: statement text over 12 words")
    if segments and segments[0].get("visual", {}).get("type") == "keep":
        errors.append("s01: the first visual cannot be keep")
    return errors
