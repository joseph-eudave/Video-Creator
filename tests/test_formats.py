import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core import build, compile as comp

FF = shutil.which("ffmpeg")
needs_ffmpeg = pytest.mark.skipif(not FF, reason="ffmpeg not installed")


def ctx(profiles, table=None, orientation=None, topic_extra=None):
    cfg = {"formats": {"orientation": orientation or ["vertical"], "platform_profiles": {
        "shorts": {"orientation": "vertical"}, "tiktok": {"orientation": "vertical"},
        "youtube_long": {"orientation": "horizontal"}}},
        "audio": {"loudness_lufs": table or {"shorts": -14}}}
    return build.Ctx(cfg, Path("."), {"profiles": profiles, **(topic_extra or {})}, ["en"])


def test_loudness_target_follows_the_platforms():
    assert build._lufs(ctx(["shorts"])) == -14
    assert build._lufs(ctx(["shorts", "tiktok"], {"shorts": -14, "tiktok": -16})) == -16
    assert build._lufs(ctx(["tiktok"], {"default": -15})) == -15


def test_horizontal_copy_only_when_something_asks_for_it():
    assert not build._wants_horizontal(ctx(["shorts"]))
    assert build._wants_horizontal(ctx(["shorts", "youtube_long"]))
    assert build._wants_horizontal(ctx(["shorts"], orientation=["vertical", "horizontal"]))
    assert build._wants_horizontal(ctx(["shorts"], topic_extra={"long_form": True}))


def test_landscape_stage_is_a_no_op_when_not_wanted(tmp_path):
    L = build.Lesson("01-x", tmp_path / "01-x", {"visuals": {"orientation": "vertical"}})
    params, ins, outs = build.STAGE_OBJS["landscape"].plan(ctx(["shorts"]), L, "en")
    assert params == {"enabled": False} and ins == [] and outs[0].name == "landscape.json"


def test_package_captions_use_video_time():
    timing = {"lead_in_s": 0.15, "segments": [{"id": "s01", "start_s": 0.0, "speech_s": 2.0},
                                              {"id": "s02", "start_s": 3.0, "speech_s": 2.0}]}
    script = {"segments": [{"id": "s01", "narration": "First line."}, {"id": "s02", "narration": "Second line."}]}
    cs = build.Package.caption_cues(timing, script, None, {})
    assert [round(c["start"], 2) for c in cs] == [0.15, 3.15]
    cs = build.Package.caption_cues(timing, script, {"s02": [(0.5, 0.9), (1.0, 1.4)]}, {})
    assert round(cs[1]["start"], 2) == 3.65


def test_chapters_follow_youtube_rules():
    lines, problems = comp.chapters([("Intro", 65), ("Octaves", 70.4), ("Decibels", 3725)])
    assert lines == ["0:00 Intro", "1:05 Octaves", "2:15 Decibels"]
    assert problems == []
    _, problems = comp.chapters([("A", 5), ("B", 60)])
    assert len(problems) == 2
    assert comp.stamp(3725) == "1:02:05"


def _clip(path: Path, seconds: float, size="320x180", freq=440, rate=30):
    subprocess.run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size={size}:rate={rate}:d={seconds}",
                    "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={seconds}", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)], check=True)


