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


def test_gui_brain_order_and_lmstudio_go_to_the_local_file(tmp_path, monkeypatch):
    cfg_dir = setup(tmp_path, monkeypatch)
    state = server.save_settings({"brain_order": "local-only", "lmstudio_model": "qwen/qwen3-14b",
                                  "lmstudio_host": "http://127.0.0.1:1234/"})
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())
    assert local["brain"] == {"chain": ["lmstudio", "ollama"], "models": {"lmstudio": "qwen/qwen3-14b"},
                              "lmstudio_host": "http://127.0.0.1:1234"}
    assert state["brain_order"] == "local-only" and state["lmstudio_model"] == "qwen/qwen3-14b"
    server.save_settings({"brain_order": "bogus"})                               # unknown order: ignored
    assert config.load()["brain"]["chain"] == ["lmstudio", "ollama"]


def test_gui_lmstudio_settings_reject_odd_values(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    import pytest
    with pytest.raises(ValueError):
        server.save_settings({"lmstudio_host": "http://evil.example.com:1234"})
    with pytest.raises(ValueError):
        server.save_settings({"lmstudio_model": "a model & rm -rf"})


def test_open_folder_stays_inside_topics(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    import pytest
    (tmp_path / "topics" / "t1" / "out").mkdir(parents=True)
    monkeypatch.setattr(server.os, "startfile", lambda p: None, raising=False)
    assert server.open_folder("t1", what="out")["opened"].endswith("out")
    for bad in [("../config", None, None, "out"), ("t1", None, None, "nope"), ("t1", "..", "en", "build")]:
        with pytest.raises(ValueError):
            server.open_folder(*bad)
    with pytest.raises(ValueError):                                              # not built yet
        server.open_folder("t1", "l1", "en", "build")


def test_gui_music_prompt_goes_to_the_local_file(tmp_path, monkeypatch):
    cfg_dir = setup(tmp_path, monkeypatch)
    state = server.save_settings({"music_prompt": "  chill tech house,\n120 bpm " + "x" * 500})
    assert state["music_prompt"].startswith("chill tech house, 120 bpm x") and len(state["music_prompt"]) == 400
    local = json.loads((cfg_dir / "pipeline.local.json").read_text())
    assert local == {"engines": {"music": {"prompt": state["music_prompt"]}}}
    assert server.save_settings({"music_prompt": ""})["music_prompt"] == ""       # empty: the mood picks again
