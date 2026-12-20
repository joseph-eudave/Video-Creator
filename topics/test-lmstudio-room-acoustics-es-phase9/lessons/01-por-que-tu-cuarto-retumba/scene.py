"""The lesson's own scene: the Blender studio room (room_blender.py) under the house captions and title.

The room is rendered first, per language, into build/<lang>/room-frames/f_0001.png.. from the same timing.json
the visuals stage passes here (VC_TIMING), so each act of the room lines up with its segment. This scene plays
those frames as the full-screen background and reuses the generic lesson scene for everything on top of it
(title, source line, word-by-word captions), so the look matches the other lessons.

Render the room first (from the repo root):
  tools\\.venv\\Scripts\\python.exe topics\\test-lmstudio-room-acoustics-es-phase9\\lessons\\01-por-que-tu-cuarto-retumba\\render_room.py --lang es
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "pipeline" / "visuals"))
import lesson_scene as ls  # noqa: E402
from manim import ImageMobject, config  # noqa: E402

TIMING_FILE = Path(os.environ["VC_TIMING"]) if os.environ.get("VC_TIMING") else None
FRAMES = (TIMING_FILE.parent / "room-frames") if TIMING_FILE else HERE / "build" / os.environ.get("VC_LANG", "es") / "room-frames"


class RoomScene(ls.Lesson):
    def construct(self):
        files = sorted(FRAMES.glob("f_*.png"))
        if not files:
            raise FileNotFoundError(f"no room frames in {FRAMES}: run render_room.py for this language first")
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
        super().construct()

    def beat(self, b, budget):
        """The room is the picture: the script's beat is drawn by Blender, not by Manim."""
        return None
