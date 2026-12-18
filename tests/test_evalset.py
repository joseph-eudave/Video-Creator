import json

from brain import evalset

GOLD = {"must_mention": {"en": [["double", "twice"]]}, "must_not": {"en": ["triples"]}}


def script(narr, **checks):
    return {"segments": [{"id": "s01", "narration": narr}], "checks": {"ok": True, "errors": [], **checks}}


def test_score_passes_a_clean_script():
    s = evalset.score(script("An octave up is twice the frequency."), "en", GOLD)
    assert s["pass"] and s["missing"] == [] and s["wrong"] == []


def test_score_catches_missing_ideas_wrong_claims_and_open_flags():
    assert evalset.score(script("An octave up triples it."), "en", GOLD)["wrong"] == ["triples"]
    assert evalset.score(script("An octave is a note."), "en", GOLD)["missing"] == ["double / twice"]
    assert not evalset.score(script("It doubles.", review_flags=1), "en", GOLD)["pass"]
    assert evalset.score(script("Sí, el doble."), "es", GOLD)["pass"]          # no list for es: nothing to miss


def test_summary_and_compare_with_the_last_run():
    rows = [{"pass": True, "flags_first": 2}, {"pass": False, "flags_open": 1}, {"pass": False, "error": "quota"}]
    s = evalset.summary(rows)
    assert s["passed"] == 1 and s["pass_rate"] == 0.33 and s["failed_to_write"] == 1 and s["flags_open"] == 1
    assert evalset.compare({"pass_rate": 0.5}, {"pass_rate": 0.33}) == ["pass_rate: 0.33 -> 0.5 (better)"]
    assert evalset.compare(s, None) == []


def test_golden_file_is_well_formed():
    g = json.loads(evalset.GOLDEN.read_text(encoding="utf-8"))
    ids = [x["id"] for x in g["lessons"]]
    assert len(ids) == len(set(ids)) >= 5
    for x in g["lessons"]:
        assert x["objective"] and isinstance(x["must_mention"], dict) and isinstance(x["must_not"], dict)
