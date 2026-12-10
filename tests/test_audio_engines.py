"""Phase 4: voice engines (cache key, fallback, Qwen3-TTS adapter), ACE-Step adapter, generated SFX."""
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

from core import build, config

ROOT = Path(__file__).resolve().parents[1]


def voice_cfg(**over):
    v = {"default": "drama3", "fallback": None,
         "drama3": {"model": "m.gguf", "runtime": "cli.exe", "seed": 123, "cpu_expert_layers": 40,
                    "licence": "fish-audio-community-1.0",
                    "anchors": {"default": "library/voices/<lang>/anchor.wav"},
                    "sampling": {"_doc": "x", "temperature": 1.0, "top_p": 0.9},
                    "sampling_by_lang": {"es": {"temperature": 0.8}}},
         "qwen3-tts": {"python": "nowhere/python.exe", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
                       "licence": "apache-2.0", "languages": {"es": "Spanish"}, "attn": "sdpa",
                       "sampling": {"top_k": 50}}}
    v.update(over)
    return {"engines": {"voice": v}}


def lesson(tmp_path, n=2):
    d = tmp_path / "01-x"
    d.mkdir(parents=True, exist_ok=True)
    segs = [{"id": f"s{i:02d}", "narration": f"Line {i}."} for i in range(1, n + 1)]
    for lang in ("en", "es"):
        (d / f"script.{lang}.json").write_text(json.dumps({"segments": segs}), encoding="utf-8")
    return build.Lesson("01-x", d, {})


def ctx(cfg):
    return build.Ctx(cfg, Path("."), {}, ["en"])


# ----------------------------------------------------------------------------- voice cache key
def test_voice_cache_key_holds_the_sampling_per_language(tmp_path):
    L = lesson(tmp_path)
    en, _, outs = build.STAGE_OBJS["voice"].plan(ctx(voice_cfg()), L, "en")
    es, _, _ = build.STAGE_OBJS["voice"].plan(ctx(voice_cfg()), L, "es")
    assert en["sampling"] == {"temperature": 1.0, "top_p": 0.9}
    assert es["sampling"] == {"temperature": 0.8, "top_p": 0.9}
    assert "fallback" not in en and en["cpu_expert_layers"] == 40
    assert outs[-1].name == "voice-engine.json"
    cfg = voice_cfg()
    cfg["engines"]["voice"]["drama3"]["sampling"]["top_k"] = 30
    changed, _, _ = build.STAGE_OBJS["voice"].plan(ctx(cfg), L, "en")
    assert changed != en                          # a sampling change now re-voices the lesson


def test_unknown_voice_engine_is_a_clear_error():
    with pytest.raises(RuntimeError, match="engines.voice.nope"):
        build._voice_engine(ctx(voice_cfg(default="nope")))


# ----------------------------------------------------------------------------- fallback
def _fake_takes(monkeypatch, fail=()):
    calls = []

    def take_with(self, name, c, L, lang, log, seed):
        calls.append((name, seed))
        if name in fail:
            raise RuntimeError(f"{name} broke\ndetails")
        return {"ok": True, "generated": ["s01"]}
    monkeypatch.setattr(build.Voice, "_take_with", take_with)
    return calls


def test_fallback_engine_revoices_the_whole_lesson(tmp_path, monkeypatch):
    L = lesson(tmp_path)
    L.voice_dir("en").mkdir(parents=True)
    (L.voice_dir("en") / "s01.wav").write_bytes(b"drama3 take")      # made before Drama 3 failed
    calls = _fake_takes(monkeypatch, fail={"drama3"})
    logs = []
    st = build.Voice()._take(ctx(voice_cfg(fallback="qwen3-tts")), L, "en", logs.append, 123)
    assert [c[0] for c in calls] == ["drama3", "qwen3-tts"]
    assert st["engine"] == "qwen3-tts" and st["fallback_reason"] == "drama3 broke"
    assert not (L.voice_dir("en") / "s01.wav").exists()             # never one video with two voices
    assert any("fallback" in m for m in logs)


