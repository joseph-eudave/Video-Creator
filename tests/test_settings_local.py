import json

from core import config
from gui import server

BASE = {"languages": ["en", "es"],
        "formats": {"platform_profiles": {"selected": ["youtube"], "youtube": {}, "tiktok": {}}},
        "engines": {"music": {"default": "ace-step-1.5"}},
        "audio": {"music_rel_db": -20, "sfx": {"transitions": "whoosh"}}}


def setup(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps(BASE), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    return tmp_path / "config"


def test_gui_settings_go_to_the_local_file_only(tmp_path, monkeypatch):
    cfg_dir = setup(tmp_path, monkeypatch)
    state = server.save_settings({"music": "pad", "languages": ["en", "es"], "sfx": "bogus"})
    assert json.loads((cfg_dir / "pipeline.json").read_text()) == BASE          # tracked file untouched
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())
    assert local == {"engines": {"music": {"default": "pad"}}}                  # only what changed
    assert state["music"] == "pad" and state["sfx"] == "whoosh"


def test_local_values_survive_and_merge(tmp_path, monkeypatch):
    cfg_dir = setup(tmp_path, monkeypatch)
    (cfg_dir / "pipeline.local.json").write_text(json.dumps({"tools": {"ffmpeg": "D:/ffmpeg.exe"}}))
    server.save_settings({"profiles_selected": ["tiktok", "nope"]})
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())
    assert local["tools"] == {"ffmpeg": "D:/ffmpeg.exe"}
    assert local["formats"]["platform_profiles"]["selected"] == ["tiktok"]
    assert config.load()["formats"]["platform_profiles"]["selected"] == ["tiktok"]


def test_gui_renderer_toggle_goes_to_the_local_file_and_rejects_unknown(tmp_path, monkeypatch):
    cfg_dir = setup(tmp_path, monkeypatch)
    assert server.settings_state(config.load())["renderer"] == "cairo"
    state = server.save_settings({"renderer": "opengl"})
    assert state["renderer"] == "opengl"
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())
    assert local == {"engines": {"visuals": {"manim": {"renderer": "opengl"}}}}
    assert json.loads((cfg_dir / "pipeline.json").read_text()) == BASE
    assert server.save_settings({"renderer": "vulkan"})["renderer"] == "opengl"
