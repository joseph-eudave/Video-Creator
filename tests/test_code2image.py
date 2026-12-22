"""Code2Image illustrations: jobs for an agent, stored drawings with a licence, used by the build."""
import json
import struct
import zlib

import pytest

from core import build, config
from engines import code2image
from visuals import styles


def png(path, w=1080, h=1080):
    raw = b"".join(b"\x00" + b"\x10\x17\x26" * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


SCRIPT = {"segments": [{"id": "s01", "visual": {"type": "illustration", "prompt": "a speaker cone pushing air"}},
                       {"id": "s02", "visual": {"type": "plot", "expr": "sin(x)"}},
                       {"id": "s03", "visual": {"type": "illustration", "prompt": "a speaker cone  pushing air"}}]}


def test_jobs_then_add_then_found(tmp_path):
    lib = tmp_path / "library"
    jobs = code2image.write_jobs({}, lib, [SCRIPT, SCRIPT], tmp_path / "jobs")
    assert len(jobs) == 1                                      # same prompt (spaces cleaned), once
    assert "no words" in (tmp_path / "jobs" / "JOBS.md").read_text(encoding="utf-8")
    got = code2image.add({}, lib, jobs[0]["prompt"], png(tmp_path / "d.png"), source=tmp_path / "jobs")
    rec = json.loads((lib / "images" / "code2image" / f"{jobs[0]['key']}.png.licence.json").read_text())
    assert rec["ai_generated"] is False and rec["commercial_ok"] and rec["tool_licence"] == "Apache-2.0"
    assert code2image.find({}, lib, "a speaker cone pushing air")["path"] == got["path"]
    assert code2image.jobs({}, lib, SCRIPT) == []
    assert code2image.find({}, lib, "another prompt") is None


def test_add_refuses_what_is_not_a_full_size_png(tmp_path):
    with pytest.raises(ValueError):
        code2image.add({}, tmp_path, "x", png(tmp_path / "small.png", 200, 200))
    (tmp_path / "f.png").write_bytes(b"GIF89a....")
    with pytest.raises(ValueError):
        code2image.add({}, tmp_path, "x", tmp_path / "f.png")


def test_changed_house_style_never_reuses_a_drawing(tmp_path):
    code2image.add({}, tmp_path, "a wave", png(tmp_path / "d.png"))
    cfg = {"engines": {"images": {"code2image": {"style": "pastel"}}}}
    assert code2image.find(cfg, tmp_path, "a wave") is None


def test_build_sees_drawings_per_segment(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    d = tmp_path / "topics" / "t" / "lessons" / "01"
    d.mkdir(parents=True)
    (d / "script.en.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    L = build.Lesson("01", d, {})
    ctx = build.Ctx({}, tmp_path / "topics" / "t", {}, ["en"])
    assert build._drawings(ctx, L, "en") == {}
    code2image.add({}, tmp_path / "library", "a speaker cone pushing air", png(tmp_path / "d.png"))
    got = build._drawings(ctx, L, "en")
    assert set(got) == {"s01", "s03"}
    off = build.Ctx({"engines": {"images": {"source": "comfyui"}}}, tmp_path / "topics" / "t", {}, ["en"])
    assert build._drawings(off, L, "en") == {}


def test_2d_style_offers_the_illustration_beat():
    s = styles.resolve({}, "2d")
    assert "illustration" in s["allowed"]
    assert "Code2Image" in styles.prompt_block(s)


def test_gui_saves_the_picture_source(tmp_path, monkeypatch):
    from gui import server
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps({"languages": ["en"]}), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    assert server.save_settings({"image_source": "code2image"})["image_source"] == "code2image"
    assert json.loads((tmp_path / "config" / "pipeline.local.json").read_text())["engines"]["images"]["source"] == "code2image"
    with pytest.raises(ValueError):
        server.save_settings({"image_source": "midjourney"})