def test_no_fallback_means_the_error_stands(tmp_path, monkeypatch):
    _fake_takes(monkeypatch, fail={"drama3"})
    with pytest.raises(RuntimeError, match="drama3 broke"):
        build.Voice()._take(ctx(voice_cfg()), lesson(tmp_path), "en", print, 123)


def test_retakes_stay_on_the_engine_that_made_the_lesson(tmp_path, monkeypatch):
    calls = _fake_takes(monkeypatch, fail={"drama3"})
    build.Voice()._take(ctx(voice_cfg(fallback="qwen3-tts")), lesson(tmp_path), "en", print, 1123, "qwen3-tts")
    assert calls == [("qwen3-tts", 1123)]


def test_unknown_adapter_is_refused(tmp_path):
    cfg = voice_cfg(default="other", other={"model": "x"})
    with pytest.raises(RuntimeError, match="no adapter"):
        build.Voice()._take_with("other", ctx(cfg), lesson(tmp_path), "en", print, 1)


# ----------------------------------------------------------------------------- Qwen3-TTS command
def test_qwen3_command_uses_language_name_and_sampling(tmp_path, monkeypatch):
    py = tmp_path / "python.exe"
    py.write_text("")
    cfg = voice_cfg()
    cfg["engines"]["voice"]["qwen3-tts"]["python"] = str(py)
    L = lesson(tmp_path)
    _, d = build._voice_engine(ctx(cfg), "qwen3-tts")
    cmd = build.Voice._qwen3_cmd(ctx(cfg), L, "es", d, 7, tmp_path / "st.json")
    assert cmd[0] == str(py) and cmd[1].endswith("qwen3_tts.py")
    assert cmd[cmd.index("--language") + 1] == "Spanish"
    assert cmd[cmd.index("--model") + 1] == "Qwen/Qwen3-TTS-12Hz-1.7B-Base"   # a repo id when not on disk
    assert cmd[cmd.index("--top-k") + 1] == "50" and "--temperature" not in cmd
    assert cmd[cmd.index("--attn") + 1] == "sdpa"


def test_qwen3_command_needs_its_python(tmp_path):
    cfg = voice_cfg()
    _, d = build._voice_engine(ctx(cfg), "qwen3-tts")
    with pytest.raises(RuntimeError, match="python not found"):
        build.Voice._qwen3_cmd(ctx(cfg), lesson(tmp_path), "en", d, 7, tmp_path / "st.json")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "pipeline" / "engines" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_qwen3_script_voices_only_missing_lines_and_always_reports(tmp_path):
    q = _load("qwen3_tts")
    out = tmp_path / "voice"
    out.mkdir()
    (out / "s01.wav").write_bytes(b"x")
    script = {"segments": [{"id": "s01", "narration": "a"}, {"id": "s02", "narration": " b "},
                           {"id": "s03", "narration": ""}]}
    assert q.lines_to_voice(script, out) == [("s02", "b")]
    assert q.line_seed(100, "s12") == 112 and q.line_seed(100, "intro") == 100
    sf = tmp_path / "script.json"
    sf.write_text(json.dumps(script), encoding="utf-8")
    st = tmp_path / "st.json"
    rc = q.main(["--script", str(sf), "--out-dir", str(out), "--anchor", str(tmp_path / "none.wav"),
                 "--status", str(st)])
    rep = json.loads(st.read_text(encoding="utf-8"))
    assert rc == 1 and not rep["ok"] and "anchor voice missing" in rep["message"]
    (out / "s02.wav").write_bytes(b"x")
    (tmp_path / "a.wav").write_bytes(b"x")
    (tmp_path / "a.txt").write_text("ref", encoding="utf-8")
    rc = q.main(["--script", str(sf), "--out-dir", str(out), "--anchor", str(tmp_path / "a.wav"),
                 "--status", str(st)])
    assert rc == 0 and json.loads(st.read_text(encoding="utf-8"))["message"] == "nothing to voice"


