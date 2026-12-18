"""Live audio visualizers for lesson_scene: they move with the demo audio, frame by frame.

Each builder returns (mobject, update(t)) for a panel of size w x h. t is seconds into the demo clip.
The picture is computed from the very samples the viewer hears (the demo WAV), so sound and
picture can never drift apart.

  scope        oscilloscope, triggered on a rising zero crossing (stable waveform)
  spectrum     log-frequency spectrum (Hann FFT), with optional moving marker (e.g. a filter cutoff)
  spectrogram  log-frequency spectrogram revealed left to right with a playhead
  waveform     whole-clip waveform, playhead, played part lit
  envelope     ADSR curve with a dot riding the current amplitude
  chain        signal chain boxes (source -> fx -> out); the box being heard glows with the level
  meter        level meter: RMS bar, peak hold, dBFS scale
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, Arrow, Dot, ImageMobject, Line, Rectangle, RoundedRectangle,
                   Text, VGroup, VMobject)

FMIN, FMAX = 30.0, 16000.0
DB_FLOOR = -84.0


def _vm(**kw):
    """A bare path that fits the renderer: with --renderer=opengl, Manim 0.22's VGroup takes only OpenGLVMobject
    and a plain VMobject is the Cairo class (every scope, spectrum, envelope panel failed and fell back to a
    statement). Line, Rectangle and VGroup convert themselves; a bare VMobject does not."""
    from manim import config
    if "opengl" in str(config.renderer).lower():
        from manim.mobject.opengl.opengl_vectorized_mobject import OpenGLVMobject
        return OpenGLVMobject(**kw)
    return VMobject(**kw)


def _k(ref, size: float) -> float:
    """How much the panel was scaled since it was built (fit() shrinks two-panel layouts): the reference
    shape's width (or height) now over what it was built at. Updates draw at k times their build size, else a
    trace drawn at build size spills past the shrunken frame (lesson 5, two-panel shots)."""
    return float(ref.width / size) if size else 1.0


def _anchor():
    """Invisible point at the panel's origin: updates add its position, so a panel can be moved freely."""
    return Dot([0, 0, 0], radius=0.001, fill_opacity=0, stroke_opacity=0)


