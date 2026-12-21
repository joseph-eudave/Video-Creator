"""Animation styles: which picture types a video is built from.

A style is a menu the writer must pick from, plus two numbers the checker enforces:
  main         beats that carry the style (3D models, flat icons, Manim maths). At least min_main of the segments use one.
  support      other beats allowed in this style (labels, numbers, diagrams that sit beside the main picture).
  text_only    beats that are just words on screen. At most max_text of the segments use one.
Built-in styles: 3d (default), 2d, manim. Add or change styles in config/pipeline.json under
engines.visuals.styles (same keys as below) and pick the default with engines.visuals.default_style.
Today every style renders through the Manim lesson scene (3D beats bring Blender clips into it), so a new
style needs no new renderer unless its "renderer" says so.
"""

from __future__ import annotations

import copy
import json

try:                                    # as visuals.styles (brain, GUI) or as styles (scene side)
    from . import beats
except ImportError:
    import beats

TEXT_ONLY = ["statement", "keep"]

BUILT_IN = {
    "3d": {
        "label": "3D",
        "description": "Real objects built in Blender: the thing turns, opens up and its parts move; flat labels sit beside it.",
        "renderer": "manim+blender",
        "main": ["assembly", "scene"],
        "support": ["icons", "diagram", "steps", "number", "compare", "bars", "plot", "equation", "timeline",
                    "keyboard", "live", "scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter"],
        "min_main": 0.4, "max_text": 0.2,
        "guide": "Show the real object in 3D in most segments: an assembly whose parts snap together or come apart, "
                 "or a scene beat with \"style\": \"3d\". Use a flat beat only for a number, a short list or a "
                 "comparison.",
        "example": {"type": "assembly", "style": "toon", "label": "Dynamic microphone",
                    "parts": [{"id": "body", "shape": "capsule", "size": 0.6, "color": "steel", "material": "metal",
                               "label": "body"},
                              {"id": "magnet", "shape": "disc", "size": 0.35, "at": [0, 0, 0.45], "color": "coral",
                               "material": "metal", "label": "magnet"}],
                    "moves": [{"part": "magnet", "do": "snap", "at": "magnet"}],
                    "shots": [{"camera": "push_in", "target": "all", "at": 0}]},
    },
    "2d": {
        "label": "2D",
        "description": "Flat motion graphics: icons, arrows, diagrams and lists that build up piece by piece.",
        "renderer": "manim",
        "main": ["icons", "diagram", "steps", "compare", "timeline", "bars", "keyboard"],
        "support": ["number", "plot", "equation", "live", "scope", "spectrum", "spectrogram", "waveform",
                    "envelope", "chain", "meter", "illustration"],
        "min_main": 0.5, "max_text": 0.2,
        "guide": "Build each idea from icons and arrows that move into place. Prefer a diagram or a list that grows "
                 "over a sentence on screen. An illustration (a picture drawn in code with Code2Image) suits a "
                 "metaphor or an imagined scene; at most 3 per video.",
        "example": {"type": "diagram", "nodes": ["Mic", "Preamp", "Speaker"], "highlight": 1},
    },
    "manim": {
        "label": "Manim",
        "description": "Maths and signals drawn live: graphs, waves, equations and audio scopes (3Blue1Brown look).",
        "renderer": "manim",
        "main": ["plot", "sum_of", "equation", "live", "scope", "spectrum", "spectrogram", "waveform",
                 "envelope", "bars", "number"],
        "support": ["diagram", "steps", "compare", "timeline", "keyboard", "chain", "meter", "manim"],
        "min_main": 0.5, "max_text": 0.2,
        "guide": "Draw the idea: a curve that changes, a sum that builds, an equation that lands. Use live scopes "
                 "when the segment has an audio demo.",
        "example": {"type": "plot", "expr": "exp(-0.3*x)*sin(4*x)", "x": [0, 10], "label": "decay"},
    },
}

KEYS = ("label", "description", "renderer", "main", "support", "min_main", "max_text", "guide", "example")


