"""Generic lesson scene: renders a script's visual beats with no hand-written scene code (M3).

Each segment carries a `visual` beat in the DSL below. The scene builds it in the stage area,
holds it for the segment's fitted duration (VC_TIMING), burns in the narration as captions,
and takes its look from the lesson's variation (layout, accent, pacing).

Beat types (all fields optional unless marked *):
  statement  {text*, sub}                         big sentence, the hook default
  equation   {tex*, note}                         LaTeX, written on
  plot       {expr*, x: [min,max], y: [min,max], label, x_label, y_label}
             expr uses x and numpy names: sin, cos, exp, log, sqrt, pi, abs, ...
  sum_of     {terms*: [expr...], x, labels, colors}       a curve split into the terms that add up to it
  bars       {labels*, values*, unit, colors}             bar chart, grows in
  compare    {left*: {title, text}, right*: {...}}
  steps      {items*: [short labels]}             items revealed one by one
  number     {value*, unit, label}                big counter
  timeline   {events*: [{at, label}]}
  keep       {}                                   keep the previous beat on screen (emphasis only)
  keyboard   {notes*: ["C4","E4","G4"], range, labels, label, colors}   piano keys with notes lit
  diagram    {nodes*: ["Mic","EQ","Compressor"], direction: right|down, highlight: index}   boxes + arrows
  manim      {code*}                              free-form fallback, allow-listed (visuals/freeform.py)
  live audio (need the segment's "demo"): scope, spectrum, spectrogram, waveform, envelope, chain, meter,
             or live {panels: [two of those], titles}. They move with the demo sound (visuals/live.py).

Run by pipeline/vc.py with VC_SCRIPT, VC_TIMING, VC_ORIENTATION. By hand:
  VC_SCRIPT=script.en.json manim -ql lesson_scene.py Lesson
"""

from __future__ import annotations

import json
import os
import textwrap
from pathlib import Path

import sys

import numpy as np
import re
from manim import *  # noqa: F403

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live  # noqa: E402
from sound import recipe as rcp  # noqa: E402

SCRIPT = json.loads(Path(os.environ["VC_SCRIPT"]).read_text(encoding="utf-8-sig"))
TIMING = json.loads(Path(os.environ["VC_TIMING"]).read_text(encoding="utf-8")) if os.environ.get("VC_TIMING") else None
ORIENT = os.environ.get("VC_ORIENTATION", SCRIPT.get("orientation", "vertical"))
VAR = json.loads(os.environ["VC_VARIATION"]) if os.environ.get("VC_VARIATION") else SCRIPT.get("variation", {})
SEGS = SCRIPT["segments"]
DUR = ({s["id"]: s["fit_s"] for s in TIMING["segments"]} if TIMING
       else {s["id"]: float(s.get("fit_s", s.get("duration_s", 5))) for s in SEGS})
CAPTIONS = os.environ.get("VC_CAPTIONS", "1") != "0"
DEMO_DIR = Path(os.environ["VC_DEMO_DIR"]) if os.environ.get("VC_DEMO_DIR") else None
DEMO_T = ({s["id"]: (s["demo_start_s"], s["demo_s"]) for s in TIMING["segments"] if "demo_start_s" in s}
          if TIMING else {})
LIVE_TYPES = ("scope", "spectrum", "spectrogram", "waveform", "envelope", "chain", "meter")

# brand (plan/brand-direction.md): navy ground, amber primary accent, mint/coral secondary
BG, INK, MUTED = "#0F1726", "#F4F1EA", "#9AA6B8"
ACCENTS = {"amber": "#FF9F1C", "mint": "#4FD1A5", "coral": "#FF6B6B"}
ACC = ACCENTS.get(VAR.get("accent", "amber"), ACCENTS["amber"])
PALETTE = [ACC] + [c for c in ("#FF9F1C", "#4FD1A5", "#6AA9FF", "#FF6B6B") if c != ACC]
PACE = 0.75 if VAR.get("pacing") == "brisk" else 1.0       # animation run-time factor
LAYOUT = VAR.get("layout", "center_stage")