# ----------------------------------------------------------------------------- licence records follow the engine
def test_licence_records_name_the_voice_engine_used(tmp_path, monkeypatch):
    L = lesson(tmp_path, 1)
    b = L.build_dir("en")
    b.mkdir(parents=True)
    (b / "voice-engine.json").write_text(json.dumps({"engine": "qwen3-tts"}), encoding="utf-8")
    seen = {}

    def check(project):
        seen["recs"] = json.loads((Path(project) / "licences.json").read_text(encoding="utf-8"))["records"]
        return {"ok": 1, "fail": 0, "exit_code": 0, "records": len(seen["recs"]), "denied": []}
    monkeypatch.setattr(build.licence_gate, "check", check)
    monkeypatch.setattr(build.config, "ROOT", tmp_path)
    build.STAGE_OBJS["licence"].run(ctx(voice_cfg()), L, "en", print)
    v = seen["recs"][0]
    assert v["engine"] == "qwen3-tts" and v["licence"] == "apache-2.0" and "Qwen3-TTS" in v["source_url"]


# ----------------------------------------------------------------------------- ACE-Step adapter
def test_acestep_command_and_pad_fallback(tmp_path, monkeypatch):
    root = tmp_path / "ACE-Step-1.5"
    root.mkdir()
    cfg = {"engines": {"music": {"default": "ace-step-1.5", "ace-step-1.5": {
        "root": str(root), "captions": {"calm": "calm pads, no vocals"}}}}}
    seen = {}
    monkeypatch.setattr(build.shutil, "which", lambda name: "/bin/uv" if name == "uv" else None)
    monkeypatch.setattr(build, "_stream", lambda cmd, log, cwd=None, env=None: seen.update(cmd=cmd, cwd=cwd))
    out = tmp_path / "music.wav"
    meta = build.Music()._acestep(ctx(cfg), {"mood": "calm", "seed": 123456}, 41.0, out, print)
    cmd = seen["cmd"]
    assert cmd[:4] == ["/bin/uv", "run", "--project", str(root)] and seen["cwd"] == root
    assert cmd[cmd.index("--caption") + 1] == "calm pads, no vocals"
    assert cmd[cmd.index("--duration") + 1] == "41.0" and cmd[cmd.index("--seed") + 1] == "23456"
    assert meta == {"engine": "ace-step-1.5", "mood": "calm", "seconds": 41.0}
    cfg["engines"]["music"]["ace-step-1.5"]["root"] = str(tmp_path / "missing")
    with pytest.raises(RuntimeError, match="checkout not found"):
        build.Music()._acestep(ctx(cfg), {"mood": "calm", "seed": 1}, 5.0, out, print)


def test_acestep_bed_script_drives_the_inference_api(tmp_path, monkeypatch, capsys):
    got = {}

    class Handler:
        def initialize_service(self, **kw):
            got["dit"] = kw

    class LLM:
        def initialize(self, **kw):
            raise RuntimeError("no LM weights")

    class Params:
        def __init__(self, **kw):
            got["params"] = kw

    class Cfg:
        def __init__(self, **kw):
            got["config"] = kw

    made = tmp_path / "gen.wav"
    made.write_bytes(b"RIFF")

    def generate_music(dit, llm, params, config, save_dir):
        return types.SimpleNamespace(success=True, error=None, audios=[{"path": str(made), "params": {"seed": 9}}])

    pkg = types.ModuleType("acestep")
    mods = {"acestep": pkg,
            "acestep.handler": types.SimpleNamespace(AceStepHandler=Handler),
            "acestep.inference": types.SimpleNamespace(GenerationConfig=Cfg, GenerationParams=Params,
                                                       generate_music=generate_music),
            "acestep.llm_inference": types.SimpleNamespace(LLMHandler=LLM)}
    for k, v in mods.items():
        monkeypatch.setitem(sys.modules, k, v)
    bed = _load("acestep_bed")
    out = tmp_path / "bed.wav"
    monkeypatch.setattr(sys, "argv", ["acestep_bed.py", "--root", str(tmp_path), "--caption", "calm",
                                      "--duration", "30", "--seed", "7", "--out", str(out)])
    bed.main()
    assert out.read_bytes() == b"RIFF"
    assert got["params"]["instrumental"] and got["params"]["lyrics"] == "[Instrumental]"
    assert got["params"]["thinking"] is False                  # LM failed to load: caption only
    assert got["config"]["seeds"] == [7] and not got["config"]["use_random_seed"]
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": True, "seed": 9, "path": str(out)}


