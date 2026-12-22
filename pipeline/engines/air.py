"""How the particles of an "air" item move (blender_scene.py draws them): a plane sound wave in a box of air.

Each particle swings about its resting place and never travels with the wave; where neighbours come closer the
pressure is up, where they part it is down. u(d, t) = A * g(t - d / c), pressure = -du/dd. Numpy only, no bpy, so the
physics is tested without Blender. The amplitude is exaggerated to be seen; the shape is the real one.
"""

from __future__ import annotations

import numpy as np

WAVES = ("none", "play", "push", "pull")
FREQ = 0.55                                 # swings per second on screen: slow enough to follow one particle
SQUEEZE = {"play": 0.6, "push": 0.55, "pull": 0.75}    # peak |du/dd|; 1 would make particles meet


class Wave:
    def __init__(self, mode: str, width: float, seconds: float, start: float = 0.0):
        """width: length of the box; start: second the speaker starts (0 with "play": the wave is already there)."""
        self.mode, self.width = mode if mode in WAVES else "none", float(width)
        self.t0 = start
        if self.mode == "play":
            self.length = 0.4 * self.width
            self.c = self.length * FREQ
            self.amp = SQUEEZE["play"] * self.length / (2 * np.pi)
            if start <= 0:
                self.t0 = -self.width / self.c - 1 / FREQ
        else:                                # one pulse that crosses the whole box in the time that is left
            self.length = 0.24 * self.width
            self.c = (self.width + self.length) / max(1.0, (seconds - start) * 0.95)
            self.amp = SQUEEZE.get(self.mode, 0.0) * self.length / 1.5

    def drive(self, tau):
        """The cone's own movement, -1..1, tau seconds after it starts."""
        tau = np.maximum(np.asarray(tau, float), 0.0)
        if self.mode == "play":
            return np.sin(2 * np.pi * FREQ * tau) * np.minimum(1.0, tau * FREQ)
        if self.mode in ("push", "pull"):
            s = np.minimum(1.0, tau * self.c / self.length)
            return s * s * (3 - 2 * s) * (1 if self.mode == "push" else -1)
        return tau * 0.0

    def shift(self, d, t: float):
        """How far a particle resting at distance d from the speaker is from its place at second t."""
        return self.amp * self.drive(t - self.t0 - np.asarray(d, float) / self.c)

    def pressure(self, d, t: float):
        """-1..1: under 0 the air is thinner than at rest."""
        h = self.length * 1e-3
        slope = (self.shift(np.asarray(d, float) - h, t) - self.shift(np.asarray(d, float) + h, t)) / (2 * h)
        return np.clip(slope / (SQUEEZE.get(self.mode) or 1.0), -1.0, 1.0)

    def pulse_at(self, t: float) -> float | None:
        """Distance of the middle of a push/pull pulse; None before it leaves and after it is out of the box."""
        if self.mode not in ("push", "pull"):
            return None
        d = (t - self.t0) * self.c - self.length / 2
        return d if 0 <= d <= self.width else None


def places(n: int) -> np.ndarray:
    """n resting places in a unit box, spread evenly (R3 sequence) and shaken so no rows show: bunching means pressure."""
    g = 1.2207440846057596
    shake = np.random.default_rng(1).uniform(-0.45, 0.45, (n, 3)) * n ** (-1 / 3)
    return (0.5 + np.arange(1, n + 1)[:, None] * np.array([1 / g, 1 / g ** 2, 1 / g ** 3]) + shake) % 1.0
