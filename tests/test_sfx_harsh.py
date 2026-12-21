"""Generated sound effects that are clean but harsh (shrill highs, a piercing ringing tone) are caught and made
again (BUGS.md 2026-12-20: the Stable Audio 3 test chime passed the noise and clipping checks but sounded harsh;
90 % of its energy sat above 8 kHz, a 12.6 kHz partial held 48 % on its own)."""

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


def _bell(partials, seconds=1.8, decay=3.0):
    """A struck bell: decaying sine partials [(Hz, amplitude)], stereo, peak -6 dBFS."""
    t = np.arange(int(SR * seconds)) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in partials) * np.exp(-t * decay)
    x = 0.5 * x / np.max(np.abs(x))
    return np.vstack([x, x])


def _harsh_chime():
    """Like the test chime: strongest partial at 12.6 kHz, others at 8.4 and 4.1 kHz."""
    return _bell([(12575, 1.0), (8416, 0.5), (4134, 0.2)])


def _warm_chime():
    """Like the new prompts' takes: a 2 kHz bell with weak overtones."""
    return _bell([(2007, 1.0), (4014, 0.15), (6021, 0.05)])


def _airy_rise(seconds=2.5, seed=0):
    """A rising noise sweep with a fair amount of highs, as the configured rise prompts make (~30 % above 8 kHz)."""
    n = int(SR * seconds)
    w = np.random.default_rng(seed).normal(0, 1, n)
    spec = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1.0 / np.sqrt(1.0 + (f / 6000.0) ** 2)
    x = np.fft.irfft(spec, n) * np.linspace(0, 1, n) ** 2
    x = 0.4 * x / np.max(np.abs(x))
    return np.vstack([x, x])


def test_the_harsh_chime_is_caught():
    why = sfxcheck.harsh(_harsh_chime(), SR, "chime")
    assert why and "8 kHz" in why
    assert sfxcheck.broken(_harsh_chime(), SR) is None          # the old checks let it through
    assert sfxcheck.harsh(_harsh_chime(), SR) is not None      # caught whatever the tag


def test_a_piercing_ringing_tone_is_caught():
    # little energy above 8 kHz overall, but one 7 kHz tone holds a big share
    x = _bell([(1500, 1.0), (7000, 0.6)])
    assert "ringing" in sfxcheck.harsh(x, SR, "pop")


def test_warm_chime_and_real_effects_pass():
    assert sfxcheck.harsh(_warm_chime(), SR, "chime") is None
    for tag, x in [("whoosh", proc.whoosh(1.2)), ("pop", proc.pop()), ("click", proc.click()),
                   ("rise", proc.rise()), ("impact", proc.impact()), ("rise", _airy_rise())]:
        assert sfxcheck.harsh(np.asarray(x), SR, tag) is None, tag


def test_chime_limit_is_stricter_than_the_default():
    n = int(SR * 1.8)                                             # a 2 kHz bell plus airy hiss above 8 kHz
    spec = np.fft.rfft(np.random.default_rng(3).normal(0, 1, n))
    spec[np.fft.rfftfreq(n, 1 / SR) < 8000] = 0
    hiss = np.fft.irfft(spec, n) * np.exp(-np.arange(n) / SR * 3.0)
    bell = _warm_chime()[0]
    hiss *= 0.6 * np.sqrt(np.sum(bell ** 2) / np.sum(hiss ** 2))  # about a quarter of the energy above 8 kHz
    x = np.vstack([bell + hiss, bell + hiss])
    assert sfxcheck.harsh(x, SR, "whoosh") is None
    assert sfxcheck.harsh(x, SR, "chime") is not None


def test_soften_tames_the_highs_and_keeps_the_mids():
    x = _bell([(1000, 1.0), (12000, 1.0)], decay=0.0, seconds=1.0)
    y = sfxcheck.soften(x, SR)
    assert y.shape == x.shape

    def level(z, hz):
        s = np.abs(np.fft.rfft(z[0]))
        return s[int(round(hz * z.shape[-1] / SR))]

    assert abs(20 * np.log10(level(y, 1000) / level(x, 1000))) < 0.1      # mids untouched
    assert 20 * np.log10(level(y, 12000) / level(x, 12000)) < -8          # highs down by about 10 dB


def test_harsh_file(tmp_path):
    assert sfxcheck.harsh_file(_write(tmp_path / "c.wav", _harsh_chime()), "chime") is not None
    assert sfxcheck.harsh_file(_write(tmp_path / "w.wav", _warm_chime()), "chime") is None
    (tmp_path / "junk.wav").write_bytes(b"not a wav")
    assert sfxcheck.harsh_file(tmp_path / "junk.wav", "chime") is None    # broken_file() reports it


def _ctx(tmp_path):
    py = tmp_path / "py.exe"
    py.write_text("", encoding="utf-8")
    g = {"default": "stable-audio-3-small-sfx",
         "stable-audio-3-small-sfx": {"enabled": True, "python": str(py), "model": "small-sfx", "takes": 4,
                                      "licence": "stable-audio-community", "prompts": {"chime": "a chime"}}}
    return type("C", (), {"cfg": {"engines": {"fx": {"generate": g}}}})()


def _engine(calls, harsh):
    def stream(cmd, log, cwd=None, env=None):
        calls.append(cmd)
        for j in json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8")):
            assert j["tag"] == "chime"                              # the engine gets the tag for its own check
            _write(Path(j["out"]), _harsh_chime() if harsh else _warm_chime())
    return stream


def test_harsh_takes_are_not_used_and_cached_harsh_takes_are_made_again(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    calls, logs = [], []
    monkeypatch.setattr(build, "_stream", _engine(calls, harsh=True))
    c = _ctx(tmp_path)
    assert build.Sfx().generate_takes(c, {"chime": 2}, logs.append, salt="01-x") == {}
    assert any("harsh" in m for m in logs)
    monkeypatch.setattr(build, "_stream", _engine(calls, harsh=False))
    got = build.Sfx().generate_takes(c, {"chime": 2}, logs.append, salt="01-x")["chime"]
    assert len(calls) == 2 and len(got) == 2
    assert all(sfxcheck.harsh_file(Path(p), "chime") is None for p in got)


def test_chime_config_uses_mid_prompts_and_a_level_trim():
    cfg = config.load()
    g = cfg["engines"]["fx"]["generate"]["stable-audio-3-small-sfx"]
    assert all("bright" not in p for p in g["prompts"]["chime"])
    assert float(g.get("cfg_scale", 1.0)) == 1.0
    assert cfg["audio"]["sfx"]["tag_db"]["chime"] < 0