class Clip:
    def __init__(self, x: np.ndarray, sr: int):
        self.x = x.mean(axis=0) if x.ndim == 2 else x
        self.stereo = x if x.ndim == 2 and x.shape[0] == 2 else None
        self.sr = sr
        self.dur = len(self.x) / sr

    def at(self, t: float, n: int) -> np.ndarray:
        i = int(t * self.sr)
        i0 = max(0, i - n // 2)
        seg = self.x[i0:i0 + n]
        return np.pad(seg, (0, n - len(seg)))


def _log_x(f, w):
    return (np.log10(np.clip(f, FMIN, FMAX)) - np.log10(FMIN)) / (np.log10(FMAX) - np.log10(FMIN)) * w - w / 2


def _axis_labels(w, h, color, size=18):
    g = VGroup()
    for f, lab in ((100, "100"), (1000, "1k"), (10000, "10k")):
        x = _log_x(f, w)
        g.add(Line([x, -h / 2, 0], [x, h / 2, 0], stroke_width=1, color=color, stroke_opacity=0.35))
        g.add(Text(lab, font_size=size, color=color).move_to([x, -h / 2 - 0.22, 0]))
    g.add(Text("Hz", font_size=size, color=color).move_to([-w / 2 + 0.2, -h / 2 - 0.22, 0]))
    return g


def scope(clip: Clip, w, h, color, muted, freq_hint=None, window_ms=None):
    if window_ms is None:
        window_ms = 4000.0 / freq_hint if freq_hint else 20.0
    n = max(64, int(clip.sr * window_ms / 1000))
    frame = Rectangle(width=w, height=h, stroke_color=muted, stroke_width=1.5)
    mid = Line([-w / 2, 0, 0], [w / 2, 0, 0], color=muted, stroke_width=1, stroke_opacity=0.4)
    trace = _vm(stroke_color=color, stroke_width=3)
    xs = np.linspace(-w / 2, w / 2, n)
    anc = _anchor()

    def update(t):
        o = anc.get_center()
        big = clip.at(t, n * 3)
        start = n
        cross = np.where((big[n:2 * n - 1] <= 0) & (big[n + 1:2 * n] > 0))[0]
        if len(cross):
            start = n + int(cross[0])
        seg = big[start:start + n]
        seg = np.pad(seg, (0, n - len(seg)))
        ys = np.clip(seg, -1, 1) * h * 0.45
        trace.set_points_as_corners(np.column_stack([xs, ys, np.zeros(n)]) * _k(frame, w) + o)

    update(0)
    return VGroup(frame, mid, trace, anc), update


def spectrum(clip: Clip, w, h, color, muted, marker=None, window=2048, nfft=8192, points=420, fall_db=9.0):
    """marker: function t -> Hz (e.g. a filter cutoff) drawn as a moving line."""
    frame = Rectangle(width=w, height=h, stroke_color=muted, stroke_width=1.5)
    labels = _axis_labels(w, h, muted)
    curve = _vm(stroke_color=color, stroke_width=3)
    fill = _vm(stroke_width=0, fill_color=color, fill_opacity=0.25)
    freqs = np.fft.rfftfreq(nfft, 1 / clip.sr)
    grid = np.geomspace(FMIN, FMAX, points)
    win = np.blackman(window)                          # low side lobes: clean gaps between harmonics
    norm = np.sum(win) / 2
    xs = _log_x(grid, w)
    mk = Line([0, -h / 2, 0], [0, h / 2, 0], color="#FFFFFF", stroke_width=3) if marker else None
    mk_lab = Text("cutoff", font_size=18, color="#FFFFFF") if marker else None
    smooth = {"prev": None}
    anc = _anchor()

    def update(t):
        o = anc.get_center()
        X = np.abs(np.fft.rfft(clip.at(t, window) * win, n=nfft)) / norm   # zero-padded: finer bins
        db = 20 * np.log10(np.interp(grid, freqs, X) + 1e-9)
        db = np.clip(db, DB_FLOOR, 0)
        if smooth["prev"] is not None:                       # instant attack, quick fall-back
            db = np.maximum(db, smooth["prev"] - fall_db)
        smooth["prev"] = db
        ys = (db - DB_FLOOR) / -DB_FLOOR * h - h / 2
        k = _k(frame, w)
        pts = np.column_stack([xs, ys, np.zeros(points)])
        curve.set_points_as_corners(pts * k + o)
        fill.set_points_as_corners(np.vstack([[xs[0], -h / 2, 0], pts, [xs[-1], -h / 2, 0], [xs[0], -h / 2, 0]]) * k + o)
        if mk is not None:
            x = _log_x(marker(t), w) * k
            mk.put_start_and_end_on(o + [x, -h / 2 * k, 0], o + [x, h / 2 * k, 0])
            mk_lab.next_to(mk, UP, buff=0.05)

    update(0)
    g = VGroup(frame, labels, fill, curve, anc)
    if mk is not None:
        g.add(mk, mk_lab)
    return g, update


def spectrogram(clip: Clip, w, h, color, muted, rows=540, cols=1000, nfft=2048):
    hop = max(1, (len(clip.x) - nfft) // cols)
    cols = min(cols, max(1, (len(clip.x) - nfft) // hop))
    win = np.hanning(nfft)
    freqs = np.fft.rfftfreq(nfft, 1 / clip.sr)
    grid = np.geomspace(FMIN, FMAX, rows)
    img = np.zeros((rows, cols))
    for c in range(cols):
        seg = clip.x[c * hop:c * hop + nfft]
        seg = np.pad(seg, (0, nfft - len(seg)))
        X = np.abs(np.fft.rfft(seg * win)) / (np.sum(win) / 2)
        img[:, c] = 20 * np.log10(np.interp(grid, freqs, X) + 1e-9)
    v = np.clip((img - DB_FLOOR) / -DB_FLOOR, 0, 1)[::-1]          # high frequencies on top
    acc = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    rgb = (v[..., None] ** 1.3 * (0.35 * 255 + 0.65 * acc) + (1 - v[..., None]) * np.array([15, 23, 38])).astype(np.uint8)
    pic = ImageMobject(rgb).stretch_to_fit_width(w).stretch_to_fit_height(h)
    cover = Rectangle(width=w, height=h, fill_color="#0F1726", fill_opacity=1, stroke_width=0)
    head = Line([-w / 2, -h / 2, 0], [-w / 2, h / 2, 0], color="#FFFFFF", stroke_width=3)
    frame = Rectangle(width=w, height=h, stroke_color=muted, stroke_width=1.5)
    hz = VGroup(*[Text(l, font_size=18, color=muted).move_to([-w / 2 - 0.35, (np.log10(f) - np.log10(FMIN)) /
                                                                 (np.log10(FMAX) - np.log10(FMIN)) * h - h / 2, 0])
                  for f, l in ((100, "100"), (1000, "1k"), (10000, "10k"))])

    anc = _anchor()

    def update(t):
        o = anc.get_center()
        p = float(np.clip(t / clip.dur, 0, 1))
        k = _k(frame, w)
        x = (-w / 2 + p * w) * k
        rest = max(1e-3, w * (1 - p) * k)
        cover.stretch_to_fit_width(rest).move_to(o + [x + rest / 2, 0, 0])
        cover.set_opacity(0 if p >= 0.999 else 1)
        head.put_start_and_end_on(o + [x, -h / 2 * k, 0], o + [x, h / 2 * k, 0])

    update(0)
    return Group_(pic, cover, frame, head, hz, anc), update


def waveform(clip: Clip, w, h, color, muted, points=1200):
    n = len(clip.x)
    step = max(1, n // points)
    env = np.array([np.max(np.abs(clip.x[i:i + step])) for i in range(0, step * points, step)])
    env = env / (np.max(env) or 1)
    xs = np.linspace(-w / 2, w / 2, len(env))
    bars_dim = VGroup(*[Line([x, -a * h / 2, 0], [x, a * h / 2, 0], stroke_width=2, color=muted)
                        for x, a in zip(xs[::2], env[::2])])
    bars_lit = VGroup(*[Line([x, -a * h / 2, 0], [x, a * h / 2, 0], stroke_width=2, color=color)
                        for x, a in zip(xs[::2], env[::2])])
    head = Line([-w / 2, -h / 2, 0], [-w / 2, h / 2, 0], color="#FFFFFF", stroke_width=3)
    anc = _anchor()

    def update(t):
        o = anc.get_center()
        p = float(np.clip(t / clip.dur, 0, 1))
        k = int(p * len(bars_lit))
        for i, b in enumerate(bars_lit):
            b.set_stroke(opacity=1.0 if i < k else 0.0)
        kk = _k(bars_dim, span)
        x = (-w / 2 + p * w) * kk
        head.put_start_and_end_on(o + [x, -h / 2 * kk, 0], o + [x, h / 2 * kk, 0])

    span = bars_dim.width
    update(0)
    return VGroup(bars_dim, bars_lit, head, anc), update


def envelope(env: dict, total: float, w, h, color, muted, adsr_curve=None):
    t_curve, y_curve = adsr_curve(env, total)
    pts = np.column_stack([t_curve / total * w - w / 2, y_curve * h - h / 2, np.zeros(len(t_curve))])
    line = _vm(stroke_color=muted, stroke_width=4).set_points_as_corners(pts)
    lit = _vm(stroke_color=color, stroke_width=6)
    dot = Dot(pts[0], color=color, radius=0.1)
    names = VGroup()
    a, d, r = float(env.get("a", 0.01)), float(env.get("d", 0.1)), float(env.get("r", 0.2))
    for label, tt in (("A", a / 2), ("D", a + d / 2), ("S", (a + d + total - r) / 2), ("R", total - r / 2)):
        names.add(Text(label, font_size=24, color=muted).move_to([tt / total * w - w / 2, -h / 2 - 0.3, 0]))
    base = Line([-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], color=muted, stroke_width=1)
    anc = _anchor()

    def update(t):
        o = anc.get_center()
        k = int(np.clip(t / total, 0, 1) * (len(pts) - 1))
        sc = _k(base, w)
        dot.move_to(pts[k] * sc + o)
        lit.set_points_as_corners(pts[:max(2, k + 1)] * sc + o)

    update(0)
    return VGroup(base, line, lit, dot, names, anc), update


def chain(clip: Clip, stages: list[str], w, h, color, muted, palette):
    n = len(stages)
    bw = min(1.9, (w - 0.4 * (n - 1)) / n)
    boxes = VGroup()
    for i, s in enumerate(stages):
        box = RoundedRectangle(width=bw, height=min(1.0, h), corner_radius=0.15,
                               stroke_color=palette[i % len(palette)], stroke_width=3,
                               fill_color=palette[i % len(palette)], fill_opacity=0.08)
        lab = Text(s, font_size=22, color="#F4F1EA")
        if lab.width > bw * 0.85:
            lab.scale_to_fit_width(bw * 0.85)
        boxes.add(VGroup(box, lab.move_to(box)))
    boxes.arrange(RIGHT, buff=0.4)
    if boxes.width > w:
        boxes.scale_to_fit_width(w)
    arrows = VGroup(*[Arrow(boxes[i].get_right(), boxes[i + 1].get_left(), buff=0.05, color=muted,
                            stroke_width=3, max_tip_length_to_length_ratio=0.3) for i in range(n - 1)])
    level = Rectangle(width=boxes.width, height=0.12, stroke_width=0, fill_color=color, fill_opacity=0.9)
    level.next_to(boxes, DOWN, buff=0.3).align_to(boxes, LEFT)

    def update(t):
        rms = float(np.sqrt(np.mean(clip.at(t, 1024) ** 2)) + 1e-9)
        a = float(np.clip((20 * np.log10(rms) + 50) / 50, 0.02, 1))
        level.stretch_to_fit_width(max(0.02, boxes.width * a)).align_to(boxes, LEFT)
        boxes[-1][0].set_fill(opacity=0.08 + 0.5 * a)

    update(0)
    return VGroup(boxes, arrows, level), update


def meter(clip: Clip, w, h, color, muted):
    bar_w = min(0.8, w * 0.25)
    frame = Rectangle(width=bar_w, height=h, stroke_color=muted, stroke_width=1.5)
    bar = Rectangle(width=bar_w * 0.9, height=0.01, stroke_width=0, fill_color=color, fill_opacity=1)
    peak = Line([-bar_w / 2, 0, 0], [bar_w / 2, 0, 0], color="#FF6B6B", stroke_width=4)
    ticks = VGroup()
    for db in (0, -6, -12, -24, -48):
        y = (db + 60) / 60 * h - h / 2
        ticks.add(Text(f"{db}", font_size=20, color=muted).move_to([bar_w / 2 + 0.45, y, 0]))
    label = Text("dBFS", font_size=20, color=muted).next_to(frame, DOWN, buff=0.15)
    hold = {"p": -60.0, "t": 0.0}
    anc = _anchor()

    def update(t):
        o = anc.get_center()
        seg = clip.at(t, 1024)
        rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        pk = 20 * np.log10(np.max(np.abs(seg)) + 1e-9)
        if pk > hold["p"] or t - hold["t"] > 1.0:
            hold["p"], hold["t"] = pk, t
        k = float(frame.height / h) if h else 1.0
        hh = max(0.01, (np.clip(rms, -60, 0) + 60) / 60 * h * k)
        bar.stretch_to_fit_height(hh).move_to(o + [0, -h * k / 2 + hh / 2, 0])
        y = ((np.clip(hold["p"], -60, 0) + 60) / 60 * h - h / 2) * k
        peak.put_start_and_end_on(o + [-bar_w * k / 2, y, 0], o + [bar_w * k / 2, y, 0])

    update(0)
    return VGroup(frame, bar, peak, ticks, label, anc), update


def Group_(*mobs):
    from manim import Group
    return Group(*mobs)
