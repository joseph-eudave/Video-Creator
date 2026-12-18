"""Voice cleanup stage (audio.voice_clean): Resemble Enhance's denoiser after the voice, Off/On + strength."""
import importlib.util
import json
from pathlib import Path

import pytest

from core import build, config, progress

ROOT = Path(__file__).resolve().parents[1]


def lesson(tmp_path, n=2):
    d = tmp_path / "01-x"
    d.mkdir(parents=True, exist_ok=True)
    segs = [{"id": f"s{i:02d}", "narration": f"Line {i}."} for i in range(1, n + 1)]
    (d / "script.en.json").write_text(json.dumps({"segments": segs}), encoding="utf-8")
    return build.Lesson("01-x", d, {})


def ctx(clean=None):
    return build.Ctx({"audio": {"voice_clean": clean or {}, "pace": {}}}, Path("."), {}, ["en"])


def test_defaults_are_off_cpu_full_strength_and_values_are_clamped():
    assert build.voice_clean_cfg({}) == {"enabled": False, "engine": "resemble-denoise", "strength": 1.0, "device": "cpu"}
    c = build.voice_clean_cfg({"audio": {"voice_clean": {"enabled": True, "strength": 7, "device": "tpu"}}})
    assert c["strength"] == 1.0 and c["device"] == "cpu" and c["enabled"]
    assert build.voice_clean_cfg({"audio": {"voice_clean": {"strength": -1}}})["strength"] == 0.0
    assert build.voice_clean_cfg({"audio": {"voice_clean": {"strength": "x"}}})["strength"] == 1.0


def test_stage_sits_right_after_voice_and_has_a_progress_label():
    assert build.STAGES[:3] == ["voice", "clean", "demo"]
    assert "clean" in build.STAGE_OBJS and progress.STAGE_LABEL["clean"] == "Cleaning the voice"


def test_off_plans_nothing_and_pace_reads_the_raw_takes(tmp_path):
    L = lesson(tmp_path)
    params, ins, outs = build.STAGE_OBJS["clean"].plan(ctx(), L, "en")
    assert params == {"enabled": False} and ins == [] and outs == []
    assert build.STAGE_OBJS["clean"].run(ctx(), L, "en", print) == {"enabled": False}
    _, pace_in, _ = build.STAGE_OBJS["pace"].plan(ctx(), L, "en")
    assert pace_in == build._seg_wavs(L, "en")


def test_on_cleans_every_take_into_its_own_folder_and_pace_reads_those(tmp_path):
    L = lesson(tmp_path)
    c = ctx({"enabled": True, "strength": 0.6})
    params, ins, outs = build.STAGE_OBJS["clean"].plan(c, L, "en")
    assert params["strength"] == 0.6 and params["engine"] == "resemble-denoise"
    assert ins == build._seg_wavs(L, "en")
    assert [o.parent.name for o in outs] == ["voice-clean", "voice-clean"] and [o.name for o in outs] == ["s01.wav", "s02.wav"]
    _, pace_in, _ = build.STAGE_OBJS["pace"].plan(c, L, "en")
    assert pace_in == outs
    weaker, _, _ = build.STAGE_OBJS["clean"].plan(ctx({"enabled": True, "strength": 0.3}), L, "en")
    assert weaker != params                                     # a new strength re-cleans the takes


def test_command_needs_its_own_python_and_passes_every_pair(tmp_path):
    srcs, dsts = [tmp_path / "a.wav", tmp_path / "b.wav"], [tmp_path / "o" / "a.wav", tmp_path / "o" / "b.wav"]
    c = build.voice_clean_cfg({"audio": {"voice_clean": {"enabled": True}}})
    with pytest.raises(RuntimeError, match="voice cleanup python not found"):
        build.voice_clean_command({"audio": {"voice_clean": {"python": str(tmp_path / "none.exe")}}}, c, srcs, dsts,
                                  tmp_path / "s.json")
    py = tmp_path / "py dir" / "python.exe"                     # a space in the path, as on the owner's PCs
    py.parent.mkdir()
    py.write_text("")
    cmd, status = build.voice_clean_command({"audio": {"voice_clean": {"python": str(py)}}}, c, srcs, dsts,
                                            tmp_path / "s.json")
    assert cmd[0] == str(py) and cmd[1].endswith("voice_clean.py") and status == tmp_path / "s.json"
    assert cmd[cmd.index("--device") + 1] == "cpu" and cmd[cmd.index("--strength") + 1] == "1.0"
    assert cmd.count("--pair") == 2 and cmd[cmd.index("--pair") + 1:cmd.index("--pair") + 3] == [str(srcs[0]), str(dsts[0])]
    with pytest.raises(RuntimeError, match="unknown voice cleanup engine"):
        build.voice_clean_command({}, {**c, "engine": "nope"}, srcs, dsts, tmp_path / "s.json")


