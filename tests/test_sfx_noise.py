"""Generated sound effects that come out as full-scale noise are refused and made again (BUGS.md 2026-12-20:
Stable Audio 3 returned clipped white noise for every whoosh and pop of Topic 1, asked for 1.2 s and 0.6 s)."""

import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from core import build, config  # noqa: E402
from sound import sfx as proc  # noqa: E402
from sound import sfxcheck  # noqa: E402

SR = 44100


def _write(path: Path, x: np.ndarray, sr: int = SR) -> Path:
    pcm = (np.clip(np.atleast_2d(x), -1, 1) * 32767).astype("<i2").T.copy()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return path


def _noise_take(seconds=1.2, seed=0):
    """What the model returned: white noise driven past full scale and clamped, stereo."""
    return np.clip(np.random.default_rng(seed).normal(0, 1.2, (2, int(SR * seconds))), -1, 1)


def _good_takes():
    t = np.arange(int(SR * 1.0)) / SR
    impact = 0.9 * np.sin(2 * np.pi * 60 * t) * np.exp(-t * 6)
    return [impact, proc.whoosh(1.2), proc.pop(), proc.click(), proc.rise(), proc.impact()]


def test_model_lengths_are_whole_seconds():
    assert [sfxcheck.model_seconds(s) for s in (0.3, 0.6, 1.0, 1.2, 1.8, 2.0, 2.5)] == [1, 1, 1, 2, 2, 2, 3]


def test_finish_trims_to_the_wanted_length_with_a_fade():
    x = np.ones((2, SR * 2)) * 0.5
    y = sfxcheck.finish(x, SR, 1.2)
    assert y.shape == (2, int(SR * 1.2))
    assert y[0, -1] == 0 and y[0, 0] == 0.5                      # faded at the cut only
    assert sfxcheck.finish(x[:, :1000], SR, 1.2).shape == (2, 1000)   # never padded


def test_noise_takes_are_refused():
    for seed, secs in enumerate((0.6, 1.2, 1.8)):
        assert "clipped" in sfxcheck.broken(_noise_take(secs, seed), SR)
    loud = np.random.default_rng(1).normal(0, 0.35, (2, SR))      # loud flat noise that does not clip
    assert "noise" in sfxcheck.broken(loud, SR)


def test_real_effects_pass():
    for x in _good_takes():
        assert sfxcheck.broken(np.asarray(x), SR) is None


def test_broken_file(tmp_path):
    assert sfxcheck.broken_file(_write(tmp_path / "bad.wav", _noise_take())) is not None
    assert sfxcheck.broken_file(_write(tmp_path / "ok.wav", proc.whoosh(1.2))) is None
    (tmp_path / "junk.wav").write_bytes(b"not a wav")
    assert sfxcheck.broken_file(tmp_path / "junk.wav").startswith("unreadable")


def _ctx(tmp_path):
    py = tmp_path / "py.exe"
    py.write_text("", encoding="utf-8")
    g = {"default": "stable-audio-3-small-sfx",
         "stable-audio-3-small-sfx": {"enabled": True, "python": str(py), "model": "small-sfx", "takes": 4,
                                      "licence": "stable-audio-community", "prompts": {"whoosh": "a whoosh"}}}
    return type("C", (), {"cfg": {"engines": {"fx": {"generate": g}}}})()


def _engine(calls, noise):
    def stream(cmd, log, cwd=None, env=None):
        calls.append(cmd)
        for j in json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8")):
            _write(Path(j["out"]), _noise_take() if noise else proc.whoosh(1.2))
    return stream


def test_noise_takes_are_not_used_and_cached_noise_is_made_again(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls, logs = [], []
    monkeypatch.setattr(build, "_stream", _engine(calls, noise=True))
    c = _ctx(tmp_path)
    assert build.Sfx().generate_takes(c, {"whoosh": 2}, logs.append, salt="01-x") == {}
    assert any("unusable" in m for m in logs)
    # the noise files from before the fix are still in the cache: the next build makes them again
    monkeypatch.setattr(build, "_stream", _engine(calls, noise=False))
    got = build.Sfx().generate_takes(c, {"whoosh": 2}, logs.append, salt="01-x")["whoosh"]
    assert len(calls) == 2 and len(got) == 2
    assert all(sfxcheck.broken_file(Path(p)) is None for p in got)
    assert all(Path(p + ".licence.json").exists() for p in got)
