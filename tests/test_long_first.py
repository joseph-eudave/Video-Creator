"""Long 16:9 videos are the main product, Shorts are cut from them (item 7), and a YouTube Short's length
follows the story while TikTok keeps its 60 s minimum (item 9). Research: docs/research/2026-12-20-shorts-
retention-and-inauthentic-content.md."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from brain import prompts, writer  # noqa: E402
from core import config, outbox, shorts  # noqa: E402


def test_the_default_is_the_16_9_lesson():
    shared = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))
    f = shared["formats"]
    assert f["platform_profiles"]["selected"] == ["youtube_mid"]
    first = f["project_presets"][0]
    assert first["id"] == "long-first" and first["profiles"] == ["youtube_mid"] and first["shorts_from_long"]
    assert shared["shorts"]["from_long"] is True


def test_youtube_kind():
    assert shorts.youtube_kind(240, "horizontal") == "long"
    assert shorts.youtube_kind(45, "horizontal") == "long"
    assert shorts.youtube_kind(90, "vertical") == "short"
    assert shorts.youtube_kind(180, "vertical") == "short"
    assert shorts.youtube_kind(181, "vertical") == "long"           # over 3 minutes: a regular upload


def test_from_long_defaults_on():
    assert shorts.from_long({}) is True
    assert shorts.from_long({"shorts": {"from_long": False}}) is False


def test_lessons_to_cut(tmp_path):
    for lid, lang, flag in (("01", "en", True), ("02", "en", False), ("01", "es", True)):
        d = tmp_path / "out" / "publish" / f"{lid}-{lang}"
        d.mkdir(parents=True)
        (d / "package.json").write_text(json.dumps({"lesson": lid, "shorts_from_long": flag}), encoding="utf-8")
    assert shorts.lessons_to_cut(tmp_path, "en") == ["01"]
    assert shorts.lessons_to_cut(tmp_path, "es") == ["01"]
    assert shorts.lessons_to_cut(tmp_path, "pt") == []


def test_ready_lists_the_youtube_kind_and_the_shorts_to_cut(tmp_path):
    topic = tmp_path / "my topic"
    pub = topic / "out" / "publish" / "01-en"
    pub.mkdir(parents=True)
    (pub / "package.json").write_text(json.dumps({"title": "Reverb", "youtube_format": "long",
                                                  "shorts_from_long": True}), encoding="utf-8")
    out = tmp_path / "output"
    cfg = {"output": {"folder": str(out), "enabled": True}}
    dest = outbox.topic_folder(cfg, topic)
    dest.mkdir(parents=True)
    (dest / "01-en.mp4").write_bytes(b"x")
    text = outbox.write_index(cfg, topic).read_text(encoding="utf-8")
    assert "| YouTube |" in text and "| long |" in text
    assert "## Shorts to cut from the long videos" in text
    assert "vc shorts topics\\my topic --lesson 01 --lang en" in text


def test_cut_shorts_follow_the_story():
    s = shorts.settings({})
    assert (s["min_s"], s["max_s"]) == (15.0, 90.0)


def test_horizontal_profiles_give_a_horizontal_plan():
    cfg = config.load()
    assert writer.profiles_orientation(cfg, ["youtube_mid"]) == "horizontal"
    assert writer.profiles_orientation(cfg, ["youtube_mid", "shorts"]) == "vertical"
    assert writer.profiles_orientation(cfg, []) == "vertical"


def test_youtube_shorts_have_no_set_length_but_tiktok_keeps_60_s():
    cfg = config.load()
    shorts_p = cfg["formats"]["platform_profiles"]["shorts"]
    assert "target_s" not in shorts_p and shorts_p["min_s"] == 15 and shorts_p["max_s"] == 180
    assert cfg["formats"]["platform_profiles"]["tiktok"]["min_s"] == 60
    assert writer.length_window(cfg, ["shorts"]) == (15, 60, 180)
    assert writer.length_window(cfg, ["shorts", "tiktok"])[0] == 60
    assert writer.follows_story(cfg, ["shorts"])
    assert not writer.follows_story(cfg, ["shorts", "tiktok"])


def test_plan_prompt_says_length_follows_the_story():
    p = prompts.plan({"topic": "reverb", "length_follows_story": [15, 180]}, "", 3, 3, 60)
    assert "as long as its story needs (15-180 seconds" in p and "never pad" in p
    assert "each about 60 seconds" in prompts.plan({"topic": "reverb"}, "", 3, 3, 60)
    assert "for 16:9 videos" in prompts.plan({"topic": "reverb", "orientation": "horizontal"}, "", 3, 3, 60)