# ----------------------------------------------------------------------------- generated SFX
def sfx_ctx(tmp_path, enabled=True, python=True):
    py = tmp_path / "moss-python.exe"
    if python:
        py.write_text("")
    return ctx({"engines": {"fx": {"generate": {"default": "moss-soundeffect-v2", "moss-soundeffect-v2": {
        "enabled": enabled, "python": str(py), "model": "OpenMOSS-Team/MOSS-SoundEffect-v2.0",
        "licence": "apache-2.0", "source_url": "https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0",
        "seconds": {"default": 1.5, "rise": 2.5}, "prompts": {"rise": "a rising swell"}}}}}})


def test_generated_sfx_is_made_once_with_a_licence_sidecar(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls = []

    def stream(cmd, log, cwd=None, env=None):
        calls.append(cmd)
        Path(cmd[cmd.index("--out") + 1]).write_bytes(b"RIFF")
    monkeypatch.setattr(build, "_stream", stream)
    c = sfx_ctx(tmp_path)
    p1 = build.Sfx()._generate(c, "rise", print)
    p2 = build.Sfx()._generate(c, "rise", print)
    assert p1 == p2 and len(calls) == 1
    cmd = calls[0]
    assert cmd[1].endswith("moss_sfx.py") and cmd[cmd.index("--seconds") + 1] == "2.5"
    side = json.loads(Path(p1 + ".licence.json").read_text(encoding="utf-8"))
    assert side["licence"] == "apache-2.0" and side["commercial_ok"] and "rise" in side["tags"]
    assert "library/sfx/generated/rise-" in Path(p1).as_posix()


def test_sfx_generation_steps_aside_when_off_or_unset(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(build, "_stream", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    assert build.Sfx()._generate(sfx_ctx(tmp_path, enabled=False), "rise", print) is None
    assert build.Sfx()._generate(sfx_ctx(tmp_path), "whoosh", print) is None          # no prompt for the tag
    assert build.Sfx()._generate(sfx_ctx(tmp_path, python=False), "rise", print) is None
    assert build.Sfx._generator(sfx_ctx(tmp_path, enabled=False)) is None


def test_failed_generation_falls_back_to_the_built_in_sound(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)

    def boom(cmd, log, cwd=None, env=None):
        raise RuntimeError("CUDA error: out of memory")
    monkeypatch.setattr(build, "_stream", boom)
    logs = []
    assert build.Sfx()._generate(sfx_ctx(tmp_path), "rise", logs.append) is None
    assert any("using the built-in sound" in m for m in logs)


def test_moss_and_qwen_are_apache_in_the_shipped_config():
    cfg = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))
    assert cfg["engines"]["voice"]["qwen3-tts"]["licence"] == "apache-2.0"
    m = cfg["engines"]["fx"]["generate"]
    assert m["default"] == "moss-soundeffect-v2" and m["moss-soundeffect-v2"]["licence"] == "apache-2.0"
    assert m["moss-soundeffect-v2"]["enabled"] is False          # off until the owner sets it up
    assert cfg["engines"]["voice"]["fallback"] is None
