"""Explainer plans: a small JSON file that says what a 3D explainer clip shows, beat by beat.

A plan is the only thing an agent writes to make a clip, so even a small local model can
do it: pick a few beats from a short menu, name parts from the object's part list, write
short titles and labels. ``check`` fixes what it safely can (case, synonyms, near-miss part
names, numbers written as text) and says exactly what to change for the rest.

    {"object": "dynamic_mic", "format": "vertical", "sound": "drums_and_voice",
     "beats": [
       {"show": "whole", "seconds": 1.5, "title": "Dynamic microphone"},
       {"show": "apart", "seconds": 4, "title": "What's inside"},
       {"show": "close", "seconds": 6.5, "parts": ["diaphragm", "voice_coil", "magnet"],
        "title": "Sound moves the diaphragm",
        "move": {"parts": ["diaphragm", "voice_coil"], "how": "vibrate", "with": "sound"},
        "glow": ["voice_coil"], "labels": {"diaphragm": "Diaphragm", "magnet": "Magnet"}}]}

Pure Python (no Blender), so it can be checked anywhere.
"""
from __future__ import annotations

import difflib
import json
import math
import re
from pathlib import Path

from . import sounds

SHOWS = {
    "whole": "the object in one piece, turning slowly (parts that were apart slide back)",
    "apart": "parts slide apart one after another (all of them, or the ones in 'parts')",
    "close": "the camera closes in on the parts in 'parts' (they stay where they are)",
    "together": "the parts slide back into one piece",
}
MOVES = {
    "vibrate": "back and forth fast along 'axis', like a speaker cone or a mic diaphragm",
    "spin": "turns around 'axis', like a fan, a gear or a motor",
    "slide": "slow back and forth along 'axis', like a piston or a button",
}
DRIVERS = {"sound": "follows the clip's sound: still when quiet, big when loud",
           "steady": "moves the same all the time"}
AXES = {"up": (0.0, 0.0, 1.0), "side": (1.0, 0.0, 0.0), "front": (0.0, 1.0, 0.0)}
FORMATS = {"vertical": (720, 1280), "wide": (1280, 720), "square": (1080, 1080)}

SYNONYMS = {
    "show": {"assembled": "whole", "full": "whole", "intro": "whole", "start": "whole", "overview": "whole",
             "explode": "apart", "exploded": "apart", "teardown": "apart", "disassemble": "apart",
             "open": "apart", "separate": "apart",
             "zoom": "close", "focus": "close", "closeup": "close", "close-up": "close", "close_up": "close",
             "detail": "close",
             "assemble": "together", "collapse": "together", "reassemble": "together", "join": "together"},
    "how": {"shake": "vibrate", "wiggle": "vibrate", "oscillate": "vibrate", "vibration": "vibrate",
            "pulse": "vibrate", "bounce": "vibrate",
            "rotate": "spin", "turn": "spin", "rotation": "spin", "spinning": "spin",
            "move": "slide", "push": "slide", "piston": "slide", "translate": "slide"},
    "with": {"audio": "sound", "music": "sound", "loudness": "sound", "voice": "sound",
             "constant": "steady", "always": "steady", "loop": "steady", "none": "steady", "time": "steady"},
    "axis": {"z": "up", "vertical": "up", "y": "front", "forward": "front", "depth": "front",
             "x": "side", "horizontal": "side", "left": "side", "right": "side"},
    "format": {"portrait": "vertical", "short": "vertical", "shorts": "vertical", "9:16": "vertical",
               "landscape": "wide", "16:9": "wide", "horizontal": "wide", "1:1": "square"},
    "sound": {"drums": "drums_and_voice", "drum": "drums_and_voice", "kick": "bass_beat", "bass": "bass_beat",
              "beat": "bass_beat", "hum": "tone", "sine": "tone", "chirp": "sweep", "singing": "voice",
              "silence": "none", "silent": "none", "no": "none", "off": "none", "wav": "file", "audio": "file"},
}
KEY_SYNONYMS = {
    "plan": {"name": "object", "model": "object", "audio": "sound", "aspect": "format", "steps": "beats",
             "scenes": "beats", "shots": "beats", "audio_file": "sound_file", "wav": "sound_file"},
    "beat": {"duration": "seconds", "secs": "seconds", "time": "seconds", "length": "seconds",
             "type": "show", "action": "show", "kind": "show", "shot": "show",
             "caption": "title", "heading": "title", "text": "title",
             "label": "labels", "pointers": "labels", "callouts": "labels",
             "focus": "parts", "targets": "parts", "part": "parts",
             "motion": "move", "animate": "move", "animation": "move", "movement": "move",
             "highlight": "glow", "glowing": "glow", "subtitle": "note", "footnote": "note"},
    "move": {"type": "how", "kind": "how", "motion": "how", "driver": "with", "driven_by": "with",
             "source": "with", "direction": "axis", "size": "amount", "distance": "amount", "travel": "amount",
             "travel_mm": "amount", "amount_mm": "amount", "rate": "speed", "hz": "speed", "part": "parts"},
}