def test_a_failed_cleaner_fails_the_stage_with_its_message(tmp_path, monkeypatch):
    L = lesson(tmp_path)
    status = L.build_dir("en") / "logs" / "clean-status.json"
    monkeypatch.setattr(build, "voice_clean_command", lambda *a: (["x"], status))
    monkeypatch.setattr(build, "_stream", lambda cmd, log: status.write_text(json.dumps({"ok": False, "message": "boom"})))
    with pytest.raises(RuntimeError, match="voice cleanup: boom"):
        build.STAGE_OBJS["clean"].run(ctx({"enabled": True}), L, "en", lambda *a, **k: None)
    monkeypatch.setattr(build, "_stream", lambda cmd, log: status.write_text(json.dumps({"ok": True, "files": ["a"], "seconds": 1})))
    info = build.STAGE_OBJS["clean"].run(ctx({"enabled": True}), L, "en", lambda *a, **k: None)
    assert info["engine"] == "resemble-denoise" and info["device"] == "cpu"


def test_licence_record_names_the_denoiser_only_when_on(tmp_path):
    L = lesson(tmp_path)
    off, _, _ = build.STAGE_OBJS["licence"].plan(ctx(), L, "en")
    on, _, _ = build.STAGE_OBJS["licence"].plan(ctx({"enabled": True}), L, "en")
    assert off["voice_clean"] is False and on["voice_clean"] is True     # turning it on rewrites licences.json


def test_engine_script_blends_and_keeps_length():
    torch = pytest.importorskip("torch")
    spec = importlib.util.spec_from_file_location("voice_clean", ROOT / "pipeline" / "engines" / "voice_clean.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    orig, clean = torch.ones(10), torch.zeros(8)
    out = mod.blend(clean, orig, 0.75)
    assert out.shape[-1] == 10 and torch.allclose(out, torch.full((10,), 0.25))
    assert torch.allclose(mod.blend(torch.zeros(12), orig, 1.0), torch.zeros(10))


def test_engine_script_reports_failure_in_its_status(tmp_path):
    spec = importlib.util.spec_from_file_location("voice_clean", ROOT / "pipeline" / "engines" / "voice_clean.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    st = tmp_path / "s.json"
    rc = mod.main(["--status", str(st), "--pair", str(tmp_path / "missing.wav"), str(tmp_path / "out.wav")])
    assert rc == 1 and json.loads(st.read_text())["ok"] is False


# ----------------------------------------------------------------------------- GUI Settings
BASE = {"languages": ["en"], "formats": {"platform_profiles": {"selected": []}},
        "engines": {"music": {"default": "pad"}}, "audio": {"voice_clean": {"enabled": False, "strength": 1.0}}}


def gui(tmp_path, monkeypatch, local=None):
    from gui import server
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps(BASE), encoding="utf-8")
    if local is not None:
        (tmp_path / "config" / "pipeline.local.json").write_text(json.dumps(local), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    return server


def test_gui_turns_cleanup_on_only_when_this_pc_has_the_cleaner(tmp_path, monkeypatch):
    server = gui(tmp_path, monkeypatch)
    assert server.settings_state(config.load())["voice_clean"] == {"enabled": False, "strength": 1.0, "device": "cpu",
                                                                   "ready": False}
    with pytest.raises(ValueError, match="needs its own python"):
        server.save_settings({"voice_clean_enabled": True})
    server.save_settings({"voice_clean_enabled": False, "voice_clean_strength": 0.5})     # strength alone is fine
    assert config.load()["audio"]["voice_clean"]["strength"] == 0.5


def test_gui_saves_on_and_strength_to_the_local_file(tmp_path, monkeypatch):
    py = tmp_path / "venv" / "python.exe"
    py.parent.mkdir()
    py.write_text("")
    server = gui(tmp_path, monkeypatch, {"audio": {"voice_clean": {"python": str(py)}}})
    state = server.save_settings({"voice_clean_enabled": True, "voice_clean_strength": 3})
    assert state["voice_clean"] == {"enabled": True, "strength": 1.0, "device": "cpu", "ready": True}
    local = json.loads((tmp_path / "config" / "pipeline.local.json").read_text())
    assert local["audio"]["voice_clean"] == {"python": str(py), "enabled": True}         # 1.0 was already the value
    assert json.loads((tmp_path / "config" / "pipeline.json").read_text()) == BASE       # tracked file untouched
    with pytest.raises(ValueError):
        server.save_settings({"voice_clean_device": "tpu"})


def test_settings_page_has_the_switch_and_slider():
    html = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="setClean"' in html and 'id="setCleanStrength"' in html
    assert "voice_clean_enabled:" in html and "voice_clean_strength:" in html


@pytest.mark.gpu
def test_real_cleanup_on_a_take(tmp_path):
    """Firebat: runs the configured cleaner venv on a synthetic noisy tone; needs audio.voice_clean.python."""
    import subprocess
    import sys

    import numpy as np
    import soundfile as sf
    cfg = config.load()
    c = build.voice_clean_cfg(cfg)
    sr = 44100
    t = np.arange(sr * 2) / sr
    x = (0.3 * np.sin(2 * np.pi * 220 * t) + 0.02 * np.random.default_rng(0).standard_normal(t.size)).astype("float32")
    src, dst = tmp_path / "in.wav", tmp_path / "out" / "in.wav"
    sf.write(src, x, sr)
    cmd, status = build.voice_clean_command(cfg, {**c, "strength": 1.0, "device": "cpu"}, [src], [dst], tmp_path / "s.json")
    subprocess.run(cmd, check=True, stdout=sys.stdout)
    assert json.loads(status.read_text())["ok"]
    y, sr2 = sf.read(dst)
    assert sr2 == sr and len(y) == len(x)
