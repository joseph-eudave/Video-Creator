"""Fourier transform in ~28 s, vertical 1080x1920.

Segment timing comes from the script, so the picture and the voice share one clock.
Built by pipeline/vc.py (sets VC_LANG, VC_SCRIPT, VC_TIMING).
By hand: VC_LANG=es manim -qh --fps 30 scene.py Fourier  (reads script.es.json, durations from the script)
"""
import json
import os
import textwrap
from pathlib import Path

import numpy as np
from manim import *

HERE = Path(__file__).parent
LANG = os.environ.get("VC_LANG", "en")
SCRIPT = json.loads(Path(os.environ.get("VC_SCRIPT", HERE / f"script.{LANG}.json")).read_text(encoding="utf-8-sig"))
TIMING = json.loads(Path(os.environ["VC_TIMING"]).read_text(encoding="utf-8")) if os.environ.get("VC_TIMING") else None
UI = SCRIPT.get("ui", {"title": "The Fourier transform", "time": "time", "frequency": "frequency (Hz)"})
SEGS = ({s["id"]: s["fit_s"] for s in TIMING["segments"]} if TIMING
        else {s["id"]: s.get("fit_s", s["duration_s"]) for s in SCRIPT["segments"]})
LINES = {s["id"]: s["narration"] for s in SCRIPT["segments"]}
CAPTIONS = True  # burned captions for vertical; set False for a clean master
CAP_Y = -3.7     # ~76% down the frame: above the Shorts UI band

config.pixel_width, config.pixel_height = 1080, 1920
config.frame_width = 8.0
config.frame_height = 8.0 * 1920 / 1080
config.background_color = "#0f1117"

# signal: f(t) = 1.0 sin(2π·1t) + 0.5 sin(2π·3t) + 0.3 sin(2π·5t), t in [0, 2]
PARTS = [(1, 1.0, "#f5c542"), (3, 0.5, "#4fd1a5"), (5, 0.3, "#ff6b8b")]
SIGNAL = "#6aa9ff"
T_MAX = 2.0


def f(t):
    return sum(a * np.sin(2 * PI * k * t) for k, a, _ in PARTS)


