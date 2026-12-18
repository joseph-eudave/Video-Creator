"""Sound-effect variety (pipeline/sound/variety.py) and the SFX licence records. No GPU, network or model."""
import json
import sys
import wave
from pathlib import Path

import numpy as np

from core import build, config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from sound import variety  # noqa: E402


def _tone(seconds=0.5, sr=48000, ch=1):
    t = np.arange(int(sr * seconds)) / sr
    x = 0.6 * np.sin(2 * np.pi * 330 * t) * np.exp(-t * 3)
    return np.vstack([x] * ch), sr


def _write(path, x, sr):
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.atleast_2d(x) * 32767).astype("<i2").T.copy()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def test_take_seeds_are_stable_per_lesson_and_differ_between_lessons():
    assert variety.take_seed("01-a", "whoosh", 0) == variety.take_seed("01-a", "whoosh", 0)
    seeds = {variety.take_seed("01-a", "whoosh", k) for k in range(10)}
    assert len(seeds) == 10
    assert variety.take_seed("01-a", "whoosh", 0) != variety.take_seed("02-b", "whoosh", 0)
    assert 0 <= variety.take_seed("x", "y", 3) < 2 ** 31


def test_a_variation_is_close_to_the_source_but_not_the_same():
    x, sr = _tone(ch=2)
    peak = float(np.max(np.abs(x)))
    for seed in range(20):
        y = variety.vary_array(x, sr, seed)
        assert y.shape[0] == 2                                            # stereo stays stereo
        ratio = y.shape[1] / x.shape[1]
        assert 2 ** (-variety.PITCH_SEMITONES / 12) - 0.01 <= ratio <= 2 ** (variety.PITCH_SEMITONES / 12) + 0.01
        db = 20 * np.log10(float(np.max(np.abs(y))) / peak)
        assert abs(db) <= variety.GAIN_DB + 0.1                           # same level, give or take 1.5 dB
        assert not np.allclose(y[:, :1000], x[:, :1000])                 # but audibly another take
    assert np.allclose(variety.vary_array(x, sr, 5), variety.vary_array(x, sr, 5))    # repeatable


def test_vary_writes_a_wav_with_the_sources_licence(tmp_path):
    x, sr = _tone()
    src = tmp_path / "lib" / "whoosh.wav"
    _write(src, x, sr)
    (tmp_path / "lib" / "whoosh.wav.licence.json").write_text(json.dumps(
        {"licence": "stable-audio-community", "commercial_ok": True, "credit_line": "Powered by Stability AI",
         "attribution_required": False}), encoding="utf-8")
    out = variety.vary(src, tmp_path / "build" / "whoosh-v01.wav", seed=42)
    with wave.open(str(out)) as w:
        assert w.getframerate() == sr and w.getnframes() > 0
    side = json.loads((tmp_path / "build" / "whoosh-v01.wav.licence.json").read_text(encoding="utf-8"))
    assert side["licence"] == "stable-audio-community" and side["variation_seed"] == 42
    assert side["variation_of"].endswith("whoosh.wav") and side["attribution_required"] is False
    hint = variety.vary(src, tmp_path / "b2" / "v.wav", 1, licence={"licence": "cc0"})   # own sidecar wins
    assert json.loads(Path(str(hint) + ".licence.json").read_text(encoding="utf-8"))["licence"] == "stable-audio-community"
    bare = tmp_path / "bare.wav"
    _write(bare, x, sr)
    v = variety.vary(bare, tmp_path / "b3" / "v.wav", 2, licence={"licence": "cc0", "commercial_ok": True})
    assert json.loads(Path(str(v) + ".licence.json").read_text(encoding="utf-8"))["licence"] == "cc0"
    v = variety.vary(bare, tmp_path / "b4" / "v.wav", 3)                 # own sound, no licence: no sidecar
    assert not Path(str(v) + ".licence.json").exists()


def test_occurrences_never_repeat_a_file_and_neighbours_differ():
    pool = ["a.wav", "b.wav", "c.wav"]
    plan = variety.plan_occurrences(pool, 10, "01-x", "whoosh")
    assert len(plan) == 10
    assert len(set(plan)) == 10                                           # (source, seed) pairs all different
    assert sorted(p for p, s in plan[:3]) == pool and all(s is None for _, s in plan[:3])
    assert all(s is not None for _, s in plan[3:])                        # then variations with fresh seeds
    assert all(plan[i][0] != plan[i + 1][0] for i in range(9))
    one = variety.plan_occurrences(["only.wav"], 4, "01-x", "pop")
    assert len({s for _, s in one}) == 4
    assert variety.plan_occurrences([], 3, "x", "y") == []
    orders = {tuple(p for p, _ in variety.plan_occurrences(pool, 3, f"{i:02d}-x", "whoosh")) for i in range(12)}
    assert len(orders) > 1                                                # the order changes between lessons


