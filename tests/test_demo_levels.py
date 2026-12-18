"""Level demos ("now twice the amplitude", "ten decibels higher") must reach the viewer as written.

Lesson 5 of Topic 1 played -18 dB, -12 dB and -8 dB versions of one tone at the same level: render_to
normalised each clip to -3 dBFS and the mix matched each to the voice."""
import json

import numpy as np

from core import audio
from sound import recipe as R

TONE = {"source": {"type": "osc", "wave": "sine", "freq": 440, "dur": 0.5}}


def _peak_db(path):
    x, _ = R.read_wav(path)
    return 20 * np.log10(np.abs(x).max())


def test_a_gain_step_keeps_its_level(tmp_path):
    quiet = {**TONE, "chain": [{"fx": "gain", "db": -18}]}
    loud = {**TONE, "chain": [{"fx": "gain", "db": -11.98}]}
    mq = R.render_to(quiet, tmp_path / "q.wav")
    R.render_to(loud, tmp_path / "l.wav")
    assert mq["level"] == "absolute"
    assert abs((_peak_db(tmp_path / "l.wav") - _peak_db(tmp_path / "q.wav")) - 6.02) < 0.1   # twice the amplitude


def test_other_demos_are_still_normalised(tmp_path):
    m = R.render_to(TONE, tmp_path / "t.wav")
    assert "level" not in m and abs(_peak_db(tmp_path / "t.wav") + 3.0) < 0.05
    assert not R.keeps_level(TONE) and R.keeps_level({"chain": [{"fx": "gain", "db": -3}]})


def test_a_loud_gain_step_is_kept_from_clipping(tmp_path):
    R.render_to({**TONE, "chain": [{"fx": "gain", "db": 12}]}, tmp_path / "hot.wav")
    assert _peak_db(tmp_path / "hot.wav") <= -0.99


def test_the_mix_knows_which_demos_keep_their_level(tmp_path):
    (tmp_path / "s05.json").write_text(json.dumps({"seconds": 2, "level": "absolute"}))
    (tmp_path / "s06.json").write_text(json.dumps({"seconds": 2}))
    assert audio.absolute_demos(tmp_path, ["s05", "s06", "s07"]) == ["s05"]
    src = (audio.__file__ and open(audio.__file__, encoding="utf-8").read())
    assert "shared = v_lufs - 1.0 - max(" in src                 # one gain for every level demo of the lesson


def test_level_demos_share_one_screen_scale(tmp_path):
    for sid, db in (("s05", -24), ("s06", -18), ("s18", -14)):
        R.render_to({**TONE, "chain": [{"fx": "gain", "db": db - 3}]}, tmp_path / f"{sid}.wav")
    R.render_to(TONE, tmp_path / "s01.wav")                       # a normal demo: drawn as it is
    g = R.display_gain(tmp_path, "s05")
    assert g == R.display_gain(tmp_path, "s06") == R.display_gain(tmp_path, "s18")
    peak = lambda sid: float(np.abs(R.read_wav(tmp_path / f"{sid}.wav")[0]).max())   # noqa: E731
    assert abs(peak("s18") * g - 0.95) < 1e-6                     # the loudest nearly fills the panel
    assert abs(peak("s06") * g / (peak("s05") * g) - 2.0) < 0.01   # twice the amplitude stays twice as tall
    assert R.display_gain(tmp_path, "s01") == 1.0


def test_the_limiter_runs_oversampled():
    c = audio.limiter_chain(-1.5)
    assert c.startswith("aresample=192000,alimiter=limit=0.8414") and c.endswith("aresample=48000")


def test_true_peak_is_read_like_qa(monkeypatch):
    log = "[Parsed_ebur128_0] Summary:\n  True peak:\n    Peak:        0.1 dBFS\n"
    monkeypatch.setattr(audio, "_run", lambda cmd: log)
    assert audio.true_peak_of("ffmpeg", "x.mp4") == 0.1
    monkeypatch.setattr(audio, "_run", lambda cmd: "    Peak:       -inf dBFS\n")
    assert audio.true_peak_of("ffmpeg", "x.mp4") == -70.0


def test_the_mix_encodes_again_when_aac_overshoots():
    """The compressor lesson came out at +0.1 dBTP: the mix measures its own file and lowers the ceiling."""
    src = open(audio.__file__, encoding="utf-8").read()
    assert "over = true_peak_of(ffmpeg, tmp) - true_peak" in src and "ceiling -= over + 0.2" in src