if ORIENT == "vertical":
    config.pixel_width, config.pixel_height = 1080, 1920
    config.frame_width = 8.0
    config.frame_height = 8.0 * 1920 / 1080
    STAGE_W, STAGE_H, STAGE_Y, CAP_Y, TITLE_Y, WRAP = 7.0, 7.6, 0.9, -4.3, 6.3, 30
else:
    config.pixel_width, config.pixel_height = 1920, 1080
    config.frame_width = 14.2
    config.frame_height = 14.2 * 1080 / 1920
    STAGE_W, STAGE_H, STAGE_Y, CAP_Y, TITLE_Y, WRAP = 12.0, 5.2, 0.3, -3.2, 3.4, 60
config.background_color = BG

SAFE_NAMES = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs", "pi", "e",
                                          "sinh", "cosh", "tanh", "arctan", "floor", "sign", "maximum", "minimum")}


def f_of(expr: str):
    code = compile(str(expr).replace("^", "**"), "<expr>", "eval")
    for name in code.co_names:
        if name not in SAFE_NAMES and name != "x":
            raise ValueError(f"name {name!r} not allowed in expr {expr!r}")
    return lambda x: float(eval(code, {"__builtins__": {}}, {**SAFE_NAMES, "x": x}))


_GLYPHS = {"⅐": "1/7", "⅑": "1/9", "⅒": "1/10", "⅙": "1/6", "⅛": "1/8", "⅚": "5/6", "⅜": "3/8", "⅝": "5/8",
           "⅞": "7/8", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5"}


def T(text, size=34, color=INK, weight=NORMAL, width=None):
    """Wrapped text. Fraction glyphs the fonts lack (they render as white boxes) are spelled out."""
    width = width or STAGE_W
    text = "".join(_GLYPHS.get(ch, ch) for ch in str(text))
    lines = textwrap.wrap(str(text), max(8, int(width * 118 / size)), break_long_words=False, break_on_hyphens=False)
    g = VGroup(*[Text(l, font_size=size, color=color, weight=weight) for l in lines]).arrange(DOWN, buff=0.14)
    if g.width > width:
        g.scale_to_fit_width(width)
    return g


FLOOR = None      # top of this segment's caption block (+ margin): visuals stay above it


def room() -> float:
    """Height a visual centred on the stage may use without reaching the current captions."""
    return STAGE_H if FLOOR is None else max(2.0, min(STAGE_H, 2 * (STAGE_Y - FLOOR)))


def fit(m: Mobject, w=None, h=None):
    w, h = w or STAGE_W, min(h or STAGE_H, room())
    if m.width > w:
        m.scale_to_fit_width(w)
    if m.height > h:
        m.scale_to_fit_height(h)
    return m


_BAD_CITE = re.compile(r"check|comput|calculat|verif|derived|manim|code|script|segment|=|≈|\bwhich is\b|"
                       r"comprobad|calculad|verificad|código", re.I)


def good_cite(cite) -> str | None:
    """A source line names a publication or organisation ("NASA, 2023", "Wikipedia, Loudspeaker"). Fact-checker
    notes about how a number was verified ("Checked against the Manim code...", "18.85 = 6π") are not sources:
    they never reach the screen."""
    c = str(cite or "").strip().strip(".")
    if not c or len(c) > 48 or _BAD_CITE.search(c):
        return None
    return c


class Lesson(Scene):
    def construct(self):
        title_text = SCRIPT.get("ui", {}).get("title") or SCRIPT.get("title", "")
        self.title = T(title_text, 30, MUTED, BOLD).move_to(UP * TITLE_Y) if title_text else None
        if self.title is not None:
            self.add(self.title)                                  # hook first: no intro animation
        self.current = None
        for seg in SEGS:
            self.segment(seg)

    # ---------------------------------------------------------------- timing + captions
    def segment(self, seg):
        sid = seg["id"]
        t0 = self.renderer.time
        cap = self.caption(seg["narration"]) if CAPTIONS else None
        global FLOOR
        FLOOR = cap.get_top()[1] + 0.25 if cap else None
        if cap:
            self.add(cap)
        cite = self.citation(seg.get("cite"), cap)
        if cite is not None:
            self.add(cite)
        beat = seg.get("visual") or {"type": "statement", "text": (seg.get("on_screen") or [seg["narration"]])[0]}
        budget = max(0.6, DUR[sid] - 0.4)
        self.live_update, self.seg_now = None, seg
        if sid in DEMO_T:
            budget = max(0.5, min(budget, DEMO_T[sid][0] - 0.15))
        try:
            self.beat(beat, budget)
        except Exception as e:                                     # never lose a lesson to one bad beat
            print(f"[lesson_scene] {sid}: beat {beat.get('type')} failed ({e}); showing a statement instead")
            self.swap(fit(T((seg.get("on_screen") or [""])[0] or title_text_fallback(seg), 40, INK, BOLD)), 0.6)
        self.inspect(sid)
        if self.live_update is not None and sid in DEMO_T:
            start, dur = DEMO_T[sid]
            used = self.renderer.time - t0
            if start - used > 1e-3:
                self.wait(start - used)
            tracker, upd = ValueTracker(0), self.live_update
            self.current.add_updater(lambda m: upd(tracker.get_value()))
            self.play(tracker.animate.set_value(dur), run_time=dur, rate_func=linear)
            self.current.clear_updaters()
        left = DUR[sid] - (self.renderer.time - t0)
        if left > 1e-3:
            self.wait(left)
        if cap:
            self.remove(cap)
        if cite is not None:
            self.remove(cite)

    def inspect(self, sid):
        """Layout check after each beat (M3 render-and-inspect): inside the frame, clear of the captions
        and the title. Problems are printed for the QA stage; the render goes on."""
        if self.current is None:
            return
        m = self.current
        fw, fh = config.frame_width / 2, config.frame_height / 2
        l, r = m.get_left()[0], m.get_right()[0]
        b, t = m.get_bottom()[1], m.get_top()[1]
        probs = []
        if l < -fw + 0.15 or r > fw - 0.15 or b < -fh + 0.15 or t > fh - 0.15:
            probs.append("goes past the frame edge")
        cap_top = CAP_Y + 0.9
        if CAPTIONS and b < cap_top and l < STAGE_W / 2 and r > -STAGE_W / 2:
            probs.append(f"reaches into the caption band (bottom {b:.2f} < {cap_top:.2f})")
        if self.title is not None and t > self.title.get_bottom()[1] - 0.05:
            probs.append("touches the title")
        for p_ in probs:
            print(f"[lesson_scene] layout {sid}: {p_}", flush=True)

    def citation(self, cite, cap):
        """Small source line for a factual claim (segment field `cite`, e.g. "NASA, 2023"), above the captions."""
        cite = good_cite(cite)
        if not cite:
            return None
        label = ("Source: " if SCRIPT.get("language", "en") == "en" else "Fuente: ") + str(cite)
        t = T(label, 20, MUTED, width=STAGE_W * 0.9)
        if ORIENT == "vertical" and self.title is not None:
            # under the title: the band between title and stage is empty on phones, while the band above
            # the captions is where tall visuals (stacked waves, labels) end
            t.next_to(self.title, DOWN, buff=0.16)
        elif cap is not None:
            t.next_to(cap, UP, buff=0.18)
        else:
            t.move_to(UP * (CAP_Y + 0.6))
        return t.set_z_index(10)

    def caption(self, text):
        t = T(text, 28 if ORIENT == "vertical" else 30, WHITE, width=STAGE_W)
        bg = BackgroundRectangle(t, color=BLACK, fill_opacity=0.55, buff=0.18, corner_radius=0.1)
        return VGroup(bg, t).move_to(UP * CAP_Y).set_z_index(10)

    def swap(self, new: Mobject, rt=0.8):
        new.move_to(UP * STAGE_Y) if not getattr(new, "_placed", False) else None
        if FLOOR is not None and new.get_bottom()[1] < FLOOR and new.height > room():
            new.scale_to_fit_height(room()).move_to([new.get_center()[0], STAGE_Y, 0])
        if self.current is not None:
            self.play(FadeOut(self.current, shift=UP * 0.3), FadeIn(new, shift=UP * 0.3), run_time=rt * PACE)
        else:
            self.play(FadeIn(new, scale=0.96), run_time=rt * PACE)
        self.current = new

    def rt(self, budget, share):
        return max(0.3, min(budget * share, 3.0)) * PACE

    # ---------------------------------------------------------------- beats
    def beat(self, b, budget):
        kind = b.get("type", "statement")
        if kind in LIVE_TYPES:
            b = {**b, "type": "live", "panels": [kind]}
            kind = "live"
        getattr(self, f"b_{kind}")(b, budget)

    # ---------------------------------------------------------------- live audio visualizers
    def _clip(self):
        sid = self.seg_now["id"]
        if DEMO_DIR is None or not (DEMO_DIR / f"{sid}.wav").exists():
            raise FileNotFoundError(f"no demo audio for {sid}")
        x, sr = rcp.read_wav(DEMO_DIR / f"{sid}.wav")
        return live.Clip(x if x.shape[0] > 1 else x[0], sr)

    def _marker(self, recipe, clip):
        """A moving line for the first filter's cutoff in the chain (follows its automation)."""
        for st in recipe.get("chain", []):
            if st.get("fx") in ("lowpass", "highpass", "ladder") and "cutoff" in st:
                cut = st["cutoff"]
                src_dur = float(recipe.get("source", {}).get("dur", clip.dur))
                wet0 = (src_dur + 0.4) if recipe.get("compare") == "dry_then_wet" else 0.0
                arr = rcp.ramp(cut, 400)
                return lambda t: float(arr[int(np.clip((t - wet0) / src_dur, 0, 1) * 399)])
        return None

    def b_live(self, b, budget):
        recipe = self.seg_now.get("demo", {})
        clip = self._clip()
        panels = b.get("panels", ["spectrum"])[:2]
        vertical = ORIENT == "vertical"
        n = len(panels)
        w = STAGE_W * (0.92 if vertical or n == 1 else 0.46)
        h = (STAGE_H * (0.38 if n == 2 else 0.5)) if vertical else STAGE_H * 0.58
        src = recipe.get("source", {})
        freq_hint = rcp.first(src.get("freq", 0) or src.get("carrier", 0) or 0) or None
        mobs, upds = [], []
        for i, kind in enumerate(panels):
            col = PALETTE[i % len(PALETTE)]
            if kind == "scope":
                m, u = live.scope(clip, w, h, col, MUTED, freq_hint, b.get("window_ms"))
            elif kind == "spectrum":
                m, u = live.spectrum(clip, w, h, col, MUTED, self._marker(recipe, clip) if b.get("marker", True) else None)
            elif kind == "spectrogram":
                m, u = live.spectrogram(clip, w, h, col, MUTED)
            elif kind == "waveform":
                m, u = live.waveform(clip, w, h, col, MUTED)
            elif kind == "envelope":
                env = recipe.get("envelope") or {"a": 0.01, "d": 0.1, "s": 0.8, "r": 0.2}
                m, u = live.envelope(env, float(src.get("dur", clip.dur)), w, h, col, MUTED, rcp.adsr_curve)
            elif kind == "chain":
                names = [b.get("source_label") or f"{src.get('wave', src.get('type', 'source'))}"]
                names += [st.get("label") or st.get("fx", "?") for st in recipe.get("chain", [])] + ["out"]
                m, u = live.chain(clip, names, w, h, col, MUTED, PALETTE)
            elif kind == "meter":
                m, u = live.meter(clip, w, h, col, MUTED)
            else:
                raise ValueError(f"unknown live panel {kind!r}")
            if b.get("titles") and i < len(b["titles"]):
                m = Group(m, T(b["titles"][i], 26, col).next_to(m, UP, buff=0.2))
            mobs.append(m)
            upds.append(u)
        g = Group(*mobs).arrange(DOWN if vertical else RIGHT, buff=0.7)
        fit(g, STAGE_W, STAGE_H * 0.92).move_to(UP * STAGE_Y)
        g._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(FadeIn(g), run_time=0.5 * PACE)
        self.current = g
        self.live_update = lambda t: [u(t) for u in upds]

    def b_keep(self, b, budget):
        if self.current is not None:
            self.play(Indicate(self.current, color=ACC, scale_factor=1.04), run_time=self.rt(budget, 0.3))

    def b_statement(self, b, budget):
        g = VGroup(T(b["text"], 46, INK, BOLD))
        if b.get("sub"):
            g.add(T(b["sub"], 30, ACC))
        g.arrange(DOWN, buff=0.4)
        if LAYOUT == "whiteboard":
            g.add_to_back(SurroundingRectangle(g, color=MUTED, buff=0.4, corner_radius=0.2))
        self.swap(fit(g), self.rt(budget, 0.3))

    def b_equation(self, b, budget):
        eq = fit(MathTex(b["tex"], font_size=60, color=INK), STAGE_W * 0.95, STAGE_H * 0.5)
        g = VGroup(eq)
        if b.get("note"):
            g.add(T(b["note"], 28, ACC))
        g.arrange(DOWN, buff=0.5).move_to(UP * STAGE_Y)
        g._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(Write(eq), run_time=self.rt(budget, 0.5))
        if len(g) > 1:
            self.play(FadeIn(g[1], shift=UP * 0.2), run_time=0.5 * PACE)
        self.current = g

    def _axes(self, b, h=None):
        xr = b.get("x", [0, 2 * np.pi])
        f = f_of(b["expr"]) if "expr" in b else None
        if "y" in b:
            yr = b["y"]
        else:
            ys = [f(x) for x in np.linspace(xr[0], xr[1], 200)] if f else [-1, 1]
            lo, hi = min(ys), max(ys)
            pad = (hi - lo) * 0.15 or 1
            yr = [lo - pad, hi + pad]
        ax = Axes(x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 4], y_range=[yr[0], yr[1], (yr[1] - yr[0]) / 4],
                  x_length=STAGE_W * 0.92, y_length=h or STAGE_H * 0.42,
                  axis_config={"color": MUTED, "include_ticks": False})
        return ax, xr

    def b_plot(self, b, budget):
        ax, xr = self._axes(b)
        curve = ax.plot(f_of(b["expr"]), x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 400], color=ACC, stroke_width=5)
        g = VGroup(ax)
        if b.get("label"):
            g.add(T(b["label"], 28, ACC).next_to(ax, UP, buff=0.15).align_to(ax, LEFT))
        for key, edge in (("x_label", DOWN), ("y_label", LEFT)):
            if b.get(key):
                g.add(T(b[key], 22, MUTED).next_to(ax, edge, buff=0.1))
        g.move_to(UP * STAGE_Y)
        g._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(Create(ax), *[FadeIn(m) for m in g[1:]], run_time=0.6 * PACE)
        self.play(Create(curve), run_time=self.rt(budget, 0.55), rate_func=linear)
        g.add(curve)
        self.current = g

    def b_sum_of(self, b, budget):
        terms = b["terms"][:4]
        total = " + ".join(f"({t})" for t in terms)
        n = len(terms) + 1
        row_h = STAGE_H / n * 0.8
        rows = VGroup()
        for i, expr in enumerate([total] + terms):
            ax, xr = self._axes({"expr": expr, "x": b.get("x", [0, 2 * np.pi])}, h=row_h)
            col = INK if i == 0 else color_at(b, i - 1)
            c = ax.plot(f_of(expr), x_range=[xr[0], xr[1], (xr[1] - xr[0]) / 300], color=col, stroke_width=4)
            r = VGroup(ax, c)
            labels = b.get("labels") or []
            if i > 0 and i - 1 < len(labels):
                r.add(T(labels[i - 1], 22, col).next_to(ax, UP, buff=0).align_to(ax, LEFT))
            rows.add(r)
        rows.arrange(DOWN, buff=0.35)
        fit(rows).move_to(UP * STAGE_Y)
        rows._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(FadeIn(rows[0]), run_time=0.6 * PACE)
        each = self.rt(budget, 0.6) / max(1, len(terms))
        for r in rows[1:]:
            self.play(TransformFromCopy(rows[0][1], r[1]), FadeIn(r[0]), *[FadeIn(m) for m in r[2:]], run_time=each)
        self.current = rows

    def b_bars(self, b, budget):
        vals = [float(v) for v in b["values"]][:8]
        labels = [str(l) for l in b["labels"]][:len(vals)]
        top = max(vals) or 1
        w = STAGE_W * 0.8 / len(vals)
        bars = VGroup()
        for i, (v, l) in enumerate(zip(vals, labels)):
            r = Rectangle(width=w * 0.7, height=max(0.05, STAGE_H * 0.5 * v / top),
                          fill_color=color_at(b, i), fill_opacity=0.9, stroke_width=0)
            val = T(f"{v:g}{b.get('unit', '')}", 24, INK)
            lab = T(l, 22, MUTED, width=w * 0.95)
            bars.add(VGroup(r, val, lab))
        for i, g in enumerate(bars):
            g[0].move_to(RIGHT * (i - (len(bars) - 1) / 2) * w, aligned_edge=DOWN).shift(DOWN * STAGE_H * 0.25)
            g[1].next_to(g[0], UP, buff=0.1)
            g[2].next_to(g[0], DOWN, buff=0.15)
        bars.move_to(UP * STAGE_Y)
        bars._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(*[GrowFromEdge(g[0], DOWN) for g in bars], *[FadeIn(g[2]) for g in bars], run_time=self.rt(budget, 0.4))
        self.play(*[FadeIn(g[1], shift=UP * 0.1) for g in bars], run_time=0.4 * PACE)
        self.current = bars

    def b_compare(self, b, budget):
        cols = VGroup()
        width = STAGE_W * (0.46 if ORIENT == "horizontal" or LAYOUT == "split" else 0.95)
        for side, col in ((b["left"], PALETTE[0]), (b["right"], PALETTE[1])):
            card = VGroup(T(side.get("title", ""), 34, col, BOLD, width=width * 0.9),
                          T(side.get("text", ""), 26, INK, width=width * 0.9)).arrange(DOWN, buff=0.3)
            box = SurroundingRectangle(card, color=col, buff=0.3, corner_radius=0.2)
            cols.add(VGroup(box, card))
        if ORIENT == "horizontal" or LAYOUT == "split":
            cols.arrange(RIGHT, buff=0.4)
        else:
            cols.arrange(DOWN, buff=0.5)
        fit(cols).move_to(UP * STAGE_Y)
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(FadeIn(cols[0], shift=RIGHT * 0.3), run_time=self.rt(budget, 0.2))
        self.play(FadeIn(cols[1], shift=LEFT * 0.3), run_time=self.rt(budget, 0.2))
        self.current = cols

    def b_steps(self, b, budget):
        items = b["items"][:5]
        rows = VGroup()
        for i, it in enumerate(items):
            dot = Circle(radius=0.28, color=PALETTE[i % len(PALETTE)], fill_opacity=1).add(
                Text(str(i + 1), font_size=26, color=BG, weight=BOLD))
            rows.add(VGroup(dot, T(it, 32, INK, width=STAGE_W - 1.2)).arrange(RIGHT, buff=0.35))
        rows.arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to(UP * STAGE_Y)
        fit(rows)
        rows._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        each = self.rt(budget, 0.75) / len(rows)
        for r in rows:
            self.play(FadeIn(r, shift=RIGHT * 0.3), run_time=max(0.3, each))
        self.current = rows

    def b_number(self, b, budget):
        target = float(b["value"])
        dec = 0 if target == int(target) else 1
        tracker = ValueTracker(0)
        num = always_redraw(lambda: DecimalNumber(tracker.get_value(), num_decimal_places=dec, font_size=120,
                                                  color=ACC, group_with_commas=True).move_to(UP * (STAGE_Y + 0.6)))
        extras = VGroup()
        if b.get("unit"):
            extras.add(T(b["unit"], 40, INK))
        if b.get("label"):
            extras.add(T(b["label"], 30, MUTED))
        extras.arrange(DOWN, buff=0.25).move_to(UP * (STAGE_Y - 1.0))
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.add(num)
        self.play(tracker.animate.set_value(target), FadeIn(extras), run_time=self.rt(budget, 0.5), rate_func=smooth)
        num.clear_updaters()
        self.current = VGroup(num, extras)

    def b_timeline(self, b, budget):
        ev = b["events"][:6]
        n = len(ev)
        vertical = ORIENT == "vertical"
        length = STAGE_H * 0.85 if vertical else STAGE_W * 0.9
        line = Line(UP * length / 2, DOWN * length / 2, color=MUTED) if vertical else \
            Line(LEFT * length / 2, RIGHT * length / 2, color=MUTED)
        marks = VGroup()
        for i, e in enumerate(ev):
            frac = (i + 0.5) / n
            p = line.point_from_proportion(frac)
            d = Dot(p, color=PALETTE[i % len(PALETTE)], radius=0.11)
            at = T(e.get("at", ""), 26, PALETTE[i % len(PALETTE)], BOLD, width=2.2)
            lab = T(e.get("label", ""), 24, INK, width=STAGE_W * 0.55 if vertical else STAGE_W / n * 0.9)
            if vertical:
                at.next_to(d, LEFT, buff=0.25)
                lab.next_to(d, RIGHT, buff=0.25)
            else:
                at.next_to(d, UP, buff=0.2)
                lab.next_to(d, DOWN, buff=0.2)
            marks.add(VGroup(d, at, lab))
        g = VGroup(line, marks).move_to(UP * STAGE_Y)
        fit(g)
        g._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(Create(line), run_time=0.5 * PACE)
        each = self.rt(budget, 0.7) / n
        for m in marks:
            self.play(FadeIn(m, scale=0.9), run_time=max(0.3, each))
        self.current = g


    # ---------------------------------------------------------------- M3: keyboard, diagram, free-form
    def b_keyboard(self, b, budget):
        """Piano keys with notes lit: intervals, chords, scales. notes: ["C4","E4","G4"]; range optional."""
        notes = [rcp.note_to_midi(n) if isinstance(n, str) else int(n) for n in b.get("notes", [])]
        lo, hi = [rcp.note_to_midi(n) for n in b["range"]] if b.get("range") else \
                 (12 * (min(notes) // 12) if notes else 60, 12 * (max(notes) // 12) + 11 if notes else 71)
        whites = [m for m in range(lo, hi + 1) if m % 12 in (0, 2, 4, 5, 7, 9, 11)]
        ww = min(0.95, STAGE_W * 0.92 / max(7, len(whites)))
        keys, lit, labels = VGroup(), VGroup(), VGroup()
        pos = {}
        for i, m in enumerate(whites):
            k = Rectangle(width=ww, height=ww * 4.6, stroke_color=BG, stroke_width=2, fill_color=INK, fill_opacity=1)
            k.move_to(RIGHT * (i * ww))
            keys.add(k)
            pos[m] = k
        for m in range(lo, hi + 1):
            if m % 12 in (1, 3, 6, 8, 10) and m - 1 in pos:
                k = Rectangle(width=ww * 0.6, height=ww * 2.9, stroke_width=0, fill_color="#1C2638", fill_opacity=1)
                k.move_to(pos[m - 1].get_top() + RIGHT * ww / 2 + DOWN * ww * 1.45).set_z_index(2)
                keys.add(k)
                pos[m] = k
        names = b.get("labels") or [None] * len(notes)
        for j, m in enumerate(notes):
            if m not in pos:
                continue
            k = pos[m]
            col = color_at(b, j)
            mark = Circle(radius=ww * 0.22, color=col, fill_opacity=1, stroke_width=0)
            mark.move_to(k.get_bottom() + UP * ww * (0.55 if m % 12 in (0, 2, 4, 5, 7, 9, 11) else 0.5)).set_z_index(3)
            lit.add(mark)
            txt = names[j] if j < len(names) and names[j] else rcp.midi_to_name(m)
            labels.add(Text(str(txt), font_size=24, color=col, weight=BOLD).next_to(k, DOWN, buff=0.2))
        group = VGroup(keys, lit, labels)
        if b.get("label"):
            group.add(T(b["label"], 30, MUTED).next_to(keys, UP, buff=0.45))
        group = fit(group).move_to(UP * STAGE_Y)
        group._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        self.play(FadeIn(keys, shift=UP * 0.2), run_time=0.5 * PACE)
        each = self.rt(budget, 0.5) / max(1, len(lit))
        for mk, lb in zip(lit, labels):
            self.play(GrowFromCenter(mk), FadeIn(lb, shift=UP * 0.15), run_time=max(0.25, each))
        if len(group) > 3:
            self.play(FadeIn(group[3]), run_time=0.3 * PACE)
        self.current = group

    def b_diagram(self, b, budget):
        """Boxes joined by arrows, revealed in order: signal chains, processes. nodes: ["Mic","EQ","Compressor"]."""
        nodes = [str(n) for n in b["nodes"][:6]]
        longest = max(len(n) for n in nodes)
        flow = b.get("direction") or ("down" if ORIENT == "vertical" and (len(nodes) > 3 or longest > 7) else
                                      "down" if len(nodes) * max(longest, 6) > 60 else "right")
        hi = b.get("highlight")
        box_w = STAGE_W * (0.8 if flow == "down" else min(0.3, 0.95 / len(nodes)))
        boxes = VGroup()
        for i, n in enumerate(nodes):
            col = ACC if (hi is not None and i == hi) else INK
            t = T(n, 30 if flow == "down" else 26, col, BOLD, width=box_w - 0.4)
            r = RoundedRectangle(corner_radius=0.18, width=box_w, height=max(1.0, t.height + 0.55),
                                 stroke_color=col, stroke_width=4, fill_color="#1C2638", fill_opacity=1)
            boxes.add(VGroup(r, t.move_to(r)))
        boxes.arrange(DOWN if flow == "down" else RIGHT, buff=0.75)
        arrows = VGroup(*[Arrow(boxes[i].get_bottom() if flow == "down" else boxes[i].get_right(),
                                boxes[i + 1].get_top() if flow == "down" else boxes[i + 1].get_left(),
                                buff=0.08, color=MUTED, stroke_width=5, max_tip_length_to_length_ratio=0.35)
                          for i in range(len(boxes) - 1)])
        group = fit(VGroup(boxes, arrows)).move_to(UP * STAGE_Y)
        group._placed = True
        if self.current is not None:
            self.play(FadeOut(self.current), run_time=0.4 * PACE)
        each = self.rt(budget, 0.7) / max(1, len(boxes))
        for i, bx in enumerate(boxes):
            anims = [FadeIn(bx, scale=0.95)]
            if i > 0:
                anims.insert(0, GrowArrow(arrows[i - 1]))
            self.play(*anims, run_time=max(0.3, each))
        self.current = group

    def b_manim(self, b, budget):
        import freeform
        m = fit(freeform.build(b["code"], globals()))
        self.swap(m.move_to(UP * STAGE_Y), self.rt(budget, 0.3))

NAMED = {"blue": "#6AA9FF", "red": "#FF6B6B", "green": "#4FD1A5", "yellow": "#FFD23F", "amber": "#FF9F1C",
         "orange": "#FF9F1C", "purple": "#B497FF", "white": INK, "grey": MUTED, "gray": MUTED}


def color_at(b, i):
    """Beat colour i: an explicit `colors` entry (name or #hex) wins, else the lesson palette."""
    cols = b.get("colors") or []
    if i < len(cols):
        c = str(cols[i])
        return c if c.startswith("#") else NAMED.get(c.lower(), PALETTE[i % len(PALETTE)])
    return PALETTE[i % len(PALETTE)]


def title_text_fallback(seg):
    return seg.get("narration", "")[:60]