def _seconds(p: Path) -> float:
    return float(subprocess.run([shutil.which("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)


@needs_ffmpeg
def test_mux_takes_picture_from_one_file_and_sound_from_another(tmp_path):
    _clip(tmp_path / "h.mp4", 2, "320x180", 440)
    _clip(tmp_path / "v.mp4", 2, "180x320", 880)
    build.mux_audio(FF, tmp_path / "h.mp4", tmp_path / "v.mp4", tmp_path / "out.mp4")
    info = json.loads(subprocess.run([shutil.which("ffprobe"), "-v", "error", "-show_streams", "-of", "json",
                                      str(tmp_path / "out.mp4")], capture_output=True, text=True).stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (320, 180) and any(s["codec_type"] == "audio" for s in info["streams"])


@needs_ffmpeg
def test_join_concatenates_lessons(tmp_path):
    for i in range(3):
        _clip(tmp_path / f"{i}.mp4", 1)
    assert comp.join(FF, [tmp_path / f"{i}.mp4" for i in range(3)], tmp_path / "long.mp4") == "copy"
    assert abs(_seconds(tmp_path / "long.mp4") - 3) < 0.3
    _clip(tmp_path / "odd.mp4", 1, "640x360")                                  # different size: re-encoded
    assert comp.join(FF, [tmp_path / "0.mp4", tmp_path / "odd.mp4"], tmp_path / "mix.mp4") == "re-encode"


def _fps_and_size(p: Path):
    st = json.loads(subprocess.run([shutil.which("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height,r_frame_rate", "-of", "json", str(p)],
                                   capture_output=True, text=True).stdout)["streams"][0]
    return st["r_frame_rate"], (st["width"], st["height"])


@needs_ffmpeg
def test_parts_at_30_and_60_fps_are_re_encoded_at_the_higher_rate(tmp_path):
    _clip(tmp_path / "a.mp4", 1)
    _clip(tmp_path / "b.mp4", 1, rate=60)                                     # a lesson with audio demos
    assert comp.join(FF, [tmp_path / "a.mp4", tmp_path / "b.mp4"], tmp_path / "m.mp4") == "re-encode"
    assert _fps_and_size(tmp_path / "m.mp4") == ("60/1", (320, 180))
    assert abs(_seconds(tmp_path / "m.mp4") - 2) < 0.3


@needs_ffmpeg
def test_a_quote_in_a_folder_name_does_not_break_the_join(tmp_path):
    d = tmp_path / "Joseph's lessons"
    d.mkdir()
    for i in range(2):
        _clip(d / f"{i}.mp4", 1)
    assert comp.join(FF, [d / "0.mp4", d / "1.mp4"], tmp_path / "out" / "long.mp4") == "copy"
    assert abs(_seconds(tmp_path / "out" / "long.mp4") - 2) < 0.3


def test_vertical_compile_does_not_overwrite_the_horizontal_one(tmp_path, monkeypatch):
    topic = tmp_path / "fourier"
    seen = []
    L = build.Lesson("01-a", topic / "lessons" / "01-a", {})
    monkeypatch.setattr(build, "load_topic", lambda d: ({"topic": "fourier"}, [L, L, L]))
    monkeypatch.setattr(comp.config, "ffmpeg", lambda cfg: "ffmpeg")      # CI has no ffmpeg; nothing runs it
    monkeypatch.setattr(comp.audio, "probe_seconds", lambda ff, f: 60.0)
    monkeypatch.setattr(comp, "join", lambda ff, files, out: seen.append(out.name) or "copy")
    for name in ("master-h.mp4", "master.mp4"):
        (L.build_dir("en") / name).parent.mkdir(parents=True, exist_ok=True)
        (L.build_dir("en") / name).write_bytes(b"x")
    monkeypatch.setattr(build.Lesson, "script", lambda self, lang: {"title": "A"})
    comp.compile_topic(topic, "en", "horizontal", log=lambda *_: None)
    comp.compile_topic(topic, "en", "vertical", log=lambda *_: None)
    assert seen == ["fourier-en.mp4", "fourier-en-vertical.mp4"]


def _burn(profiles, extra=None):
    c = ctx(profiles)
    c.cfg["formats"]["platform_profiles"]["shorts"]["burn_captions"] = True
    c.cfg["formats"]["platform_profiles"]["youtube_long"]["burn_captions"] = False
    c.cfg["formats"]["platform_profiles"].update(extra or {})
    return c


def test_captions_are_burned_only_where_a_platform_wants_them():
    assert build._burn_captions(_burn(["shorts", "youtube_long"]), "vertical")
    assert not build._burn_captions(_burn(["shorts", "youtube_long"]), "horizontal")
    assert not build._burn_captions(_burn(["shorts"], ), "horizontal")             # long-form compile only
    wide = {"fb_wide": {"orientation": "horizontal", "burn_captions": True}}
    assert build._burn_captions(_burn(["youtube_long", "fb_wide"], wide), "horizontal")