LIMITS = {"beats": 8, "beat_min_s": 1.0, "beat_max_s": 20.0, "total_min_s": 3.0, "total_max_s": 60.0,
          "title": 40, "label": 22, "note": 60, "labels_per_beat": 5, "close_parts": 8}
TRANSITION_S = 1.2   # camera moves to the new shot over this long at the start of a beat
SOUND_DELAY_S = 1.5  # a sound beat's sound starts after the camera arrives
SLIDE_S, SLIDE_GAP_S = 1.3, 0.2  # each part's slide, and the gap before the next part starts
ENLARGED_NOTE = "Movement enlarged and slowed so you can see it"


class _Report:
    def __init__(self):
        self.problems: list[dict] = []
        self.changes: list[str] = []
        self.warnings: list[str] = []

    def bad(self, where, problem, fix):
        self.problems.append({"where": where, "problem": problem, "fix": fix})

    def changed(self, msg):
        self.changes.append(msg)


def _snake(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def _num(v, where, rep, unit=""):
    if isinstance(v, bool):
        rep.bad(where, f"{v!r} is not a number", f"write a plain number{unit}, like 4")
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(s|sec|secs|seconds|mm|hz|deg|°)?\s*", v.lower())
        if m:
            rep.changed(f"{where}: read '{v}' as {float(m.group(1)):g}")
            return float(m.group(1))
    rep.bad(where, f"{v!r} is not a number", f"write a plain number{unit}, like 4")
    return None


def _enum(v, field, choices, where, rep, default=None):
    if v is None:
        return default
    s = str(v).strip().lower()
    if s in choices:
        return s
    syn = SYNONYMS.get(field, {}).get(s) or SYNONYMS.get(field, {}).get(s.replace(" ", ""))
    if syn and syn in choices:
        rep.changed(f"{where}: read '{v}' as '{syn}'")
        return syn
    close = difflib.get_close_matches(s, list(choices), n=1, cutoff=0.75)
    if close:
        rep.changed(f"{where}: read '{v}' as '{close[0]}'")
        return close[0]
    rep.bad(where, f"'{v}' is not one of the choices", f"use one of: {', '.join(choices)}")
    return None


def _keys(d: dict, kind: str, known: set, where: str, rep) -> dict:
    out = {}
    for k, v in d.items():
        kk = _snake(k)
        kk = KEY_SYNONYMS[kind].get(kk, kk)
        if kk not in known:
            rep.changed(f"{where}: ignored unknown field '{k}'")
            continue
        if kk != k:
            rep.changed(f"{where}: read field '{k}' as '{kk}'")
        out[kk] = v
    return out


class PartNames:
    """Matches what an agent wrote to the object's real part names."""

    def __init__(self, labels: dict[str, str]):
        self.labels = labels
        self.by_label = {_snake(v): k for k, v in labels.items()}

    def match(self, name, where, rep) -> str | None:
        if not isinstance(name, str) or not name.strip():
            rep.bad(where, f"{name!r} is not a part name", f"use one of: {', '.join(self.labels)}")
            return None
        s = _snake(name)
        if name in self.labels:
            return name
        hit = s if s in self.labels else self.by_label.get(s)
        if hit is None:
            close = difflib.get_close_matches(s, list(self.labels) + list(self.by_label), n=1, cutoff=0.75)
            if close:
                hit = close[0] if close[0] in self.labels else self.by_label[close[0]]
        if hit is None:
            # One word that names exactly one part ("coil" -> "voice_coil")
            words = [p for p in self.labels if s in p.split("_") or s in _snake(self.labels[p]).split("_")]
            if len(words) == 1:
                hit = words[0]
        if hit is None:
            rep.bad(where, f"there is no part called '{name}'", f"use one of: {', '.join(self.labels)}")
            return None
        rep.changed(f"{where}: read '{name}' as part '{hit}'")
        return hit

    def many(self, v, where, rep) -> list[str]:
        if isinstance(v, str):
            v = [x for x in re.split(r"[,;]| and ", v) if x.strip()]
            rep.changed(f"{where}: read the text as a list of parts")
        if isinstance(v, dict):
            v = list(v)
        if not isinstance(v, list):
            rep.bad(where, "this must be a list of part names", f'write it like ["{next(iter(self.labels))}"]')
            return []
        out = []
        for i, n in enumerate(v):
            m = self.match(n, f"{where}[{i}]", rep)
            if m and m not in out:
                out.append(m)
        return out


def _text(v, where, limit, rep, what):
    if v is None:
        return None
    if not isinstance(v, str):
        v = str(v)
    v = " ".join(v.split())
    if len(v) > limit:
        rep.bad(where, f"the {what} is {len(v)} characters; the screen fits {limit}",
                f"write a shorter {what} (at most {limit} characters)")
    return v


def check(plan, info: dict, object_dir: str | Path | None = None) -> dict:
    """Check and tidy a plan. ``info`` is the object's part list (``parts.json``):
    {"object": name, "size_mm": [x, y, z], "parts": [{"name", "label", "comes_apart", ...}]}.
    Returns {"ok", "plan", "problems": [{"where", "problem", "fix"}], "changes": [...]}."""
    rep = _Report()
    if isinstance(plan, (str, bytes)):
        text = plan.decode() if isinstance(plan, bytes) else plan
        try:
            plan = json.loads(text)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", text, re.S)
            try:
                plan = json.loads(m.group(0)) if m else None
                rep.changed("took the JSON out of the surrounding text")
            except json.JSONDecodeError:
                plan = None
            if plan is None:
                rep.bad("plan", "this is not valid JSON", "write only the JSON object, starting with { and ending with }")
                return {"ok": False, "plan": None, "problems": rep.problems, "warnings": [], "changes": rep.changes}
    if isinstance(plan, list):
        plan = {"beats": plan}
        rep.changed("plan: a bare list was read as the beats")
    if not isinstance(plan, dict):
        rep.bad("plan", "the plan must be a JSON object", 'write {"object": ..., "beats": [...]}')
        return {"ok": False, "plan": None, "problems": rep.problems, "warnings": [], "changes": rep.changes}

    labels = {p["name"]: p.get("label") or p["name"].replace("_", " ").capitalize() for p in info["parts"]}
    apart_ok = {p["name"] for p in info["parts"] if p.get("comes_apart")}
    names = PartNames(labels)
    size = max(info.get("size_mm") or [100.0])

    p = _keys(plan, "plan", {"object", "format", "sound", "sound_file", "beats"}, "plan", rep)
    out = {"object": info["object"]}
    if p.get("object") not in (None, info["object"]) and _snake(p["object"]) != info["object"]:
        rep.changed(f"plan.object: '{p['object']}' set to '{info['object']}', the object being rendered")
    out["format"] = _enum(p.get("format"), "format", list(FORMATS), "plan.format", rep, "vertical") or "vertical"
    snd = p.get("sound")
    out["sound"] = _enum(snd, "sound", list(sounds.PRESETS) + ["none", "file"], "plan.sound", rep, None)
    if p.get("sound_file") and out["sound"] in (None, "none"):
        out["sound"] = "file"
        rep.changed("plan.sound: set to 'file' because sound_file is given")
    if out["sound"] == "file":
        f = p.get("sound_file")
        path = Path(str(f)) if f else None
        if path is not None and not path.is_absolute() and object_dir is not None:
            path = Path(object_dir) / path
        if not f or path is None or not path.exists():
            rep.bad("plan.sound_file", f"the sound file {f!r} was not found",
                    "give the path of a WAV/MP3 that exists (relative to the object folder), "
                    f"or set sound to one of: {', '.join(sounds.PRESETS)}, none")
        else:
            out["sound_file"] = str(path.resolve())

    beats_in = p.get("beats")
    if not isinstance(beats_in, list) or not beats_in:
        rep.bad("plan.beats", "the plan has no beats", 'add a list of beats, like [{"show": "whole", "seconds": 2}]')
        beats_in = []
    if len(beats_in) > LIMITS["beats"]:
        rep.bad("plan.beats", f"{len(beats_in)} beats; at most {LIMITS['beats']}", "join or drop some beats")
    beats = []
    uses_sound = False
    for i, b in enumerate(beats_in):
        w = f"beats[{i}]"
        if not isinstance(b, dict):
            rep.bad(w, "each beat must be a JSON object", 'write it like {"show": "whole", "seconds": 2}')
            continue
        b = _keys(b, "beat", {"show", "seconds", "title", "parts", "labels", "move", "glow", "note"}, w, rep)
        nb = {}
        nb["show"] = _enum(b.get("show"), "show", list(SHOWS), f"{w}.show", rep)
        if nb["show"] is None and "show" not in b:
            rep.bad(f"{w}.show", "the beat does not say what to show", f"add \"show\": one of {', '.join(SHOWS)}")
        s = _num(b.get("seconds", 3), f"{w}.seconds", rep, " of seconds")
        if s is not None and not LIMITS["beat_min_s"] <= s <= LIMITS["beat_max_s"]:
            rep.bad(f"{w}.seconds", f"{s:g} s is outside {LIMITS['beat_min_s']:g}-{LIMITS['beat_max_s']:g} s",
                    f"use {LIMITS['beat_min_s']:g} to {LIMITS['beat_max_s']:g} seconds")
        if "seconds" not in b:
            rep.changed(f"{w}.seconds: not given, used 3")
        nb["seconds"] = s if s is not None else 3.0
        t = _text(b.get("title"), f"{w}.title", LIMITS["title"], rep, "title")
        if t:
            nb["title"] = t
        if b.get("parts") is not None:
            nb["parts"] = names.many(b["parts"], f"{w}.parts", rep)
        if nb["show"] == "close":
            if not nb.get("parts"):
                if "parts" not in b:
                    rep.bad(f"{w}.parts", "a 'close' beat needs the parts to close in on",
                            f'add "parts": [...] with 1 to {LIMITS["close_parts"]} of: {", ".join(labels)}')
            elif len(nb["parts"]) > LIMITS["close_parts"]:
                rep.bad(f"{w}.parts", f"{len(nb['parts'])} parts is too many for a close-up",
                        f"keep at most {LIMITS['close_parts']}")
        if nb["show"] in ("apart", "together") and nb.get("parts"):
            fixed = [x for x in nb["parts"] if x in apart_ok]
            for x in nb["parts"]:
                if x not in apart_ok:
                    rep.changed(f"{w}.parts: '{x}' does not come apart in this model, left in place")
            nb["parts"] = fixed
        if b.get("labels") is not None:
            lab = b["labels"]
            if isinstance(lab, (list, str)):
                ps = names.many(lab, f"{w}.labels", rep)
                lab = {x: labels[x] for x in ps}
                rep.changed(f"{w}.labels: used the model's names for the listed parts")
            if not isinstance(lab, dict):
                rep.bad(f"{w}.labels", "labels must map part names to short text",
                        '{"diaphragm": "Diaphragm"}, or a list of part names')
                lab = {}
            nl = {}
            for k, v in lab.items():
                part = names.match(k, f"{w}.labels.{k}", rep)
                if part is None:
                    continue
                txt = _text(v if v not in (None, "", True) else labels[part], f"{w}.labels.{k}",
                            LIMITS["label"], rep, "label")
                nl[part] = txt
            if len(nl) > LIMITS["labels_per_beat"]:
                rep.bad(f"{w}.labels", f"{len(nl)} labels; the screen fits {LIMITS['labels_per_beat']}",
                        "keep the labels the narration talks about")
            if nl:
                nb["labels"] = nl
        if b.get("glow") is not None:
            g = names.many(b["glow"], f"{w}.glow", rep)
            if g:
                nb["glow"] = g
        if b.get("move") is not None:
            m = b["move"]
            if isinstance(m, list) and len(m) == 1 and isinstance(m[0], dict):
                m = m[0]
                rep.changed(f"{w}.move: used the one move in the list")
            if not isinstance(m, dict):
                rep.bad(f"{w}.move", "move must be one JSON object",
                        '{"parts": [...], "how": "vibrate", "with": "sound"}')
            else:
                m = _keys(m, "move", {"parts", "how", "with", "axis", "amount", "speed"}, f"{w}.move", rep)
                nm = {}
                nm["parts"] = names.many(m.get("parts", []), f"{w}.move.parts", rep)
                if not nm["parts"] and "parts" not in m:
                    rep.bad(f"{w}.move.parts", "the move does not say which parts move",
                            f"add \"parts\": the parts that really move together, from: {', '.join(labels)}")
                nm["how"] = _enum(m.get("how"), "how", list(MOVES), f"{w}.move.how", rep, "vibrate")
                if "how" not in m:
                    rep.changed(f"{w}.move.how: not given, used 'vibrate'")
                nm["with"] = _enum(m.get("with"), "with", list(DRIVERS), f"{w}.move.with", rep,
                                   "steady" if out["sound"] in (None, "none") and not p.get("sound_file") else "sound")
                nm["axis"] = _enum(m.get("axis"), "axis", list(AXES), f"{w}.move.axis", rep, "up")
                how = nm["how"] or "vibrate"
                dflt_amount = {"vibrate": min(6.0, max(0.8, size * 0.015)), "slide": size * 0.08, "spin": 0.0}[how]
                dflt_speed = {"vibrate": 4.0, "slide": 0.5, "spin": 90.0}[how]
                a = _num(m.get("amount", dflt_amount), f"{w}.move.amount", rep, " in mm")
                sp = _num(m.get("speed", dflt_speed), f"{w}.move.speed", rep,
                          " (degrees a second for spin, back-and-forths a second otherwise)")
                if how != "spin":
                    nm["amount"] = round(a if a is not None else dflt_amount, 3)
                    if nm["amount"] > size * 0.5:
                        rep.bad(f"{w}.move.amount", f"{nm['amount']:g} mm is more than half the object",
                                f"use at most {size * 0.5:.0f} mm")
                nm["speed"] = sp if sp is not None else dflt_speed
                if how == "vibrate" and nm["speed"] > 12:
                    rep.bad(f"{w}.move.speed", f"{nm['speed']:g} back-and-forths a second is too fast to see "
                            "on 24 frames a second", "use 2 to 8; the note on screen says it is slowed")
                hints = {q["name"] for q in info["parts"] if q.get("moves_with_sound_in_real_life")}
                if hints and nm["with"] == "sound":
                    for x in nm["parts"]:
                        if x not in hints:
                            rep.warnings.append(
                                f"{w}.move.parts: the model does not list '{x}' as a part that moves with "
                                f"sound in real life (it lists: {', '.join(sorted(hints))}); keep it only if "
                                "a source says it moves")
                uses_sound |= nm["with"] == "sound"
                nb["move"] = nm
                if how in ("vibrate",) and not b.get("note"):
                    nb["note"] = ENLARGED_NOTE
                    rep.changed(f"{w}.note: added '{ENLARGED_NOTE}', because real vibrations are too "
                                "small and fast to see")
        if b.get("note") is not None:
            nb["note"] = _text(b["note"], f"{w}.note", LIMITS["note"], rep, "note")
        beats.append(nb)
    if uses_sound and out["sound"] in (None, "none"):
        if out["sound"] is None:
            out["sound"] = "bass_beat"
            rep.changed("plan.sound: not given but a move follows the sound; used 'bass_beat'")
        else:
            rep.bad("plan.sound", "a move follows the sound, but sound is 'none'",
                    f"set sound to one of: {', '.join(sounds.PRESETS)}, or set that move's \"with\" to \"steady\"")
    if out["sound"] is None:
        out["sound"] = "none"
    if out["sound"] not in ("none", "file") and not uses_sound:
        rep.changed("plan.sound: no move follows the sound, so it plays under the last beat only")
    total = sum(b["seconds"] for b in beats)
    if beats and not LIMITS["total_min_s"] <= total <= LIMITS["total_max_s"]:
        rep.bad("plan.beats", f"the beats add up to {total:g} s",
                f"make the clip {LIMITS['total_min_s']:g} to {LIMITS['total_max_s']:g} seconds long")
    out["beats"] = beats
    return {"ok": not rep.problems, "plan": out, "problems": rep.problems, "warnings": rep.warnings,
            "changes": rep.changes, "seconds": total}


# ----------------------------------------------------------------- timeline
def order_of(travel: dict[str, float]) -> list[str]:
    """Which part slides first: the outermost on top, then the outermost below."""
    return sorted([p for p in travel if travel[p] > 0], key=lambda p: -travel[p]) + \
        sorted([p for p in travel if travel[p] < 0], key=lambda p: travel[p])


def timeline(plan: dict, travel: dict[str, float]) -> list[dict]:
    """Start/end of each beat, the explode state each beat starts and ends in (part -> 0/1),
    each part's slide window, and the sound window (start, end, preset) if any."""
    order = order_of(travel)
    state = {p: 0.0 for p in travel}
    t = 0.0
    out = []
    sound_beats = [i for i, b in enumerate(plan["beats"]) if b.get("move", {}).get("with") == "sound"]
    if not sound_beats and plan.get("sound") not in (None, "none", "file") and plan["beats"]:
        sound_beats = [len(plan["beats"]) - 1]
    for i, b in enumerate(plan["beats"]):
        start, end = t, t + b["seconds"]
        frm = dict(state)
        to = dict(state)
        if b["show"] == "whole":
            to = {p: 0.0 for p in travel}
        elif b["show"] == "apart":
            for p in (b.get("parts") or order):
                if p in to:
                    to[p] = 1.0
        elif b["show"] == "together":
            for p in (b.get("parts") or order):
                if p in to:
                    to[p] = 0.0
        moving = [p for p in order if frm[p] != to[p]]
        if b["show"] == "together" or (b["show"] == "whole" and any(frm.values())):
            moving = moving[::-1]  # inner parts go back first
        span = min(b["seconds"] * 0.85, SLIDE_S + SLIDE_GAP_S * max(0, len(moving) - 1))
        k = span / max(1e-6, SLIDE_S + SLIDE_GAP_S * max(0, len(moving) - 1))
        lead = 0.15 if i else 0.0
        slides = {p: (start + lead + SLIDE_GAP_S * k * j, start + lead + SLIDE_GAP_S * k * j + SLIDE_S * k)
                  for j, p in enumerate(moving)}
        snd = None
        if i in sound_beats:
            a = start + min(SOUND_DELAY_S, b["seconds"] * 0.3)
            snd = (a, end, plan.get("sound"))
        out.append({"i": i, "start": start, "end": end, "from": frm, "to": to, "slides": slides,
                    "sound": snd, "beat": b,
                    "transition": min(TRANSITION_S, b["seconds"] * 0.5) if i else 0.0})
        state, t = to, end
    return out


def smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def beat_at(tl: list[dict], t: float) -> dict:
    for bt in tl:
        if t < bt["end"]:
            return bt
    return tl[-1]


def explode_at(tl: list[dict], t: float) -> dict[str, float]:
    bt = beat_at(tl, t)
    e = {}
    for p, a in bt["from"].items():
        b = bt["to"][p]
        if p in bt["slides"]:
            s0, s1 = bt["slides"][p]
            e[p] = a + (b - a) * smooth((t - s0) / max(1e-6, s1 - s0))
        else:
            e[p] = b if a == b else a
    return e


# ------------------------------------------------------ templates and schema
def from_teardown(cfg: dict, labels: dict, object_name: str, seconds: float = 12.0,
                  sound_start: float = 7.0) -> dict:
    """The plan that matches a model's older ``TEARDOWN`` setting (same clip as before)."""
    titles = {"start": object_name.replace("_", " ").capitalize(), "teardown": "What's inside",
              "sound": "Sound moves the parts"}
    titles.update(cfg.get("titles", {}))
    close_start = sound_start - SOUND_DELAY_S
    moving = cfg.get("moving", [])
    close = {"show": "close", "seconds": round(seconds - close_start, 3),
             "parts": cfg.get("focus", moving) or list(labels)[:3], "title": titles["sound"]}
    if moving:
        close["move"] = {"parts": moving, "how": "vibrate", "with": "sound",
                         "amount": float(cfg.get("travel_mm", 1.6)), "speed": float(cfg.get("wiggle_hz", 4.0))}
    if cfg.get("glow"):
        close["glow"] = cfg["glow"]
    if cfg.get("pointers"):
        close["labels"] = cfg["pointers"]
    close["note"] = cfg.get("note", ENLARGED_NOTE)
    return {"object": object_name, "format": "vertical", "sound": "drums_and_voice",
            "beats": [{"show": "whole", "seconds": 1.2, "title": titles["start"]},
                      {"show": "apart", "seconds": round(close_start - 1.2, 3), "title": titles["teardown"]},
                      close]}


def template(info: dict, teardown: dict | None = None) -> dict:
    """A starting plan for an object: its TEARDOWN clip if it has one, else whole -> apart -> close."""
    labels = {p["name"]: p.get("label") for p in info["parts"]}
    if teardown:
        return from_teardown(teardown, labels, info["object"])
    apart = [p["name"] for p in sorted(info["parts"], key=lambda q: -abs(q.get("travel_mm", 0)))
             if p.get("comes_apart")]
    focus = apart[:3] or list(labels)[:3]
    return {"object": info["object"], "format": "vertical", "sound": "none",
            "beats": [{"show": "whole", "seconds": 2, "title": info["object"].replace("_", " ").capitalize()},
                      {"show": "apart", "seconds": 4, "title": "What's inside"},
                      {"show": "close", "seconds": 4, "parts": focus, "title": "The main parts",
                       "labels": {p: labels[p] for p in focus}}]}


def schema(info: dict) -> dict:
    """JSON Schema of a plan for this object, with the part names as a fixed list. Give it to a
    local model as its structured-output schema (LM Studio, Ollama, llama.cpp) so it can only
    write valid part names and choices."""
    part = {"type": "string", "enum": [p["name"] for p in info["parts"]]}
    parts = {"type": "array", "items": part, "minItems": 1, "maxItems": LIMITS["close_parts"]}
    move = {"type": "object", "additionalProperties": False, "required": ["parts", "how", "with"],
            "properties": {"parts": parts, "how": {"type": "string", "enum": list(MOVES)},
                           "with": {"type": "string", "enum": list(DRIVERS)},
                           "axis": {"type": "string", "enum": list(AXES)},
                           "amount": {"type": "number", "minimum": 0.1},
                           "speed": {"type": "number", "minimum": 0.1}}}
    beat = {"type": "object", "additionalProperties": False, "required": ["show", "seconds"],
            "properties": {"show": {"type": "string", "enum": list(SHOWS)},
                           "seconds": {"type": "number", "minimum": LIMITS["beat_min_s"],
                                       "maximum": LIMITS["beat_max_s"]},
                           "title": {"type": "string", "maxLength": LIMITS["title"]},
                           "parts": parts,
                           # Labels: one optional field per part (plain properties work in every
                           # structured-output engine; propertyNames does not).
                           "labels": {"type": "object", "additionalProperties": False,
                                      "properties": {p["name"]: {"type": "string", "maxLength": LIMITS["label"]}
                                                     for p in info["parts"]}},
                           "move": move,
                           "glow": parts,
                           "note": {"type": "string", "maxLength": LIMITS["note"]}}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": f"Explainer plan: {info['object']}",
            "type": "object", "additionalProperties": False, "required": ["object", "sound", "beats"],
            "properties": {"object": {"type": "string", "enum": [info["object"]]},
                           "format": {"type": "string", "enum": list(FORMATS)},
                           "sound": {"type": "string", "enum": list(sounds.PRESETS) + ["none", "file"]},
                           "sound_file": {"type": "string"},
                           "beats": {"type": "array", "items": beat, "minItems": 1, "maxItems": LIMITS["beats"]}}}


def menu() -> dict:
    """Every choice a plan can make, in plain words (for prompts and the MCP tool)."""
    return {"show": SHOWS, "move.how": MOVES, "move.with": DRIVERS, "move.axis": list(AXES),
            "sound": {**sounds.PRESETS, "none": "no sound", "file": "your own WAV/MP3 in sound_file"},
            "format": {k: f"{w}x{h}" for k, (w, h) in FORMATS.items()}, "limits": LIMITS}


EXAMPLE_PLANS = [
    ("Show what is inside a dynamic microphone and how sound moves its diaphragm",
     {"object": "dynamic_mic", "format": "vertical", "sound": "drums_and_voice",
      "beats": [{"show": "whole", "seconds": 1.5, "title": "Dynamic microphone"},
                {"show": "apart", "seconds": 4, "title": "What's inside"},
                {"show": "close", "seconds": 6.5, "parts": ["diaphragm", "voice_coil", "magnet"],
                 "title": "Sound moves the diaphragm",
                 "move": {"parts": ["diaphragm", "voice_coil"], "how": "vibrate", "with": "sound"},
                 "glow": ["voice_coil"],
                 "labels": {"diaphragm": "Diaphragm", "voice_coil": "Voice coil", "magnet": "Magnet"}}]}),
    ("Name the parts of a woofer, then put it back together (no sound)",
     {"object": "woofer_6in5", "format": "wide", "sound": "none",
      "beats": [{"show": "whole", "seconds": 2, "title": "A 6.5-inch woofer"},
                {"show": "apart", "seconds": 4, "title": "The parts",
                 "labels": {"cone": "Cone", "voice_coil": "Voice coil", "magnet": "Ferrite magnet"}},
                {"show": "together", "seconds": 3, "title": "Back in one piece"}]}),
]

RULES = [
    "Write only one JSON object. No text before or after it.",
    "Use only the part names in PARTS (the left column), spelled exactly.",
    "3 to 5 beats; the whole clip 8 to 20 seconds unless the brief says otherwise.",
    "Start with a 'whole' beat. Use 'apart' before you close in on inside parts.",
    "Titles: at most 40 characters, one idea, plain words. Labels: at most 22 characters, at most 5 a beat.",
    "Only move parts that really move that way in the real object (PARTS marks the ones that move with sound).",
    "Use \"with\": \"sound\" only if the plan has a sound; otherwise use \"steady\" or no move.",
    "Do not write sizes, facts or numbers in titles unless the brief gives them; the narration says facts.",
]


def prompt(info: dict, brief: str) -> str:
    """A complete prompt for a small local model: the menu, this object's parts, two examples
    and the brief. Pair it with ``schema(info)`` as the structured-output schema."""
    rows = "\n".join(f"  {p['name']:<18} {p['label']:<22} "
                     f"{'comes apart' if p.get('comes_apart') else 'stays in place'}"
                     f"{', moves with sound' if p.get('moves_with_sound_in_real_life') else ''}"
                     for p in info["parts"])
    menu_lines = ["show:"] + [f"  {k}: {v}" for k, v in SHOWS.items()]
    menu_lines += ["move.how:"] + [f"  {k}: {v}" for k, v in MOVES.items()]
    menu_lines += ["move.with:"] + [f"  {k}: {v}" for k, v in DRIVERS.items()]
    menu_lines += ["move.axis: up (default), side, front"]
    menu_lines += ["sound:"] + [f"  {k}: {v}" for k, v in sounds.PRESETS.items()] + ["  none: no sound"]
    menu_lines += ["format: vertical (Shorts), wide (YouTube), square"]
    ex = "\n\n".join(f"Brief: {b}\nPlan:\n{json.dumps(p)}" for b, p in EXAMPLE_PLANS)
    return (f"You write a plan for a short 3D explainer clip of one object. The plan is JSON.\n\n"
            f"OBJECT: {info['object']}\n\nPARTS (name, on-screen label, what it does):\n{rows}\n\n"
            f"CHOICES:\n" + "\n".join(menu_lines) + "\n\n"
            "A beat looks like: {\"show\": ..., \"seconds\": ..., \"title\": ..., \"parts\": [...], "
            "\"labels\": {part: text}, \"move\": {\"parts\": [...], \"how\": ..., \"with\": ...}, "
            "\"glow\": [...]}. Only show and seconds are needed; 'close' also needs parts.\n\n"
            "RULES:\n" + "\n".join(f"- {r}" for r in RULES) + "\n\n"
            f"EXAMPLES:\n{ex}\n\n"
            f"Brief: {brief}\nPlan:\n")
