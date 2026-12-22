"""Music: ACE Music V1 Flash adapter (engines.music.ace-music-flash), bed fitting and licence record."""
import json
from pathlib import Path

import pytest

from core import build, config
import licence as licence_gate

ROOT = Path(__file__).resolve().parents[1]


def setup_install(tmp_path):
    root = tmp_path / "ace music"                     # a space, as on the owner's PCs
    py = root / ".venv" / ("Scripts/python.exe" if config.IS_WINDOWS else "bin/python")
    py.parent.mkdir(parents=True)
    py.write_text("")
    (root / "models" / "dit").mkdir(parents=True)
    return {"root": str(root), "models": str(root / "models"), "lm": "lm-int4",
            "captions": {"calm": "calm ambient instrumental, no vocals"}}


def test_command_runs_generate_from_its_own_venv_as_an_instrumental(tmp_path):
    a = setup_install(tmp_path)
    cmd, env, runs = build.acemusic_command(a, {"mood": "calm", "seed": 123456}, 61.0, tmp_path / "b" / "music.wav")
    assert cmd[0].endswith("python.exe" if config.IS_WINDOWS else "python") and cmd[1:3] == ["-m", "acemusic.generate"]
    assert cmd[cmd.index("--caption") + 1] == "calm ambient instrumental, no vocals"
    assert "--lyrics" not in cmd                                   # no lyrics = an instrumental
    assert cmd[cmd.index("--duration") + 1] == "61.0" and cmd[cmd.index("--seed") + 1] == "23456"
    assert cmd[cmd.index("--target") + 1].endswith("lm-int4") and runs == tmp_path / "b" / "acemusic-runs"
    assert env["ACEMUSIC_LOW_VRAM"] == "1" and env["ACEMUSIC_SPLIT_VOCAB"] == "1"


def test_unknown_mood_gets_a_generic_caption_and_env_overrides_apply(tmp_path):
    a = {**setup_install(tmp_path), "env": {"ACEMUSIC_SPLIT_VOCAB": "0", "_doc": "x"}, "args": ["--staged"]}
    cmd, env, _ = build.acemusic_command(a, {"mood": "eerie", "seed": 1}, 900.0, tmp_path / "music.wav")
    assert "eerie instrumental" in cmd[cmd.index("--caption") + 1]
    assert cmd[cmd.index("--duration") + 1] == "600.0"             # the model's cap
    assert env["ACEMUSIC_SPLIT_VOCAB"] == "0" and "_doc" not in env and cmd[-1] == "--staged"


def test_missing_install_is_a_clear_error_so_the_pad_takes_over(tmp_path):
    with pytest.raises(RuntimeError, match="ACE Music python not found"):
        build.acemusic_command({"root": str(tmp_path / "none")}, {"mood": "calm", "seed": 1}, 10, tmp_path / "m.wav")
    a = setup_install(tmp_path)
    (Path(a["models"]) / "dit").rmdir()
    with pytest.raises(RuntimeError, match="models not found"):
        build.acemusic_command(a, {"mood": "calm", "seed": 1}, 10, tmp_path / "m.wav")


def test_music_stage_falls_back_to_the_pad_when_ace_music_fails(tmp_path, monkeypatch):
    d = tmp_path / "01-x"
    (d / "build" / "en").mkdir(parents=True)
    (d / "build" / "en" / "timing.json").write_text(json.dumps({"total_s": 3.0}))
    L = build.Lesson("01-x", d, {})
    ctx = build.Ctx({"engines": {"music": {"default": "ace-music-flash", "ace-music-flash": {"root": str(tmp_path / "no")}}},
                     "audio": {"music_mood": "calm"}}, tmp_path, {}, ["en"])
    lines = []
    from sound import pad
    monkeypatch.setattr(pad, "render_to", lambda out, secs, mood, seed: {"engine": "pad", "seconds": secs})
    info = build.STAGE_OBJS["music"].run(ctx, L, "en", lambda m, **k: lines.append(m))
    assert info["engine"] == "pad" and any("ACE Music failed" in x for x in lines)


def test_bed_is_cut_or_looped_to_length_with_a_fade(tmp_path):
    cmd = build.fit_bed_command("ffmpeg", tmp_path / "song.wav", tmp_path / "music.wav", 30.0)
    assert cmd[cmd.index("-stream_loop") + 1] == "-1" and cmd[cmd.index("-t") + 1] == "30.00"
    assert "afade=t=out:st=28.00:d=2" in cmd and cmd[-1] == str(tmp_path / "music.wav")


def test_licence_record_passes_the_gate_and_notes_the_revenue_cap():
    r = build.music_licence("ace-music-flash")
    assert not licence_gate._denied_by_class(r["licence"]) and "US$500k" in r["note"]
    assert build.music_licence("ace-step-1.5")["licence"] == "MIT"
    assert build.music_licence("pad")["licence"] == "own-synthesis"


def test_gui_offers_ace_music():
    html = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'value="ace-music-flash"' in html
    src = (ROOT / "pipeline" / "gui" / "server.py").read_text(encoding="utf-8")
    assert '"ace-music-flash", "ace-step-1.5", "pad", "none"' in src


def test_the_owners_music_prompt_replaces_the_mood(tmp_path):
    L = type("L", (), {"id": "l1", "spec": {}, "build_dir": lambda self, lang: tmp_path})()
    music = {"default": "ace-music-flash", "prompt": "chill tech house, 120 bpm."}
    plan = lambda m: build.STAGE_OBJS["music"].plan(build.Ctx({"engines": {"music": m}}, tmp_path, {}, ["en"]), L, "en")[0]  # noqa: E731
    p = plan(music)
    assert build.music_caption({}, p) == "chill tech house, 120 bpm, instrumental, no vocals"
    assert "prompt" not in plan({**music, "prompt": ""}) and "prompt" not in plan({**music, "default": "pad"})
    assert build.music_caption({"captions": {"calm": "pads"}}, {"mood": "calm"}) == "pads"