def test_engine_scripts_read_a_jobs_file(tmp_path):
    sys.path.insert(0, str(ROOT / "pipeline" / "engines"))
    import argparse

    import sa3_sfx
    jf = tmp_path / "jobs.json"
    jf.write_text(json.dumps([{"prompt": "a pop", "seconds": 0.6, "seed": 3, "out": "x.wav"}]), encoding="utf-8")
    assert sa3_sfx._jobs(argparse.Namespace(jobs=str(jf), prompt=None, out=None, seconds=1.5, seed=7))[0]["seed"] == 3
    one = sa3_sfx._jobs(argparse.Namespace(jobs=None, prompt="a click", out="c.wav", seconds=0.5, seed=9))
    assert one == [{"prompt": "a click", "seconds": 0.5, "seed": 9, "out": "c.wav"}]


def _records(tmp_path, monkeypatch, paths):
    d = tmp_path / "01-x"
    (d / "build" / "en").mkdir(parents=True, exist_ok=True)
    (d / "script.en.json").write_text(json.dumps({"segments": [{"id": "s01", "narration": "A."}]}), encoding="utf-8")
    L = build.Lesson("01-x", d, {})
    (L.build_dir("en") / "sfx.json").write_text(json.dumps([{"path": str(p)} for p in paths]), encoding="utf-8")
    seen = {}

    def check(project):
        seen["recs"] = json.loads((Path(project) / "licences.json").read_text(encoding="utf-8"))["records"]
        return {"ok": 1, "fail": 0, "exit_code": 0, "records": len(seen["recs"]), "denied": []}
    monkeypatch.setattr(build.licence_gate, "check", check)
    monkeypatch.setattr(build.config, "ROOT", tmp_path)
    cfg = {"engines": {"voice": {"default": "drama3", "fallback": None, "drama3": {"licence": "x"}}}}
    build.STAGE_OBJS["licence"].run(build.Ctx(cfg, Path("."), {}, ["en"]), L, "en", print)
    return {r["path"]: r for r in seen["recs"]}


def test_a_variation_in_the_build_folder_keeps_its_licence_and_the_credit_stays_off_by_default(tmp_path, monkeypatch):
    x, sr = _tone()
    var = tmp_path / "01-x" / "build" / "en" / "sfx" / "whoosh-v03-12345.wav"
    _write(var, x, sr)
    side = {"licence": "stable-audio-community", "commercial_ok": True, "engine": "stable-audio-3-small-sfx",
            "source_url": "https://huggingface.co/stabilityai/stable-audio-3-small-sfx",
            "credit_line": "Powered by Stability AI", "attribution_required": False}
    Path(str(var) + ".licence.json").write_text(json.dumps(side), encoding="utf-8")
    own = tmp_path / "01-x" / "build" / "en" / "sfx" / "whoosh.wav"
    _write(own, x, sr)
    recs = _records(tmp_path, monkeypatch, [var, own])
    assert recs[str(var)]["licence"] == "stable-audio-community"            # not mislabelled as own synthesis
    assert "credit_line" not in recs[str(var)]                              # credit lives on sinwav.es, not here
    assert recs[str(own)]["licence"] == "own-synthesis"
    side["attribution_required"] = True                                     # credit_in_description: true
    Path(str(var) + ".licence.json").write_text(json.dumps(side), encoding="utf-8")
    r = _records(tmp_path, monkeypatch, [var])[str(var)]
    assert r["credit_line"] == "Powered by Stability AI" and r["attribution_required"] is True


def test_the_licence_gate_wants_the_credit_line_only_when_attribution_is_required(tmp_path):
    import licence
    rec = {"path": "a.wav", "licence": "stable-audio-community", "commercial_ok": True, "source_url": "https://x",
           "attribution_required": True, "credit_line": ""}
    (tmp_path / "licences.json").write_text(json.dumps({"records": [rec]}), encoding="utf-8")
    assert licence.check(str(tmp_path))["exit_code"] != 0               # asked for a credit but none given
    rec["credit_line"] = "Powered by Stability AI"
    (tmp_path / "licences.json").write_text(json.dumps({"records": [rec]}), encoding="utf-8")
    assert licence.check(str(tmp_path))["exit_code"] == 0               # opted in: Stable Audio passes
    assert config.ROOT.exists()


def test_vc_sfx_tries_a_prompt_without_touching_the_config(tmp_path, monkeypatch, capsys):
    import vc
    py = tmp_path / "py.exe"
    py.write_text("")
    cfg = {"engines": {"fx": {"generate": {"default": "stable-audio-3-small-sfx", "stable-audio-3-small-sfx": {
        "enabled": True, "python": str(py), "licence": "stable-audio-community", "prompts": {"whoosh": "x"}}}}}}
    monkeypatch.setattr(config, "load", lambda *a, **k: json.loads(json.dumps(cfg)))
    monkeypatch.setattr(config, "ROOT", tmp_path)
    seen = []

    def stream(cmd, log, cwd=None, env=None):
        for j in json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8")):
            seen.append(j["prompt"])
            x, sr = _tone(0.2)
            _write(Path(j["out"]), x, sr)
    monkeypatch.setattr(build, "_stream", stream)
    import argparse
    assert vc.cmd_sfx(argparse.Namespace(tag="whoosh", takes=2, prompt="a deep swish", salt="t")) == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert out["ok"] and len(out["takes"]) == 2 and seen == ["a deep swish"] * 2
    assert cfg["engines"]["fx"]["generate"]["stable-audio-3-small-sfx"]["prompts"] == {"whoosh": "x"}
