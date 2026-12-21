"""The lesson's own scene: the Blender air world (air_blender.py) under the house title, plus the pressure graph.

Phase 9 by hand (plan/roadmap-v3.md). The world is rendered first, per language, into
build/<lang>/air-frames/f_0001.png.. from the same timing.json the visuals stage passes here (VC_TIMING), so each
shot lines up with its segments. This scene plays those frames full screen and reuses the generic lesson scene for
the title (and captions where a profile burns them). In the shots whose plan says "graph" it draws the
pressure-against-time graph from air-frames/wave.json: the pressure the microphone feels in the Blender world,
frame by frame, so the line and the particles show the same wave (continuity.json, "graph").

Render the world first (from the repo root):
  tools\\.venv\\Scripts\\python.exe topics\\sound-is-a-wave\\lessons\\01-sound-is-a-pressure-wave\\render_air.py --lang en
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "pipeline" / "visuals"))
import lesson_scene as ls  # noqa: E402
from manim import (DOWN, LEFT, RIGHT, UP, DashedLine, Dot, ImageMobject, Line, RoundedRectangle,  # noqa: E402
                   VGroup, VMobject, config)

LANG = ls.SCRIPT.get("language", os.environ.get("VC_LANG", "en"))
TIMING_FILE = Path(os.environ["VC_TIMING"]) if os.environ.get("VC_TIMING") else None
FRAMES = (TIMING_FILE.parent / "air-frames") if TIMING_FILE else HERE / "build" / LANG / "air-frames"
BIBLE = json.loads((HERE.parents[1] / "continuity.json").read_text(encoding="utf-8"))
PLAN = json.loads((HERE / "shotplan.json").read_text(encoding="utf-8"))
PAL = BIBLE["palette"]

# the graph panel: upper half of the 16:9 frame, under the title (the graph shots keep the air column low)
PANEL_C, PANEL_W, PANEL_H = (-2.5, 1.45), 7.8, 2.55
WINDOW_S = 6.0                 # seconds of pressure history across the time axis
P_SCALE = 0.62                 # graph units per unit of pressure (1.0 = the normal wave; louder shots go to 1.6)


def graph_span() -> tuple[float, float] | None:
    """Start and end (s) of the shots whose plan shows the graph."""
    if not ls.TIMING:
        return None
    seg = {s["id"]: s for s in ls.TIMING["segments"]}
    order = [s["id"] for s in ls.TIMING["segments"]]
    spans = []
    for sh in PLAN["shots"]:
        if not sh.get("show", {}).get("graph"):
            continue
        a, b = sh["segments"]
        nb = order.index(b) + 1
        end = seg[order[nb]]["start_s"] if nb < len(order) else ls.TIMING.get("total_s", 0)
        spans.append((seg[a]["start_s"], end))
    return (min(s[0] for s in spans), max(s[1] for s in spans)) if spans else None


class AirScene(ls.Lesson):
    def construct(self):
        files = sorted(FRAMES.glob("f_*.png"))
        if not files:
            raise FileNotFoundError(f"no air frames in {FRAMES}: run render_air.py for this language first")
        fps = config.frame_rate
        cache: dict[int, np.ndarray] = {}

        def frame(i):
            i = max(0, min(i, len(files) - 1))
            if i not in cache:
                cache.clear()
                cache[i] = np.array(Image.open(files[i]).convert("RGBA"))
            return cache[i]

        bg = ImageMobject(frame(0))
        bg.height = config.frame_height
        if bg.width < config.frame_width:
            bg.width = config.frame_width
        bg.set_z_index(-100)
        bg.t, bg.shown = 0.0, 0

        def follow(m, dt):
            m.t += dt
            i = int(round(m.t * fps))
            if i != m.shown:
                m.pixel_array = frame(i)
                m.shown = i
        bg.add_updater(follow)
        self.add(bg)
        span = graph_span()
        wave = FRAMES / "wave.json"
        if span and wave.exists():
            self.add(self.pressure_graph(json.loads(wave.read_text(encoding="utf-8")), span, fps))
        super().construct()

    def pressure_graph(self, wave: dict, span: tuple[float, float], fps: int):
        """Pressure against time at the microphone, drawn live: the newest value at the right edge."""
        p = [f["p_mic"] for f in wave["frames"]]
        ax_lab = BIBLE["graph"]["axes"][LANG if LANG in BIBLE["graph"]["axes"] else "en"]
        base_lab = BIBLE["graph"]["baseline"][LANG if LANG in BIBLE["graph"]["baseline"] else "en"]
        cx, cy = PANEL_C
        plate = RoundedRectangle(width=PANEL_W, height=PANEL_H, corner_radius=0.12, stroke_width=1.5,
                                 stroke_color=PAL["air"], stroke_opacity=0.5, fill_color=PAL["label_plate"],
                                 fill_opacity=0.86).move_to([cx, cy, 0])
        x0, x1 = cx - PANEL_W / 2 + 0.75, cx + PANEL_W / 2 - 0.35
        y_mid = cy - 0.12
        y_axis = Line([x0, cy - PANEL_H / 2 + 0.25, 0], [x0, cy + PANEL_H / 2 - 0.2, 0], color=PAL["label_text"], stroke_width=3)
        x_axis = Line([x0, cy - PANEL_H / 2 + 0.25, 0], [x1, cy - PANEL_H / 2 + 0.25, 0], color=PAL["label_text"], stroke_width=3)
        y_t = ls.T(ax_lab[0], 22, PAL["label_text"], ls.BOLD).rotate(np.pi / 2).next_to(y_axis, LEFT, buff=0.12)
        x_t = ls.T(ax_lab[1], 22, PAL["label_text"], ls.BOLD).next_to(x_axis, DOWN, buff=0.08).align_to(x_axis, RIGHT)
        base = DashedLine([x0, y_mid, 0], [x1, y_mid, 0], color=PAL["air"], stroke_width=2, dash_length=0.12)
        base_t = ls.T(base_lab, 18, PAL["air"]).next_to(base, UP, buff=0.05).align_to(base, LEFT).shift(RIGHT * 0.15)
        curve = VMobject(stroke_width=5, stroke_color=PAL["label_text"])
        dot = Dot(radius=0.09, color=PAL["compression"])
        g = VGroup(plate, y_axis, x_axis, y_t, x_t, base, base_t, curve, dot)
        g.set_z_index(50)
        g.t = 0.0
        t_on, t_off = span

        def draw(m, dt):
            m.t += dt
            on = t_on <= m.t < t_off
            m.set_opacity(1.0 if on else 0.0)
            plate.set_fill(opacity=0.86 if on else 0.0)
            if not on:
                return
            now = int(round(m.t * fps))
            first = max(int(round(t_on * fps)), now - int(WINDOW_S * fps))
            pts = []
            for i in range(first, now + 1):
                v = p[min(max(i, 0), len(p) - 1)]
                x = x1 - (now - i) / (WINDOW_S * fps) * (x1 - x0)
                pts.append([x, y_mid + v * P_SCALE, 0])
            if len(pts) < 2:
                pts = [pts[0], pts[0]]
            curve.set_points_smoothly(pts) if len(pts) > 3 else curve.set_points_as_corners(pts)
            curve.set_stroke(PAL["label_text"], 5, 1.0)
            v = p[min(max(now, 0), len(p) - 1)]
            dot.move_to(pts[-1]).set_color(PAL["compression"] if v >= 0 else PAL["rarefaction"])
        g.add_updater(draw)
        draw(g, 0.0)
        return g

    def beat(self, b, budget):
        """The world is the picture: the script's beat is drawn by Blender, not by Manim."""
        return None