class StyleError(ValueError):
    pass


def _vis(cfg: dict) -> dict:
    return (cfg or {}).get("engines", {}).get("visuals", {})


def table(cfg: dict) -> dict:
    """Built-in styles merged with engines.visuals.styles from config (config wins key by key)."""
    out = copy.deepcopy(BUILT_IN)
    for sid, spec in (_vis(cfg).get("styles") or {}).items():
        if str(sid).startswith("_") or not isinstance(spec, dict):
            continue
        base = out.get(sid, {"label": sid, "description": "", "renderer": "manim", "main": [], "support": [],
                             "min_main": 0.5, "max_text": 0.2, "guide": "", "example": None})
        base.update({k: v for k, v in spec.items() if k in KEYS or k == "enabled"})
        out[sid] = base
    return {k: v for k, v in out.items() if v.get("enabled", True)}


def default_id(cfg: dict) -> str:
    return str(_vis(cfg).get("default_style") or "3d")


def known_types() -> set:
    return set(beats.REQUIRED)


def resolve(cfg: dict, style_id: str | None) -> dict:
    """The style as the writer and checker use it: only beat types this copy of the pipeline can render.
    Raises StyleError with a plain reason when the style is unknown or none of its main beats exist here."""
    sid = style_id or default_id(cfg)
    styles = table(cfg)
    if sid not in styles:
        raise StyleError(f"animation style '{sid}' is not defined (known: {', '.join(sorted(styles))})")
    s = dict(styles[sid], id=sid)
    have = known_types()
    s["missing"] = [t for t in s["main"] + s["support"] if t not in have]
    s["main"] = [t for t in s["main"] if t in have]
    s["support"] = [t for t in s["support"] if t in have and t not in s["main"]]
    if not s["main"]:
        raise StyleError(f"animation style '{sid}' needs beat types {', '.join(styles[sid]['main'])}, which this copy "
                         f"of the pipeline cannot render; pick another style or install them first")
    s["allowed"] = s["main"] + s["support"] + [t for t in TEXT_ONLY if t in have]
    ex = s.get("example")
    if not (isinstance(ex, dict) and ex.get("type") in s["main"]):
        s["example"] = {"type": s["main"][0]}
    return s


def choices(cfg: dict) -> list[dict]:
    """For the GUI and `vc styles`: every style, whether it can run on this PC, and the default."""
    d, out = default_id(cfg), []
    for sid, spec in table(cfg).items():
        try:
            r, why = resolve(cfg, sid), ""
        except StyleError as e:
            r, why = None, str(e)
        out.append({"id": sid, "label": spec.get("label", sid), "description": spec.get("description", ""),
                    "default": sid == d, "ready": r is not None, "why": why,
                    "missing": (r or {}).get("missing", [])})
    out.sort(key=lambda x: (not x["default"], x["id"]))
    return out


def prompt_block(style: dict) -> str:
    """The lines the writer reads: which beats to use and how many may be text."""
    n_text = "at most one segment" if style["max_text"] <= 0.25 else f"at most {int(style['max_text'] * 100)} % of segments"
    return (f"ANIMATION STYLE: {style['label']} - {style['description']}\n"
            f"{style.get('guide', '')}\n"
            f"MAIN BEATS (use one in at least {int(round(style['min_main'] * 100))} % of segments, including s01): "
            f"{', '.join(style['main'])}\n"
            f"OTHER BEATS ALLOWED: {', '.join(style['support']) or 'none'}\n"
            f"TEXT-ONLY BEATS ({', '.join(TEXT_ONLY)}): {n_text}. Never use any other type.\n"
            f"Example visual for this style (its shape only; build your objects from THIS lesson, never copy the "
            f"example's object): {json.dumps(style['example'], ensure_ascii=False)}\n"
            "A sound visualizer (waveform, scope, spectrum, live...) needs a \"demo\" in the same segment; for an "
            "object on its own use a scene beat, for two or more parts an assembly.")
