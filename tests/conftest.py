"""Tests run from the repo root with plain Python + pytest + numpy (no GPU, Manim, FFmpeg or Claude login)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "pipeline" / "visuals"):
    sys.path.insert(0, str(p))


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_real_metrics(monkeypatch):
    """Tests never append to data/metrics.jsonl: it feeds the GUI's time estimates and the weekly report."""
    from brain import llm
    from core import build
    monkeypatch.setattr(llm, "_usage_metric", lambda **f: None)
    monkeypatch.setattr(build, "_metric", lambda kind, **f: None)


@pytest.fixture(autouse=True)
def _no_real_sound_library(monkeypatch):
    """The sound library is this test's library/sfx (whatever sfxlib.LIB points at), never the folder this PC's
    pipeline.local.json names: a test must not index or import the owner's real packs."""
    from sound import sfximport, sfxlib
    monkeypatch.setattr(sfximport, "library_root", lambda cfg=None: sfxlib.LIB / "sfx")
