"""Check visual beats before rendering, so the writer can fix them in its revision loop."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

REQUIRED = {"statement": ["text"], "equation": ["tex"], "plot": ["expr"], "sum_of": ["terms"],
            "bars": ["labels", "values"], "compare": ["left", "right"], "steps": ["items"],
            "number": ["value"], "timeline": ["events"], "keep": [],
            "keyboard": ["notes"], "diagram": ["nodes"], "manim": ["code"],
            # pictures of real things (visuals/assets.py fetches them; engines/blender_shot.py and effectcraft_title.py)
            "icon": ["name"], "icons": ["names"], "image": ["query"], "object": [], "title": ["text"],
            # live audio visualizers: need the segment's "demo" recipe
            "live": ["panels"], "scope": [], "spectrum": [], "spectrogram": [], "waveform": [],
            "envelope": [], "chain": [], "meter": []}
LIVE = {"live", "scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter"}
SOURCES = {"osc", "noise", "chord", "additive", "fm", "file"}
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
  {"type":"object","shape":"coin","icon":"simple-icons:bitcoin","label":"short"}  a 3D object turning slowly (Blender):
     shape coin or block (a cube) with an icon on its face, or {"type":"object","model":"vintage car"} for a free 3D model
  {"type":"title","text":"max 8 words"}  animated kinetic title for the hook or the one line to remember (once per video)
PICTURES: when a line names a concrete thing (an object, a brand, a person, a place, a machine), show that thing with
  icon, icons, image or object before reaching for a box diagram or a statement. Mix beat types across the video.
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
                                                                    (partials [[ratio,amp]]), fm (carrier, ratio, index)
   "envelope":{"a":0.01,"d":0.2,"s":0.7,"r":0.3},
   "chain":[{"fx":"lowpass","cutoff":[200,4000]}],                 fx: lowpass, highpass, ladder, gain, distortion,
                                                                    compressor, limiter, chorus, phaser, delay, reverb,
                                                                    bitcrush, tremolo, pan; [start,end] = automation
   "compare":"dry_then_wet"}                                       optional: play it dry, then processed
  Keep demos 2-5 s.
SOUND EFFECTS: a segment may add "sfx": "impact" or ["pop","rise"] or {"tag":"rise","at":"end"} (at: start|middle|end)
  for a moment that deserves one (a reveal, a number landing). Built in: whoosh, rise, click, pop, impact; other tags
  only if the library has them. At most one cue per segment, two or three per video; never under a demo. Its visual is a live visualizer that moves with the sound:
  {"type":"scope"} {"type":"spectrum"} {"type":"spectrogram"} {"type":"waveform"} {"type":"envelope"}
  {"type":"chain"} {"type":"meter"} or {"type":"live","panels":["scope","spectrum"],"titles":["waveform","spectrum"]}
Expressions may use only x, sin, cos, tan, exp, log, sqrt, abs, pi, e, sinh, cosh, tanh, arctan, floor, sign.
On-screen text never repeats the narration; it labels. The first segment's visual must show the key idea at once."""


_S = {"type": "string", "minLength": 1}
_SS = {"type": "array", "items": {"type": "string"}}
_NUM = {"type": "number"}
FIELDS = {"text": _S, "tex": _S, "expr": _S, "code": _S, "terms": {**_SS, "minItems": 1},
          "labels": {**_SS, "minItems": 1}, "values": {"type": "array", "items": _NUM, "minItems": 1},
          "left": {"type": "object"}, "right": {"type": "object"}, "items": {**_SS, "minItems": 1},
          "value": _NUM, "events": {"type": "array", "items": {"type": "object"}, "minItems": 1},
          "notes": {"type": "array", "minItems": 1}, "nodes": {**_SS, "minItems": 2}, "panels": {**_SS, "minItems": 1},
          "name": _S, "names": {**_SS, "minItems": 2}, "query": _S}


def beat_schema() -> dict:
    """JSON Schema for one visual beat: exactly one of the types above, with the fields that type needs.
    Passed to the model with every script reply, so a backend that enforces schemas (LM Studio, Ollama,
    claude -p --json-schema) cannot invent a type ("video") or leave a beat empty; the rest is check() below."""
    return {"anyOf": [{"type": "object", "required": ["type", *req],
                       "properties": {"type": {"enum": [t]}, **{k: FIELDS[k] for k in req}}}
                      for t, req in REQUIRED.items()]}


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


def repair(segments: list[dict], lossy: bool = False) -> list[str]:
    """Fix beats in place without asking the model again. Always: known aliases (comparison -> compare) and
    misnamed fields (a diagram's "items" -> "nodes"), plus a statement's missing text from its on_screen note.
    With lossy=True (when the revision loop has given up): any beat still broken becomes a statement with a few
    words of its line, so the video always animates something; the beat keeps "repaired_from" for the owner.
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
            if t == "statement" and not str(b.get("text") or "").strip() and short_text(s):
                b["text"] = short_text(s)
                notes.append(f"{sid}: statement had no text; used {b['text']!r}")
        first_keep = s is segments[0] and t == "keep"
        if lossy and (first_keep or [e for e in check([s]) if "first visual cannot be keep" not in e]):
            old = b.get("repaired_from") or b.get("type")
            s["visual"] = {"type": "statement", "text": short_text(s), "repaired_from": old}
            notes.append(f"{sid}: visual {old!r} could not be used; replaced by a statement (check it)")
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
                errors.append(f"{sid}: expression {ex!r}: {why}")
        if t == "bars" and len(b["labels"]) != len(b["values"]):
            errors.append(f"{sid}: bars has {len(b['labels'])} labels but {len(b['values'])} values")
        if t in LIVE and not s.get("demo"):
            errors.append(f"{sid}: {t} needs an audio demo in this segment")
        if s.get("demo"):
            d = s["demo"]
            src = d.get("source", {}).get("type", "osc")
            if src not in SOURCES:
                errors.append(f"{sid}: demo source {src!r} unknown")
            if float(d.get("source", {}).get("dur", 3)) > 8:
                errors.append(f"{sid}: demo longer than 8 s")
            for st in d.get("chain", []):
                if st.get("fx") not in EFFECTS:
                    errors.append(f"{sid}: demo effect {st.get('fx')!r} unknown")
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
        if t == "title" and len(str(b["text"]).split()) > 10:
            errors.append(f"{sid}: title text over 10 words")
        if t == "statement" and len(str(b["text"]).split()) > 12:
            errors.append(f"{sid}: statement text over 12 words")
    if segments and segments[0].get("visual", {}).get("type") == "keep":
        errors.append("s01: the first visual cannot be keep")
    return errors
