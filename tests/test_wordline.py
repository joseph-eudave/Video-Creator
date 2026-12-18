"""Word timeline and on_word cues (pipeline/core/wordline.py)."""
import json

from core import wordline as W

SCRIPT = {"segments": [
    {"id": "s01", "narration": "Helium makes your voice sound higher.", "sfx": {"tag": "pop", "on_word": "higher"}},
    {"id": "s02", "narration": "The low pass filter cuts the treble.",
     "visual": {"type": "statement", "text": "low pass", "on_word": "low pass"}}]}
TIMING = {"lead_in_s": 0.15, "segments": [{"id": "s01", "start_s": 0.0, "speech_s": 2.0},
                                          {"id": "s02", "start_s": 2.5, "speech_s": 2.0}]}
HEARD = {"s01": [("Helium", 0.0, 0.4), ("makes", 0.4, 0.6), ("your", 0.6, 0.8), ("voice", 0.8, 1.1),
                 ("sound", 1.1, 1.4), ("higher", 1.4, 1.9)],
         "s02": [("The", 0.0, 0.1), ("low", 0.1, 0.3), ("pass", 0.3, 0.6), ("filter", 0.6, 1.0), ("cuts", 1.0, 1.3),
                 ("treble", 1.5, 1.9)]}


def test_heard_words_land_in_video_time_and_gaps_are_filled():
    tl = W.build(SCRIPT, TIMING, HEARD)
    s2 = [w for w in tl["words"] if w["segment"] == "s02"]
    assert tl["engine"] == "faster-whisper"
    assert s2[1]["word"] == "low" and s2[1]["start_s"] == 2.75 and s2[1]["source"] == "asr"
    the = s2[5]                                                          # "the" before treble was not heard
    assert the["source"] == "between" and s2[4]["end_s"] <= the["start_s"] <= s2[6]["start_s"]


def test_without_asr_words_are_placed_by_length():
    tl = W.build(SCRIPT, TIMING, None)
    assert tl["engine"] == "estimate" and all(w["source"] == "estimate" for w in tl["words"])
    s1 = [w for w in tl["words"] if w["segment"] == "s01"]
    assert s1[0]["start_s"] == 0.15 and abs(s1[-1]["end_s"] - 2.15) < 0.01


def test_find_matches_several_words_and_ignores_accents_and_case():
    tl = W.build(SCRIPT, TIMING, HEARD)
    hit = W.find(tl, "s02", "Low Pass")
    assert hit["start_s"] == 2.75 and hit["end_s"] == 3.25
    es = W.build({"segments": [{"id": "s01", "narration": "La canción más rápida."}]},
                 {"segments": [{"id": "s01", "start_s": 0, "speech_s": 2}]}, None)
    assert W.find(es, "s01", "cancion") and W.find(es, "s01", "MAS")
    assert W.find(tl, "s01", "helium", nth=2) is None


def test_script_check_wants_the_word_in_its_own_line():
    assert W.check_script(SCRIPT) == []
    bad = json.loads(json.dumps(SCRIPT))
    bad["segments"][0]["sfx"]["on_word"] = "treble"
    assert W.check_script(bad) == ["s01: sfx cue on_word 'treble' is not in this line's narration"]


def test_built_check_flags_a_cue_on_a_word_the_narrator_did_not_say():
    heard = {"s01": HEARD["s01"][:5] + [("hire", 1.4, 1.9)], "s02": HEARD["s02"]}
    errs, placed = W.check_built(SCRIPT, W.build(SCRIPT, TIMING, heard))
    assert len(placed) == 2 and errs and "did not clearly say 'higher'" in errs[0]
    errs, placed = W.check_built(SCRIPT, W.build(SCRIPT, TIMING, HEARD))
    assert errs == [] and placed[0]["at_s"] == 1.55


def test_words_json_is_remade_only_when_takes_or_timing_change(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(W, "asr_words", lambda wav, lang: calls.append(wav) or HEARD.get(wav.stem))
    wavs = {}
    for sid in ("s01", "s02"):
        (tmp_path / f"{sid}.wav").write_bytes(b"x")
        wavs[sid] = tmp_path / f"{sid}.wav"
    W.ensure(tmp_path, SCRIPT, TIMING, wavs, "en")
    W.ensure(tmp_path, SCRIPT, TIMING, wavs, "en")
    assert len(calls) == 2                                               # second call read words.json
    t2 = json.loads(json.dumps(TIMING))
    t2["segments"][1]["start_s"] = 3.0
    tl = W.ensure(tmp_path, SCRIPT, t2, wavs, "en")
    assert len(calls) == 4 and W.find(tl, "s02", "low")["start_s"] == 3.25
