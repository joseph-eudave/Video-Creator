"""Phase 4: voice engines (cache key, fallback, Qwen3-TTS adapter), ACE-Step adapter, generated SFX (Stable Audio 3)."""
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


def fb_cfg(tmp_path, python=True):
    cfg = voice_cfg(fallback="qwen3-tts")
    py = tmp_path / "qwen-python.exe"
    if python:
        py.write_text("")
    cfg["engines"]["voice"]["qwen3-tts"]["python"] = str(py)
    return cfg


def test_fallback_engine_voices_the_lesson_without_deleting_takes_first(tmp_path, monkeypatch):
    L = lesson(tmp_path)
    L.voice_dir("en").mkdir(parents=True)
    (L.voice_dir("en") / "s01.wav").write_bytes(b"drama3 take")      # made before Drama 3 failed
    calls = _fake_takes(monkeypatch, fail={"drama3"})
    logs = []
    st = build.Voice()._take(ctx(fb_cfg(tmp_path)), L, "en", logs.append, 123)
    assert [c[0] for c in calls] == ["drama3", "qwen3-tts"]
    assert st["engine"] == "qwen3-tts" and st["fallback_reason"] == "drama3 broke"
    assert (L.voice_dir("en") / "s01.wav").exists()      # the fallback re-voices it (its manifest key differs)
    assert any("fallback" in m for m in logs)


def test_a_fallback_that_cannot_start_keeps_the_drama3_takes_and_says_both(tmp_path, monkeypatch):
    L = lesson(tmp_path)
    L.voice_dir("en").mkdir(parents=True)
    (L.voice_dir("en") / "s01.wav").write_bytes(b"drama3 take")
    calls = _fake_takes(monkeypatch, fail={"drama3"})
    with pytest.raises(RuntimeError, match="drama3 broke.*qwen3-tts cannot start.*python not found"):
        build.Voice()._take(ctx(fb_cfg(tmp_path, python=False)), L, "en", print, 123)
    assert [c[0] for c in calls] == ["drama3"]
    assert (L.voice_dir("en") / "s01.wav").read_bytes() == b"drama3 take"


def test_a_passing_gpu_error_retries_drama3_before_the_fallback(tmp_path, monkeypatch):
    L = lesson(tmp_path)
    calls, slept = [], []

    def take_with(self, name, c, L, lang, log, seed):
        calls.append(name)
        if name == "drama3" and calls.count("drama3") == 1:
            raise RuntimeError("voice (drama3): batch failed (exit 1): CUDA error: out of memory")
        return {"ok": True, "generated": ["s01"]}
    monkeypatch.setattr(build.Voice, "_take_with", take_with)
    monkeypatch.setattr(build.time, "sleep", slept.append)
    st = build.Voice()._take(ctx(fb_cfg(tmp_path)), L, "en", print, 123)
    assert calls == ["drama3", "drama3"] and st["engine"] == "drama3" and slept == [30]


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
    import hashlib
    ah = hashlib.sha256(b"x").hexdigest()
    settings = json.dumps({"model": "Qwen/Qwen3-TTS-12Hz-1.7B-Base"}, sort_keys=True)
    q.write_manifest(out, {"s01": q.line_key("a", ah, settings), "s02": q.line_key("b", ah, settings)})
    rc = q.main(["--script", str(sf), "--out-dir", str(out), "--anchor", str(tmp_path / "a.wav"),
                 "--status", str(st)])
    assert rc == 0 and json.loads(st.read_text(encoding="utf-8"))["message"] == "nothing to voice"


def test_qwen3_revoices_edited_lines_and_lines_drama3_made(tmp_path):
    q = _load("qwen3_tts")
    out = tmp_path / "voice"
    out.mkdir()
    for sid in ("s01", "s02", "s03"):
        (out / f"{sid}.wav").write_bytes(b"x")
    script = {"segments": [{"id": "s01", "narration": "same"}, {"id": "s02", "narration": "edited"},
                           {"id": "s03", "narration": "drama"}]}
    keys = {"s01": q.line_key("same", "h", "{}"), "s02": q.line_key("edited", "h", "{}"),
            "s03": q.line_key("drama", "h", "{}")}
    q.write_manifest(out, {"s01": keys["s01"], "s02": q.line_key("old text", "h", "{}"),
                           "s03": "9f2c0e"})                     # a plain hash: Drama 3 made this take
    assert q.lines_to_voice(script, out, keys) == [("s02", "edited"), ("s03", "drama")]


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
    assert got["dit"]["offload_to_cpu"] is bed.small_gpu()    # 8 GB cards offload, or 240 s beds run out of VRAM
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": True, "seed": 9, "path": str(out)}


