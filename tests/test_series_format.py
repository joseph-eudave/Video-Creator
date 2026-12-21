"""One recognisable format per series, new substance every time (research 2026-12-20, suggestion 4)."""
import json
from pathlib import Path

from brain import prompts, similarity, variation
from core import config

ROOT = Path(__file__).resolve().parents[1]


def series():
    return json.loads((ROOT / "config" / "series.json").read_text(encoding="utf-8-sig"))


def test_every_pillar_has_a_one_second_format_that_fixes_the_opening():
    s = series()
    for p in s["pillars"]:
        f = p["format"]
        assert f["name"] and f["one_second"], p["id"]
        assert {"hook_style", "layout", "pacing"} <= set(f), p["id"]
    assert s["default_format"]["one_second"]


def test_variation_only_varies_colour_and_music_now():
    cfg = config.load()
    assert set(cfg["variation"]["axes"]) == {"accent", "music_mood"}
    assert cfg["variation"]["fixed_by_series"] == ["hook_style", "layout", "pacing"]
    fmt = variation.series_format(series(), "filters")
    assert fmt["name"] == "One knob, before and after"
    assert variation.series_format(series(), None)["name"] == series()["default_format"]["name"]
    assert variation.series_format(series(), "nope")["name"] == series()["default_format"]["name"]


def test_series_lessons_share_the_opening_and_differ_in_colour(tmp_path):
    cfg = config.load()
    fmt = variation.series_format(series(), "filters")
    combos = variation.pick(cfg, tmp_path / "h.json", 4, seed=1)
    lessons = [variation.with_format(c, fmt) for c in combos]
    assert {(v["hook_style"], v["layout"], v["pacing"]) for v in lessons} == {("surprising_result", "split", "brisk")}
    assert all(set(v) == {"hook_style", "layout", "pacing", "accent", "music_mood"} for v in lessons)


def test_planner_and_writer_are_told_the_format():
    fmt = variation.series_format(series(), "space")
    p = prompts.plan({"topic": "reverb", "series_format": fmt}, "", 3, 3, 60)
    assert "SERIES FORMAT" in p and fmt["one_second"] in p and "substance" in p
    assert "SERIES FORMAT" not in prompts.plan({"topic": "reverb"}, "", 3, 3, 60)
    assert "series_format" in prompts.write_en({"id": "01-x"}, "", 150, 2.7, "", {})


def test_similar_summaries_are_caught_different_ones_are_not():
    a = "Turning the cutoff knob of a low-pass filter removes the high frequencies"
    assert similarity.score(a, "A low-pass filter's cutoff knob removes high frequencies above it") >= 0.6
    assert similarity.score(a, "Resonance boosts the frequencies right at the cutoff of a filter") < 0.6
    assert similarity.score("Un filtro pasa bajos quita las frecuencias altas",
                            "Un filtro pasa bajos elimina las frecuencias altas sobre el corte") >= 0.6
    assert similarity.score("", a) == 0.0


def test_plan_is_checked_against_the_last_20_published_and_itself(tmp_path):
    words = "tape tube vinyl ribbon condenser dynamic preamp mixer fader patchbay monitor headphone cable jack " \
            "plug sampler sequencer arpeggio vocoder theremin organ piano guitar drum cymbal".split()
    for i, w in enumerate(words):                              # 25 unrelated published lessons, oldest first
        similarity.record_published(tmp_path, "old", f"{i:02d}-x", f"How a {w} {w}s")
    similarity.record_published(tmp_path, "filters", "01-cutoff",
                                "Turning the cutoff knob of a low-pass filter removes the high frequencies")
    assert not similarity.record_published(tmp_path, "filters", "01-cutoff", "again")      # once per lesson
    pub = similarity.load(tmp_path)
    assert len(pub) == 26
    lessons = [{"id": "01-a", "summary": "A low-pass filter's cutoff knob removes high frequencies above it"},
               {"id": "02-b", "summary": "Resonance boosts the frequencies right at the cutoff"},
               {"id": "03-c", "summary": "Resonance boosts frequencies right at a filter's cutoff point"}]
    hits = similarity.check_plan(lessons, pub)
    assert hits[0][0]["lesson"] == "01-cutoff" and 1 not in hits
    assert hits[2][0]["topic"] == "this plan" and hits[2][0]["lesson"] == "02-b"
    old_only = [{"id": "x", "summary": "How a tape tapes"}]          # like the oldest, now out of the window
    assert similarity.check_plan(old_only, pub[:1]) and not similarity.check_plan(old_only, pub, window=20)


def test_scheduling_remembers_the_summary(tmp_path):
    from publish import postiz
    tdir = tmp_path / "topics" / "filters"
    f = tdir / "out" / "publish" / "01-cutoff-en" / "package.json"
    f.parent.mkdir(parents=True)
    (tdir / "plan.json").write_text(json.dumps({"lessons": [{"id": "01-cutoff", "summary": "Cutoff removes highs"}]}))
    old = postiz.ROOT
    postiz.ROOT = tmp_path
    try:
        postiz.remember_published(f, {"lesson": "01-cutoff"})
        postiz.remember_published(f, {"lesson": "01-cutoff"})
    finally:
        postiz.ROOT = old
    assert [e["summary"] for e in similarity.load(tmp_path)] == ["Cutoff removes highs"]