class Fourier(Scene):
    def seg(self, sid):
        """Context: everything inside segment `sid` is padded to its exact duration."""
        scene = self

        class _Seg:
            def __enter__(self):
                self.t0 = scene.renderer.time
                self.cap = scene.caption(LINES[sid]) if CAPTIONS else None
                if self.cap:
                    scene.add(self.cap)
                return self

            def __exit__(self, *exc):
                used = scene.renderer.time - self.t0
                left = SEGS[sid] - used
                if left < -1e-3:
                    raise RuntimeError(f"{sid} overran by {-left:.2f}s")
                if left > 1e-3:
                    scene.wait(left)
                if self.cap:
                    scene.remove(self.cap)

        return _Seg()

    def caption(self, text):
        lines = textwrap.wrap(text, 30)
        t = VGroup(*[Text(l, font_size=30, color=WHITE) for l in lines]).arrange(DOWN, buff=0.12)
        bg = BackgroundRectangle(t, color=BLACK, fill_opacity=0.55, buff=0.18, corner_radius=0.1)
        return VGroup(bg, t).move_to(UP * CAP_Y).set_z_index(10)

    def construct(self):
        title = Text(UI["title"], font_size=40, weight=BOLD)
        if title.width > 7.2:                       # longer titles (e.g. Spanish) shrink to the frame
            title.scale_to_fit_width(7.2)
        title.to_edge(UP, buff=0.9)

        # ---- s01: the messy signal --------------------------------------------------
        top = Axes(x_range=[0, T_MAX, 0.5], y_range=[-2, 2, 1], x_length=6.8, y_length=2.3,
                   axis_config={"color": GRAY_C, "include_ticks": False}).move_to(UP * 3.75)
        t_lab = Text(UI["time"], font_size=22, color=GRAY_B).next_to(top, DOWN, buff=0.05).align_to(top, RIGHT)
        sig = top.plot(f, x_range=[0, T_MAX, 0.002], color=SIGNAL, stroke_width=4)
        f_lab = MathTex("f(t)", color=SIGNAL, font_size=40).next_to(top, UP, buff=0.05).align_to(top, LEFT).shift(RIGHT * 0.3)

        with self.seg("s01"):
            self.play(FadeIn(title, shift=DOWN * 0.2), run_time=0.8)
            self.play(Create(top), FadeIn(t_lab), run_time=0.7)
            self.play(Create(sig), FadeIn(f_lab), run_time=2.8, rate_func=linear)

        # ---- s02: three sines inside it ---------------------------------------------
        rows, waves, labels = VGroup(), [], VGroup()
        for i, (k, a, col) in enumerate(PARTS):
            ax = Axes(x_range=[0, T_MAX, 0.5], y_range=[-1.1, 1.1, 1], x_length=6.8, y_length=1.0,
                      axis_config={"color": GRAY_D, "include_ticks": False}).move_to(UP * (1.35 - 1.4 * i))
            w = ax.plot(lambda t, k=k, a=a: a * np.sin(2 * PI * k * t), x_range=[0, T_MAX, 0.002],
                        color=col, stroke_width=4)
            lab = Text(f"{k} Hz", font_size=24, color=col).next_to(ax, UP, buff=0.0).align_to(ax, LEFT).shift(RIGHT * 0.3)
            rows.add(ax); waves.append(w); labels.add(lab)
        plus = VGroup(*[MathTex("+", color=GRAY_B, font_size=36).move_to((rows[i].get_bottom() + rows[i + 1].get_top()) / 2)
                        for i in range(2)])

        with self.seg("s02"):
            self.wait(0.4)
            for i in range(3):
                self.play(FadeIn(rows[i]), TransformFromCopy(sig, waves[i]), FadeIn(labels[i]),
                          *( [FadeIn(plus[i - 1])] if i else [] ), run_time=1.4)
                self.wait(0.35)

        # ---- s03: collapse into spikes on a frequency axis ---------------------------
        freq = Axes(x_range=[0, 6, 1], y_range=[0, 1.2, 0.5], x_length=6.6, y_length=2.6,
                    axis_config={"color": GRAY_C}, x_axis_config={"numbers_to_include": [1, 3, 5],
                                                                  "font_size": 26}).move_to(DOWN * 0.3)
        fr_lab = Text(UI["frequency"], font_size=22, color=GRAY_B).next_to(freq.x_axis, DOWN, buff=0.4)
        spikes = VGroup(*[Line(freq.c2p(k, 0), freq.c2p(k, a), color=col, stroke_width=14) for k, a, col in PARTS])
        dots = VGroup(*[Dot(freq.c2p(k, a), color=col, radius=0.09) for k, a, col in PARTS])
        eq = MathTex(r"F(\xi)=\int f(t)\,e^{-2\pi i \xi t}\,dt", font_size=44).move_to(UP * 1.75)

        with self.seg("s03"):
            self.play(FadeOut(rows), FadeOut(plus),
                      *[ReplacementTransform(waves[i], spikes[i]) for i in range(3)],
                      *[labels[i].animate.scale(0.9).next_to(freq.c2p(PARTS[i][0], PARTS[i][1]), UP, buff=0.2)
                        for i in range(3)],
                      Create(freq), FadeIn(fr_lab), run_time=2.2)
            self.play(FadeIn(dots, scale=0.5), run_time=0.4)
            self.play(Write(eq), run_time=1.8)

        # ---- s04: read the spikes -----------------------------------------------------
        amps = VGroup(*[Text(f"×{a:.1f}", font_size=24, color=col).next_to(dots[i], RIGHT, buff=0.12)
                        for i, (k, a, col) in enumerate(PARTS)])
        with self.seg("s04"):
            for i in range(3):
                self.play(Indicate(spikes[i], color=PARTS[i][2], scale_factor=1.08),
                          FadeIn(amps[i], shift=UP * 0.15), run_time=0.8)
            box = SurroundingRectangle(VGroup(freq, fr_lab, labels, amps), color=GRAY_B, buff=0.15, corner_radius=0.15)
            self.play(Create(box), run_time=0.8)