# ----------------------------------------------------------------------------- generated SFX
def _wav(path, seconds=0.3, freq=440.0, sr=48000):
    import wave

    import numpy as np
    t = np.arange(int(sr * seconds)) / sr
    x = (0.5 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 4) * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(x.tobytes())


def sfx_ctx(tmp_path, enabled=True, python=True, second=False, takes=4):
    """Stable Audio 3 as the generator; `second` adds a made-up second engine to test the fallback path."""
    py = tmp_path / "sa3-python.exe"
    if python:
        py.write_text("")
    spy = tmp_path / "other-python.exe"
    spy.write_text("")
    g = {"default": "stable-audio-3-small-sfx",
         "stable-audio-3-small-sfx": {
             "enabled": enabled, "python": str(py), "model": "small-sfx", "steps": 8, "cfg_scale": 1.0, "takes": takes,
             "licence": "stable-audio-community", "source_url": "https://huggingface.co/stabilityai/stable-audio-3-small-sfx",
             "credit_line": "Powered by Stability AI", "credit_in_description": False,
             "seconds": {"default": 1.5, "rise": 2.5},
             "prompts": {"rise": ["a rising swell", "a tense riser"], "whoosh": "a soft airy whoosh"}}}
    if second:
        g["fallback"] = "other-sfx"
        g["other-sfx"] = {"enabled": True, "python": str(spy), "script": "other_sfx.py", "licence": "cc0",
                          "source_url": "https://example.org/other", "prompts": {"rise": "a rising swell"}}
    return ctx({"engines": {"fx": {"generate": g}}})


def fake_engine(calls, fail=None):
    """Stands in for _stream: reads the jobs file and writes a small WAV per job (no GPU, no model)."""
    def stream(cmd, log, cwd=None, env=None):
        calls.append(cmd)
        if fail and Path(cmd[1]).name == fail:
            raise RuntimeError("CUDA error: out of memory")
        for j in json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8")):
            _wav(Path(j["out"]), freq=200 + j["seed"] % 900)
    return stream


