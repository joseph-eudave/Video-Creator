"""Procedural one-shot effects (own synthesis): whoosh, click, rise, impact, pop.

Used when the library has no tagged sample and Stable Audio is off or busy. Short and quiet
by design: transitions should be felt more than heard.
"""

from __future__ import annotations

import numpy as np

from . import recipe as R

SR = R.SR


def _noise(dur, seed=3, color="pink"):
    return R.source({"type": "noise", "color": color, "dur": dur, "seed": seed, "amp": 1.0})


def whoosh(dur=0.45, seed=3):
    x = _noise(dur, seed)
    x = R.apply(x, [{"fx": "highpass", "cutoff": [300, 2500]}, {"fx": "lowpass", "cutoff": [1500, 9000]}])
    return R.envelope(x, {"a": dur * 0.55, "d": 0.01, "s": 1.0, "r": dur * 0.4})


def rise(dur=1.2, seed=4):
    x = _noise(dur, seed) * 0.6 + R.source({"type": "osc", "wave": "saw", "freq": [110, 880], "dur": dur, "amp": 0.3})
    x = R.apply(x, [{"fx": "lowpass", "cutoff": [400, 8000]}])
    return R.envelope(x, {"a": dur * 0.9, "d": 0.01, "s": 1.0, "r": 0.05})


def click(seed=5):
    x = R.source({"type": "osc", "wave": "sine", "freq": [2400, 900], "dur": 0.04, "amp": 1.0})
    return R.envelope(x, {"a": 0.001, "d": 0.035, "s": 0.0, "r": 0.004})


def pop(seed=6):
    x = R.source({"type": "osc", "wave": "sine", "freq": [180, 900], "dur": 0.09, "amp": 1.0})
    return R.envelope(x, {"a": 0.002, "d": 0.08, "s": 0.0, "r": 0.008})


def impact(seed=7):
    body = R.source({"type": "osc", "wave": "sine", "freq": [90, 40], "dur": 0.6, "amp": 1.0})
    snap = R.apply(_noise(0.6, seed, "white"), [{"fx": "lowpass", "cutoff": [6000, 300]}]) * 0.4
    return R.envelope(body + snap, {"a": 0.002, "d": 0.55, "s": 0.0, "r": 0.04})


KINDS = {"whoosh": whoosh, "rise": rise, "click": click, "pop": pop, "impact": impact}


def render_to(kind: str, out, seed: int = 3) -> dict:
    x = R.normalise_peak(KINDS[kind](seed=seed) if kind in ("whoosh", "rise") else KINDS[kind](seed), -3.0)
    R.write_wav(out, x)
    return {"seconds": round(len(x) / SR, 3), "kind": kind, "engine": "procedural"}
