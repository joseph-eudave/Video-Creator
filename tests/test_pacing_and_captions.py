"""Pictures change often (a word limit per segment) and burned captions show a few words at a time."""
from brain import prompts, validate
from core import captions

RULES = {"max_sentence_words": 20, "max_segment_words": {"en": 16, "es": 20}}
LONG = "The network checks every payment. Thousands of computers keep the same copy of the ledger all day long."


def sc(text, **seg):
    return {"title": "t", "segments": [{"id": "s01", "narration": text, **seg}]}


def test_a_long_segment_must_be_split():
    errs = validate.check(sc(LONG), "en", RULES)["errors"]
    assert any("s01: 18 words in one segment (max 16)" in e for e in errs)
    assert not any("in one segment" in e for e in validate.check(sc(LONG), "es", RULES)["errors"])     # es: 20
    assert not any("in one segment" in e for e in validate.check(sc(LONG, demo={"source": {}}), "en", RULES)["errors"])
    assert not any("in one segment" in e for e in validate.check(sc(LONG), "en", {"max_sentence_words": 20})["errors"])


def test_writer_prompt_asks_for_enough_short_segments():
    p = prompts.write_en({"id": "l1"}, "md", 160, 2.7, "short", {})
    assert "8 to 16 spoken words" in p and "at least 10 segments" in p and "3 to 6 segments" not in p


def test_scene_cues_are_short_timed_and_inside_their_segment():
    script = {"segments": [{"id": "s01", "narration": "Bitcoin is a shared ledger."},
                           {"id": "s02", "narration": LONG}]}
    timing = {"lead_in_s": 0.15, "segments": [
        {"id": "s01", "start_s": 0.0, "speech_s": 2.0, "fit_s": 2.6},
        {"id": "s02", "start_s": 2.6, "speech_s": 7.0, "fit_s": 7.6}]}
    cues = captions.scene_cues(timing, script, 26, 1)
    assert cues["s01"] == [(0.0, "Bitcoin is a"), (1.125, "shared ledger.")]
    s2 = cues["s02"]
    assert len(s2) >= 4 and s2[0][0] == 0.0
    assert all(b[0] > a[0] for a, b in zip(s2, s2[1:])) and all(at < 7.6 for at, _ in s2)
    assert all(len(t) <= 26 and "\n" not in t for _, t in s2)
    assert " ".join(t for _, t in s2) == LONG


def test_scene_cues_without_timing_use_the_script_durations():
    script = {"segments": [{"id": "s01", "narration": LONG, "duration_s": 7}]}
    cues = captions.scene_cues(None, script, 26, 1)["s01"]
    assert cues[0][0] == 0.0 and len(cues) >= 4 and cues[-1][0] < 7
