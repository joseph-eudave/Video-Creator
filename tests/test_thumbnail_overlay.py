"""The cover-frame thumbnail overlay keeps every word of the title (2026-12-19: "La rigidez vence a la densidad"
came out as "LA RIGIDEZ / VENCE A LA")."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from visuals import thumbnail  # noqa: E402


def _drawn(tmp_path, monkeypatch, text):
    base = tmp_path / "cover.png"
    Image.new("RGB", (1080, 1920), (40, 40, 40)).save(base)
    seen = []
    orig = ImageDraw.ImageDraw.text

    def spy(self, xy, s, *a, **k):
        seen.append(s)
        return orig(self, xy, s, *a, **k)
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", spy)
    out = thumbnail.compose(base, tmp_path / "thumb_1.png", text)
    assert out.is_file()
    return list(dict.fromkeys(seen))           # each line is drawn twice (shadow, then ink)


def test_a_long_title_keeps_every_word_in_two_lines(tmp_path, monkeypatch):
    lines = _drawn(tmp_path, monkeypatch, "La rigidez vence a la densidad")
    assert len(lines) <= 2
    assert " ".join(lines) == "LA RIGIDEZ VENCE A LA DENSIDAD"


def test_a_short_title_wraps_as_before(tmp_path, monkeypatch):
    assert _drawn(tmp_path, monkeypatch, "Twice as Loud?") == ["TWICE AS LOUD?"]