def test_generated_sfx_takes_come_in_one_batch_with_a_licence_sidecar(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls = []
    monkeypatch.setattr(build, "_stream", fake_engine(calls))
    c = sfx_ctx(tmp_path)
    got = build.Sfx().generate_takes(c, {"rise": 3, "whoosh": 9}, print, salt="01-x")
    assert len(calls) == 1 and calls[0][1].endswith("sa3_sfx.py")          # one batch, model loads once
    cmd = calls[0]
    assert cmd[cmd.index("--model") + 1] == "small-sfx" and cmd[cmd.index("--steps") + 1] == "8"
    jobs = json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8"))
    assert len(got["rise"]) == 3 and len(got["whoosh"]) == 4                # takes cap: 4
    assert {j["prompt"] for j in jobs if j["tag"] == "rise"} == {"a rising swell", "a tense riser"}
    assert len({j["seed"] for j in jobs}) == len(jobs)                       # every take its own seed
    assert all("library/sfx/generated/" in Path(p).as_posix() for p in got["rise"] + got["whoosh"])
    side = json.loads(Path(got["rise"][0] + ".licence.json").read_text(encoding="utf-8"))
    assert side["licence"] == "stable-audio-community" and side["commercial_ok"] and "rise" in side["tags"]
    assert side["credit_line"] == "Powered by Stability AI" and side["attribution_required"] is False
    assert isinstance(side["seed"], int) and side["engine"] == "stable-audio-3-small-sfx"
    again = build.Sfx().generate_takes(c, {"rise": 3, "whoosh": 9}, print, salt="01-x")
    assert again == got and len(calls) == 1                                  # same lesson: reused, not remade


def test_each_lesson_gets_fresh_takes(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(build, "_stream", fake_engine([]))
    c = sfx_ctx(tmp_path)
    a = build.Sfx().generate_takes(c, {"whoosh": 2}, print, salt="01-a")["whoosh"]
    b = build.Sfx().generate_takes(c, {"whoosh": 2}, print, salt="02-b")["whoosh"]
    assert len(set(a)) == 2 and not set(a) & set(b)


def test_a_second_engine_takes_over_only_when_one_is_set(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls = []
    monkeypatch.setattr(build, "_stream", fake_engine(calls, fail="sa3_sfx.py"))
    logs = []
    got = build.Sfx().generate_takes(sfx_ctx(tmp_path, second=True), {"rise": 1}, logs.append, salt="y")
    assert [Path(c[1]).name for c in calls] == ["sa3_sfx.py", "other_sfx.py"] and got["rise"]
    assert any("stable-audio-3-small-sfx failed" in m for m in logs)
    calls.clear()
    assert build.Sfx().generate_takes(sfx_ctx(tmp_path), {"whoosh": 1}, print, salt="z") == {}
    assert [Path(c[1]).name for c in calls] == ["sa3_sfx.py"]              # no fallback set: nothing else runs
    assert [n for n, _ in build.Sfx._generators(sfx_ctx(tmp_path))] == ["stable-audio-3-small-sfx"]


def test_sfx_generation_steps_aside_when_off_or_unset(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(build, "_stream", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    assert build.Sfx()._generate(sfx_ctx(tmp_path, enabled=False), "rise", print) is None
    assert build.Sfx()._generate(sfx_ctx(tmp_path), "click", print) is None           # no prompt for the tag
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


def test_stable_audio_is_the_default_sfx_generator_in_the_shipped_config():
    cfg = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))
    assert cfg["engines"]["voice"]["qwen3-tts"]["licence"] == "apache-2.0"
    m = cfg["engines"]["fx"]["generate"]
    assert m["default"] == "stable-audio-3-small-sfx" and not m.get("fallback")
    assert not any("moss" in k.lower() for k in m)                # MOSS removed on 2026-12-16
    sa3 = m["stable-audio-3-small-sfx"]
    assert sa3["enabled"] is True and sa3["licence"] == "stable-audio-community"
    assert sa3["python"].startswith("{projects}/") and sa3["model"] == "small-sfx"
    assert sa3["credit_line"] == "Powered by Stability AI" and sa3["credit_in_description"] is False
    assert all(t in sa3["prompts"] for t in ("whoosh", "rise", "click", "pop", "impact", "chime"))
    assert not (ROOT / "pipeline" / "engines" / "moss_sfx.py").exists()
    assert cfg["engines"]["voice"]["fallback"] is None
    from licence import _denied_by_class
    assert not _denied_by_class(sa3["licence"])                   # opted in by the owner on 2026-12-06


def _sfx_lesson(tmp_path, monkeypatch, n=9, cues=None):
    sys.path.insert(0, str(ROOT / "pipeline"))
    from sound import sfxlib
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(sfxlib, "LIB", tmp_path / "library")
    monkeypatch.setattr(sfxlib, "INDEX", tmp_path / ".zwork" / "library-index.json")
    L = lesson(tmp_path, n)
    if cues:
        for lang in ("en", "es"):
            f = L.dir / f"script.{lang}.json"
            s = json.loads(f.read_text(encoding="utf-8"))
            for sid, cue in cues.items():
                next(x for x in s["segments"] if x["id"] == sid)["sfx"] = cue
            f.write_text(json.dumps(s), encoding="utf-8")
    b = L.build_dir("en")
    b.mkdir(parents=True, exist_ok=True)
    (b / "timing.json").write_text(json.dumps({"segments": [
        {"id": f"s{i:02d}", "start_s": 4.0 * (i - 1), "fit_s": 3.5} for i in range(1, n + 1)]}), encoding="utf-8")
    return L


def test_no_sound_file_plays_twice_in_one_video(tmp_path, monkeypatch):
    L = _sfx_lesson(tmp_path, monkeypatch, n=9, cues={"s03": "rise", "s06": ["pop", "rise"]})
    monkeypatch.setattr(build, "_stream", fake_engine([]))
    c = sfx_ctx(tmp_path, takes=3)
    c.cfg["audio"] = {"sfx": {"transitions": "whoosh", "rel_db": -14}}
    out = build.Sfx().run(c, L, "en", print)
    items = json.loads((L.build_dir("en") / "sfx.json").read_text(encoding="utf-8"))
    paths = [i["path"] for i in items]
    assert out["count"] == len(items) and len(set(paths)) == len(paths)       # every occurrence its own file
    whooshes = [i for i in items if i["tag"] == "whoosh"]
    assert len(whooshes) >= 5                                                 # more than the 1 generated take
    variations = [p for p in paths if "-v" in Path(p).name]
    assert variations and all(Path(p + ".licence.json").exists() for p in variations)
    side = json.loads(Path(variations[0] + ".licence.json").read_text(encoding="utf-8"))
    assert side["licence"] == "stable-audio-community" and side["variation_of"]
    assert {i["tag"] for i in items} == {"whoosh", "rise", "pop"}             # pop: built-in sound


def test_variety_off_keeps_one_sound_per_tag(tmp_path, monkeypatch):
    L = _sfx_lesson(tmp_path, monkeypatch, n=6)
    monkeypatch.setattr(build, "_stream", fake_engine([]))
    c = sfx_ctx(tmp_path)
    c.cfg["audio"] = {"sfx": {"transitions": "whoosh", "variety": False}}
    build.Sfx().run(c, L, "en", print)
    items = json.loads((L.build_dir("en") / "sfx.json").read_text(encoding="utf-8"))
    assert len(items) == 5 and len({i["path"] for i in items}) == 1


def test_without_any_generator_the_built_in_whoosh_still_varies(tmp_path, monkeypatch):
    L = _sfx_lesson(tmp_path, monkeypatch, n=8)
    monkeypatch.setattr(build, "_stream", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    c = sfx_ctx(tmp_path, enabled=False)
    build.Sfx().run(c, L, "en", print)
    items = json.loads((L.build_dir("en") / "sfx.json").read_text(encoding="utf-8"))
    assert len(items) == 7 and len({i["path"] for i in items}) == 7
    assert all("/library/" not in Path(i["path"]).as_posix() for i in items)


def test_library_sounds_join_the_pool_and_their_variations_keep_the_library_licence(tmp_path, monkeypatch):
    L = _sfx_lesson(tmp_path, monkeypatch, n=7)
    lib = tmp_path / "library"
    _wav(lib / "sfx" / "whooshes" / "air-01.wav", freq=300)
    (lib / "LICENCE.json").write_text(json.dumps({"licence": "cc0", "commercial_ok": True,
                                                  "source_url": "https://example.org/pack"}), encoding="utf-8")
    monkeypatch.setattr(build, "_stream", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    c = sfx_ctx(tmp_path, enabled=False)
    c.cfg["audio"] = {"sfx": {"transitions": "whoosh"}}
    build.Sfx().run(c, L, "en", print)
    items = json.loads((L.build_dir("en") / "sfx.json").read_text(encoding="utf-8"))
    paths = [i["path"] for i in items]
    assert len(set(paths)) == len(paths) == 6
    assert any(p.endswith("air-01.wav") for p in paths)
    var = [p for p in paths if "-v" in Path(p).name and Path(p + ".licence.json").exists()]
    assert var and json.loads(Path(var[0] + ".licence.json").read_text(encoding="utf-8"))["licence"] == "cc0"


def _licence_records(tmp_path, monkeypatch, sfx_paths):
    L = lesson(tmp_path, 1)
    b = L.build_dir("en")
    b.mkdir(parents=True, exist_ok=True)
    (b / "sfx.json").write_text(json.dumps([{"path": p} for p in sfx_paths]), encoding="utf-8")
    seen = {}

    def check(project):
        seen["recs"] = json.loads((Path(project) / "licences.json").read_text(encoding="utf-8"))["records"]
        return {"ok": 1, "fail": 0, "exit_code": 0, "records": len(seen["recs"]), "denied": []}
    monkeypatch.setattr(build.licence_gate, "check", check)
    monkeypatch.setattr(build.config, "ROOT", tmp_path)
    build.STAGE_OBJS["licence"].run(ctx(voice_cfg()), L, "en", print)
    return {r["path"]: r for r in seen["recs"]}


def test_a_generated_sound_without_its_licence_file_fails_the_gate(tmp_path, monkeypatch):
    gen = tmp_path / "library" / "sfx" / "generated" / "rise-abcd1234.wav"
    gen.parent.mkdir(parents=True)
    gen.write_bytes(b"RIFF")
    (tmp_path / "library" / "index.json").write_text(json.dumps({"files": [
        {"path": "sfx/generated/rise-abcd1234.wav", "licence": "royalty-free", "commercial_ok": True,
         "source_url": "local:library"}]}), encoding="utf-8")                 # indexed under the owner's declaration
    r = _licence_records(tmp_path, monkeypatch, [str(gen)])[str(gen)]
    assert r["commercial_ok"] is False and r["licence"] == "unknown"
    from licence import _denied_by_class
    assert _denied_by_class(r["licence"])
    gen.with_name(gen.name + ".licence.json").write_text(json.dumps(
        {"licence": "apache-2.0", "commercial_ok": True, "source_url": "https://example.org/generator"}), encoding="utf-8")
    r = _licence_records(tmp_path, monkeypatch, [str(gen)])[str(gen)]
    assert r["commercial_ok"] is True and r["licence"] == "apache-2.0"


def test_a_generated_sound_whose_licence_file_is_lost_is_made_again(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls = []
    monkeypatch.setattr(build, "_stream", fake_engine(calls))
    c = sfx_ctx(tmp_path)
    p = Path(build.Sfx()._generate(c, "rise", print, salt="01-x"))
    Path(str(p) + ".licence.json").unlink()
    assert Path(build.Sfx()._generate(c, "rise", print, salt="01-x")) == p and len(calls) == 2
    assert Path(str(p) + ".licence.json").exists()


def test_the_library_index_does_not_give_generated_sounds_the_owner_licence(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "pipeline"))
    from sound import sfxlib
    lib = tmp_path / "library"
    (lib / "sfx" / "generated").mkdir(parents=True)
    (lib / "LICENCE.json").write_text(json.dumps({"licence": "royalty-free", "commercial_ok": True}), encoding="utf-8")
    (lib / "sfx" / "generated" / "pop-1.wav").write_bytes(b"RIFF")
    (lib / "sfx" / "pop-own.wav").write_bytes(b"RIFF")
    monkeypatch.setattr(sfxlib, "LIB", lib)
    monkeypatch.setattr(sfxlib, "INDEX", tmp_path / ".zwork" / "library-index.json")   # never this PC's real index
    monkeypatch.setattr(sfxlib, "LEGACY_INDEX", lib / "index.json")
    monkeypatch.setattr(sfxlib, "_seconds", lambda f: 1.0)
    files = {r["path"]: r for r in sfxlib.build(log=lambda *_: None)["files"]}
    assert files["sfx/generated/pop-1.wav"]["commercial_ok"] is False
    assert files["sfx/pop-own.wav"]["commercial_ok"] is True


def test_a_stale_index_entry_whose_file_is_gone_is_never_picked(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "pipeline"))
    from sound import sfxlib
    lib = tmp_path / "library"
    (lib / "sfx").mkdir(parents=True)
    (lib / "sfx" / "pop-here.wav").write_bytes(b"RIFF")
    monkeypatch.setattr(sfxlib, "LIB", lib)
    rec = {"kind": "sfx", "commercial_ok": True, "seconds": 0.5, "tags": ["pop"]}
    idx = {"files": [dict(rec, path="sfx/pop-gone.wav"), dict(rec, path="sfx/pop-here.wav")]}
    assert [r["path"] for r in sfxlib.find("pop", idx=idx)] == ["sfx/pop-here.wav"]


# ----------------------------------------------------------------------------- lines that hear earlier lines
def test_each_line_hears_up_to_two_earlier_lines():
    segs = [{"id": "s01", "narration": "One."}, {"id": "s02", "narration": "Two."},
            {"id": "s03", "narration": ""}, {"id": "s04", "narration": "Four."}, {"id": "s05", "narration": "Five."}]
    plan = build._context_plan(segs, 2, 300)
    assert plan == {"s01": [], "s02": ["s01"], "s04": ["s01", "s02"], "s05": ["s02", "s04"]}
    assert build._context_plan(segs, 0, 300)["s05"] == []


def test_earlier_lines_stop_at_the_character_budget():
    segs = [{"id": "a", "narration": "x" * 200}, {"id": "b", "narration": "y" * 150}, {"id": "c", "narration": "z"},
            {"id": "d", "narration": "w"}]
    plan = build._context_plan(segs, 2, 300)
    assert plan["c"] == ["b"]                     # a + b would be 350 characters
    assert plan["d"] == ["b", "c"]
    assert build._context_plan([{"id": "a", "narration": "x" * 400}, {"id": "b", "narration": "y"}], 2, 300)["b"] == []


def test_drama3_command_writes_the_context_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(build.config, "IS_WINDOWS", True)
    L = lesson(tmp_path, 3)
    st = L.build_dir("en") / "logs" / "voice-status.json"
    st.parent.mkdir(parents=True)
    cfg = voice_cfg()
    _, d = build._voice_engine(ctx(cfg), "drama3")
    cmd = build.Voice._drama3_cmd(ctx(cfg), L, "en", d, 123, st)
    plan = json.loads(Path(cmd[cmd.index("-ContextFile") + 1]).read_text(encoding="utf-8"))
    assert plan == {"s01": [], "s02": ["s01"], "s03": ["s01", "s02"]}
    d["context"] = {"lines": 0}
    assert "-ContextFile" not in build.Voice._drama3_cmd(ctx(cfg), L, "en", d, 123, st)


def test_turning_context_on_or_off_re_voices_the_lesson(tmp_path):
    L = lesson(tmp_path)
    on, _, _ = build.STAGE_OBJS["voice"].plan(ctx(voice_cfg()), L, "en")
    cfg = voice_cfg()
    cfg["engines"]["voice"]["drama3"]["context"] = {"lines": 0}
    off, _, _ = build.STAGE_OBJS["voice"].plan(ctx(cfg), L, "en")
    assert on["context"] == {"lines": 2, "max_chars": 300} and off != on


def test_drama3_gpu_expert_cache_reaches_the_command_and_the_cache_key(tmp_path, monkeypatch):
    monkeypatch.setattr(build.config, "IS_WINDOWS", True)
    L = lesson(tmp_path)
    st = L.build_dir("en") / "logs" / "voice-status.json"
    st.parent.mkdir(parents=True)
    off_cfg = voice_cfg()
    off, _, _ = build.STAGE_OBJS["voice"].plan(ctx(off_cfg), L, "en")
    _, d = build._voice_engine(ctx(off_cfg), "drama3")
    cmd = build.Voice._drama3_cmd(ctx(off_cfg), L, "en", d, 123, st)
    assert "expert_cache" not in off and "-ExpertCacheSlots" not in cmd and "-PinExperts" not in cmd

    on_cfg = voice_cfg()
    on_cfg["engines"]["voice"]["drama3"].update(cpu_expert_layers=0, expert_cache={"enabled": True, "slots": 4, "pin": True})
    on, _, _ = build.STAGE_OBJS["voice"].plan(ctx(on_cfg), L, "en")
    assert on["expert_cache"] == {"slots": 8, "pin": True} and on != off      # slots clamped to audio.cpp's 8..256
    _, d = build._voice_engine(ctx(on_cfg), "drama3")
    cmd = build.Voice._drama3_cmd(ctx(on_cfg), L, "en", d, 123, st)
    assert cmd[cmd.index("-ExpertCacheSlots") + 1] == "8" and "-PinExperts" in cmd
    assert cmd[cmd.index("-CpuExpertLayers") + 1] == "0"

    on_cfg["engines"]["voice"]["drama3"]["expert_cache"]["pin"] = False
    _, d = build._voice_engine(ctx(on_cfg), "drama3")
    assert "-PinExperts" not in build.Voice._drama3_cmd(ctx(on_cfg), L, "en", d, 123, st)


def test_the_drama3_script_turns_the_expert_cache_into_session_options():
    ps = (ROOT / "pipeline" / "engines" / "drama3_voice.ps1").read_text(encoding="utf-8")
    assert "fish_drama3.disk_experts=true" in ps and "fish_drama3.expert_cache_size=$ExpertCacheSlots" in ps
    assert "fish_drama3.pin_experts=true" in ps and "[switch]$PinExperts" in ps


def test_the_drama3_script_sends_earlier_lines_as_previous_takes():
    ps = (ROOT / "pipeline" / "engines" / "drama3_voice.ps1").read_text(encoding="utf-8")
    assert "previous_takes_file" in ps and "--request-sequence" in ps and "--batch-text-dir" not in ps
    seq_calls = [ln for ln in ps.splitlines() if "--request-sequence" in ln and "Run-Cli" in ln]
    assert seq_calls and all("$single" not in ln and "$common" not in ln for ln in seq_calls)


def test_asr_log_names_the_real_reason(monkeypatch):
    from core import qa
    monkeypatch.setattr(qa, "_ASR", {})
    monkeypatch.setattr(qa, "_ASR_WHY", {})

    class WM:
        def __init__(self, *a, **k):
            raise OSError("couldn't connect to huggingface.co")
    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=WM))
    assert qa.asr_model("small") is None
    assert "installed" in qa.asr_missing("small") and "pip install" not in qa.asr_missing("small")
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    assert qa.asr_model("tiny") is None and "pip install faster-whisper" in qa.asr_missing("tiny")


def test_acestep_offloads_on_8gb_cards(monkeypatch):
    bed = _load("acestep_bed")
    for gb, want in ((8, True), (24, False)):
        props = types.SimpleNamespace(total_memory=gb * 2**30)
        cuda = types.SimpleNamespace(get_device_properties=lambda i, p=props: p)
        monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(cuda=cuda))
        assert bed.small_gpu() is want
