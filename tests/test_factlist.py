"""Fact list gate (pipeline/brain/factlist.py): every number on screen or spoken comes from a sourced fact."""
import json

from brain import factlist as F

SCRIPT = {"language": "en", "title": "Speed of sound", "segments": [
    {"id": "s01", "narration": "Sound is about three times slower than you think.",
     "on_screen": ["343 m/s", "20 °C"], "visual": {"type": "number", "value": 343, "unit": "m/s", "label": "in air"}},
    {"id": "s02", "narration": "In 1807 Fourier showed it.", "visual": {"type": "timeline",
                                                                         "events": [{"at": "1807", "label": "Fourier"}]}},
    {"id": "s03", "narration": "Step 2 of 3.", "visual": {"type": "plot", "expr": "sin(343*x)", "x": [0, 10]}}]}


def fact(fid, value, quote, **kw):
    return {"id": fid, "claim": "c", "kind": kw.pop("kind", "number"), "value": value,
            "source": {"title": "T", "publisher": "P", "url": "https://example.org/a"}, "quote": quote,
            "read_on": "2026-12-16", **kw}


GOOD = {"facts": [fact("speed", 343, "about 343 metres per second in dry air at 20 °C", also=[20]),
                  fact("year", 1807, "In 1807 Fourier presented his memoir", kind="year"),
                  fact("who", "Fourier", "Joseph Fourier presented", kind="name", wrong_spellings=["Furier"])]}


def test_numbers_are_read_in_both_languages():
    assert [n["value"] for n in F.numbers_in("44,100 Hz and 1.5 dB")] == [44100, 1.5]
    assert [n["value"] for n in F.numbers_in("1.000 Hz y 343,5 m/s", "es")] == [1000, 343.5]
    assert F.parse_number("1 000", "es") == 1000


def test_small_counts_and_formulas_are_not_facts():
    where = {(m["segment"], m["where"]) for m in F.mentions(SCRIPT)}
    assert ("s03", "narration") not in where                             # "2 of 3": counts
    assert not any(w.startswith("visual.expr") or w.startswith("visual.x") for _, w in where)
    assert ("s01", "visual.value") in where and ("s02", "visual.events[0].at") in where


def test_a_full_fact_list_passes_and_says_which_segments_use_each_fact():
    errs, used = F.check(SCRIPT, GOOD)
    assert errs == []
    assert used["speed"] == ["s01"] and used["year"] == ["s02"] and "who" in used


def test_a_number_with_no_fact_is_an_error_that_says_where():
    errs, _ = F.check(SCRIPT, {"facts": GOOD["facts"][1:]})
    assert any(e.startswith("s01: 343 in on_screen[0]") for e in errs)


def test_no_fact_list_at_all_says_so_first():
    errs, _ = F.check(SCRIPT, None)
    assert errs[0].startswith("no factlist.json")


def test_maths_results_need_no_source():
    sc = {"segments": [{"id": "s01", "narration": "x", "on_screen": ["6 dB"]}]}
    errs, _ = F.check(sc, {"facts": []}, [{"value": 6, "computed": 6.0206}])
    assert errs == []


def test_each_fact_needs_url_quote_date_and_its_value_in_the_quote():
    bad = {"facts": [{"id": "a", "value": 343, "quote": "sound is fast", "source": {"url": "example.org"}},
                     fact("a", 99, "it is 98 here"), fact("d", 99, "it is 98 here", derived="99 = 98 rounded up"),
                     fact("n", "Fourier", "Laplace wrote", kind="name")]}
    errs = " | ".join(F.check_list(bad))
    assert "fact a: needs source.url" in errs and "fact a: needs read_on" in errs
    assert "value 343 is not in its quote" in errs and "fact a: id used twice" in errs
    assert "fact d:" not in errs                                         # derived, with how
    assert "name 'Fourier' is not in its quote" in errs


def test_a_wrong_spelling_of_a_name_is_caught():
    sc = {"segments": [{"id": "s01", "narration": "Furier was French.", "on_screen": []}]}
    errs, _ = F.check(sc, GOOD)
    assert any("should be spelled 'Fourier'" in e for e in errs)


def test_draft_lists_each_number_once_and_sources_md_quotes_them(tmp_path):
    d = F.draft(SCRIPT)
    vals = [f["value"] for f in d["facts"]]
    assert vals == [343, 20, 1807] and d["facts"][2]["kind"] == "year" and d["facts"][0]["used_in"] == ["s01"]
    md = F.sources_md(GOOD, {"speed": ["s01"]}, "Speed")
    assert "https://example.org/a" in md and "> about 343 metres" in md and "1807" not in md


def test_gate_writes_sources_next_to_the_script(tmp_path):
    (tmp_path / "script.en.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    assert F.gate(tmp_path, "en")["has_factlist"] is False
    (tmp_path / "factlist.json").write_text(json.dumps(GOOD), encoding="utf-8")
    res = F.gate(tmp_path, "en")
    assert res["ok"] and (tmp_path / "sources.en.md").exists()


def test_layout_numbers_of_3d_beats_are_not_facts_but_timeline_years_are():
    """Toolbox v2 scene/assembly beats place parts with at/size/points; those are not facts (Firebat merge)."""
    sc = {"language": "en", "segments": [
        {"id": "s01", "narration": "Inside the mic.", "visual": {
            "type": "assembly", "style": "toon",
            "parts": [{"id": "magnet", "shape": "cylinder", "size": [0.42, 0.42, 0.4], "at": [0, 0, -0.25],
                       "label": "magnet"}],
            "shots": [{"camera": "macro", "target": "magnet", "at": 0}],
            "moves": [{"part": "magnet", "do": "lift", "from": [0, 0, 0.1], "at": 0.05}]}},
        {"id": "s02", "narration": "A path.", "visual": {
            "type": "scene", "style": "2.5d",
            "items": [{"kind": "path", "points": [[-1, 0], [2, 1]], "at": [-0.8, 0.3], "size": 0.15,
                       "start": 0.3, "depth": 1, "from": 2, "to": 0}]}},
        {"id": "s03", "narration": "It began in 1807.", "visual": {
            "type": "timeline", "events": [{"at": "1807", "label": "first line"}]}},
        {"id": "s04", "narration": "A part.", "visual": {
            "type": "assembly", "parts": [{"id": "coil", "label": "coil, 1,200 turns"}]}},
    ]}
    found = [(m["segment"], m["where"]) for m in F.mentions(sc)]
    assert ("s03", "visual.events[0].at") in found and ("s03", "narration") in found
    assert ("s04", "visual.parts[0].label") in found          # a number in a label is still a fact
    assert not [w for s, w in found if s in ("s01", "s02")]
