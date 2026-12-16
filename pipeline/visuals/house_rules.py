"""House rules for how a video looks: looks we never use, and the rhythm every video keeps.

Source of the banned list: the "banned defaults" in Charlie Hills' motion-graphics-skills (MIT licence), the
looks that make a video read as machine-made, trimmed to what applies to our scenes, plus our own rhythm rules. The writer gets
RULES_DOC in its prompt; check() runs with the other script rules (brain/writer.py) and in `vc check`.

errors   a banned look in a beat's style fields (anim, style, easing, background, font...) or Manim code, and
         emoji in on-screen text. What the text says is never a look. The writer must change it.
warnings rhythm and style: the same picture three times in a row, a long line on one still picture,
         more than one display font, too many colours, on-screen text that repeats the narration, emoji.
"""

from __future__ import annotations

import re

BANNED = [
    {"id": "typewriter", "look": "text typed letter by letter", "why": "slow, reads as a template",
     "instead": "show the whole label at once, or reveal it word by word on the spoken word",
     "patterns": [r"AddTextLetterByLetter", r"AddTextWordByWord", r"\btypewriter\b", r"\btype[_ -]?on\b"]},
    {"id": "glow", "look": "glow or neon halo around text or shapes", "why": "blurs edges at phone size",
     "instead": "a solid accent colour or a thin outline", "patterns": [r"\bglow", r"\bneon\b", r"\bbloom\b"]},
    {"id": "bounce", "look": "bouncy or elastic easing", "why": "cartoonish, pulls attention from the idea",
     "instead": "smooth ease in and out (the default)", "patterns": [r"bounce", r"elastic", r"wiggle\(", r"\bWiggle\b"]},
    {"id": "text_gradient", "look": "gradient colours inside text", "why": "hard to read, looks generic",
     "instead": "one solid colour; the accent colour for the key word",
     "patterns": [r"set_color_by_gradient", r"text[_ ]?gradient", r"gradient[_ ]?text"]},
    {"id": "gradient_background", "look": "purple-to-blue (or any) gradient background", "why": "the most generic AI look",
     "instead": "the channel's flat background colour", "patterns": [r"background[^,}\n]{0,40}gradient",
                                                                     r"gradient[^,}\n]{0,40}background"]},
    {"id": "fade_everything", "look": "every element just fades in", "why": "nothing tells the eye where to look",
     "instead": "draw lines, grow bars, move parts into place; fade only what has no shape of its own",
     "patterns": []},
    {"id": "emoji", "look": "emoji on screen", "why": "looks like a template, renders as boxes in some fonts",
     "instead": "an icon or a drawn shape", "patterns": []},
]

RHYTHM = {"new_every_s": [2, 4], "max_same_type_in_a_row": 2, "long_line_s": 8.0, "max_display_fonts": 1,
          "max_code_colours": 3, "hook_s": 3}

RULES_DOC = """HOUSE RULES (looks). Never use: text typed letter by letter, glow or neon, bouncy or elastic easing,
gradient colours inside text, gradient backgrounds, everything just fading in, emoji on screen. Use one display
font and one accent colour (for the key word or the part that matters). Something new appears every 2-4 s:
a label, a highlight, the next step, a part moving. Never the same picture type three segments in a row.
The first 3 s show the key picture already moving. On-screen text labels, it does not repeat the narration."""

_EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")
_STATIC = {"statement", "number", "equation", "keep", "compare"}


STYLE_KEYS = {"code", "anim", "animation", "style", "effect", "effects", "entrance", "exit", "easing", "ease",
              "rate_func", "background", "bg", "font", "transition", "text_style", "look"}


def _style(obj):
    """Style fields and code only: what the text SAYS (a lesson about echoes "bouncing") is never a look."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in STYLE_KEYS:
                yield f"{k}: " + " ".join(_all(v))                   # key and value on one line
            elif isinstance(v, (dict, list)):
                yield from _style(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _style(v)


def _all(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _all(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _all(v)
    elif isinstance(obj, (str, int, float)):
        yield str(obj)


def _words(t: str) -> list[str]:
    return re.findall(r"[\w']+", str(t).lower())


def check(script: dict, wps: float = 2.5) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    segs = script.get("segments", [])
    fonts, run, last = set(), 0, None
    for s in segs:
        sid, v = s.get("id"), s.get("visual") or {}
        blob = "\n".join(_style(v))
        for rule in BANNED:
            if any(re.search(p, blob, re.I) for p in rule["patterns"]):
                errors.append(f"{sid}: banned look '{rule['id']}' ({rule['look']}); instead: {rule['instead']}")
        code = str(v.get("code", "")) if isinstance(v, dict) else ""
        if code:
            anims = re.findall(r"\b(FadeIn|Create|Write|GrowFromEdge|GrowFromCenter|Transform\w*|DrawBorderThenFill|"
                               r"MoveToTarget|Indicate|Circumscribe|LaggedStart|\w+\.animate)\b", code)
            if len(anims) >= 3 and all(a == "FadeIn" for a in anims):
                errors.append(f"{sid}: banned look 'fade_everything' (every element just fades in); "
                              f"instead: {BANNED[5]['instead']}")
            fonts.update(re.findall(r"font\s*=\s*['\"]([^'\"]+)['\"]", code))
            cols = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", code)}
            if len(cols) > RHYTHM["max_code_colours"]:
                warnings.append(f"{sid}: {len(cols)} colours in the scene code; keep to ink, muted and one accent")
        shown = list(s.get("on_screen", []) or []) + [t for k, t in (v.items() if isinstance(v, dict) else [])
                                                      if k in ("text", "sub", "label", "note") and isinstance(t, str)]
        if any(_EMOJI.search(str(t)) for t in shown):
            errors.append(f"{sid}: banned look 'emoji' on screen; instead: {BANNED[6]['instead']}")
        narr = " ".join(_words(s.get("narration", "")))
        for t in shown:
            w = _words(t)
            if len(w) >= 5 and " ".join(w) in narr:
                warnings.append(f"{sid}: on-screen text '{t[:40]}' repeats the narration word for word; make it a label")
        t = v.get("type") if isinstance(v, dict) else None
        run = run + 1 if t and t == last and t != "keep" else 1
        last = t
        if run > RHYTHM["max_same_type_in_a_row"]:
            warnings.append(f"{sid}: '{t}' {run} segments in a row; change the picture type")
        est = float(s.get("duration_s") or len(_words(s.get("narration", ""))) / max(wps, 0.5))
        if t in _STATIC and est > RHYTHM["long_line_s"] and not s.get("on_word") and not v.get("on_word"):
            warnings.append(f"{sid}: about {est:.0f} s on one still '{t}' picture; split the line or use a picture that "
                            f"changes every {RHYTHM['new_every_s'][0]}-{RHYTHM['new_every_s'][1]} s")
    if len(fonts) > RHYTHM["max_display_fonts"]:
        warnings.append(f"{len(fonts)} fonts in scene code ({', '.join(sorted(fonts))}); use the channel's one display font")
    return errors, warnings
