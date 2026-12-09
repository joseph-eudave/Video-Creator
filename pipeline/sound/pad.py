"""Procedural background bed: soft chord pad (+ optional pluck arpeggio) sized to a lesson.

The fallback music engine: needs no GPU and no model, and it is our own synthesis
(licence: own-synthesis). Moods map to a key, tempo and chord progression; seed varies voicings.
"""

from __future__ import annotations

import numpy as np

from . import recipe as R

SR = R.SR

MOODS = {
    #            root   mode      bpm  progression (scale degrees)   arp
    "curious":   ("D3", "dorian",   84, [1, 4, 6, 5], True),
    "uplifting": ("C3", "major",    96, [1, 5, 6, 4], True),
    "focused":   ("A2", "minor",    76, [1, 6, 3, 7], False),
    "calm":      ("F3", "major",    68, [1, 4, 1, 5], False),
}
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10]}


def _triad(root_hz: float, scale: list[int], degree: int) -> list[float]:
    idx = degree - 1
    notes = []
    for k in (0, 2, 4):
        i = idx + k
        semis = scale[i % 7] + 12 * (i // 7)
        notes.append(root_hz * 2 ** (semis / 12))
    return notes


def _voice(freqs, dur, wave="saw", amp=0.18):
    n = int(dur * SR)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.004):                         # gentle detune for width
            out += R._osc(wave, np.full(n, f * (1 + det)))
    return out * amp / (2 * len(freqs))


def bed(duration: float, mood: str = "curious", seed: int = 1) -> np.ndarray:
    root, mode, bpm, prog, arp = MOODS.get(mood, MOODS["curious"])
    scale = SCALES[mode]
    rng = np.random.default_rng(seed)
    bar = 4 * 60.0 / bpm
    n_total = int((duration + 2.0) * SR)
    pad = np.zeros(n_total)
    pluck = np.zeros(n_total)
    t, i = 0.0, 0
    root_hz = R.note_hz(root)
    while t < duration + 2.0:
        deg = prog[i % len(prog)]
        chord = _triad(root_hz, scale, deg)
        if rng.random() < 0.5:                               # inversion for smoother motion
            chord = [chord[1], chord[2], chord[0] * 2]
        seg = R.envelope(_voice(chord, bar, "saw"), {"a": bar * 0.35, "d": 0.2, "s": 0.85, "r": bar * 0.3})
        a = int(t * SR)
        pad[a:a + len(seg)] += seg[: max(0, n_total - a)]
        if arp:
            step = bar / 8
            for k in range(8):
                f = chord[k % 3] * (2 if k >= 4 else 1) * 2
                note = R.envelope(R._osc("triangle", np.full(int(step * SR), f)) * 0.06,
                                  {"a": 0.005, "d": step * 0.6, "s": 0.0, "r": 0.01})
                b = int((t + k * step) * SR)
                pluck[b:b + len(note)] += note[: max(0, n_total - b)]
        t += bar
        i += 1
    mix = R.apply(pad, [{"fx": "lowpass", "cutoff": 1400}]) + R.apply(pluck, [{"fx": "lowpass", "cutoff": 5000}])
    try:
        mix = R.apply(mix, [{"fx": "reverb", "room": 0.8, "mix": 0.35, "tail": 0.1}])
        mix = mix[0] if mix.ndim == 2 else mix
    except RuntimeError:                                     # no pedalboard: dry is fine
        pass
    mix = mix[: int(duration * SR)]
    fade = int(1.5 * SR)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return R.normalise_peak(mix, -6.0)


def render_to(out, duration: float, mood: str = "curious", seed: int = 1) -> dict:
    x = bed(duration, mood, seed)
    R.write_wav(out, x)
    return {"seconds": round(len(x) / SR, 3), "engine": "pad", "mood": mood, "seed": seed}
