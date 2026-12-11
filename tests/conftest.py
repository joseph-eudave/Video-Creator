"""Tests run from the repo root with plain Python + pytest + numpy (no GPU, Manim, FFmpeg or Claude login)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "pipeline" / "visuals"):
    sys.path.insert(0, str(p))
