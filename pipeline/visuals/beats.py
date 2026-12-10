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
            # live audio visualizers: need the segment's "demo" recipe
            "live": ["panels"], "scope": [], "spectrum": [], "spectrogram": [], "waveform": [],
            "envelope": [], "chain": [], "meter": []}
LIVE = {"live", "scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter"}
SOURCES = {"osc", "noise", "chord", "additive", "fm", "file"}
EFFECTS = {"lowpass", "highpass", "ladder", "gain", "distortion", "compressor", "limiter", "chorus", "phaser",
           "delay", "reverb", "bitcrush", "tremolo", "pan"}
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
        if t == "statement" and len(str(b["text"]).split()) > 12:
            errors.append(f"{sid}: statement text over 12 words")
    if segments and segments[0].get("visual", {}).get("type") == "keep":
        errors.append("s01: the first visual cannot be keep")
    return errors
