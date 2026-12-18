"""Explainer plans: checks and timeline (pure Python, no Blender)."""
import json

import numpy as np
import pytest

from vc3d import plan, sounds

INFO = {"object": "woofer_6in5", "size_mm": [165, 165, 77],
        "parts": [{"name": n, "label": l, "comes_apart": a, "travel_mm": t, "moves_with_sound_in_real_life": m}
                  for n, l, a, t, m in [("basket", "Basket", False, 0, False), ("cone", "Cone", True, 80, True),
                                        ("dust_cap", "Dust cap", True, 110, True),
                                        ("voice_coil", "Voice coil", True, 60, True),
                                        ("spider", "Spider", True, 24, False),
                                        ("magnet", "Ferrite magnet", True, -40, False)]]}
TRAVEL = {p["name"]: p["travel_mm"] for p in INFO["parts"]}
GOOD = {"object": "woofer_6in5", "sound": "bass_beat",
        "beats": [{"show": "whole", "seconds": 2, "title": "How a woofer makes bass"},
                  {"show": "apart", "seconds": 4, "title": "What's inside"},
                  {"show": "close", "seconds": 6, "parts": ["cone", "voice_coil"],
                   "move": {"parts": ["cone", "voice_coil"], "how": "vibrate", "with": "sound"},
                   "labels": {"cone": "Cone"}}]}


def test_good_plan_passes_and_gets_the_honesty_note():
    r = plan.check(GOOD, INFO)
    assert r["ok"], r["problems"]
    assert r["plan"]["beats"][2]["note"] == plan.ENLARGED_NOTE
    assert r["seconds"] == 12


def test_small_model_mistakes_are_fixed():
    text = ('Sure! ```json\n{"Object":"woofer","Audio":"bass","scenes":[{"type":"Assembled","duration":"2s"},'
            '{"type":"explode","duration":4,"labels":["Magnet","voice coil"]},'
            '{"type":"zoom","duration":"6","focus":["Cone","coil"],'
            '"motion":{"type":"shake","part":"cone, dust cap","driver":"audio"}}]}\n```')
    r = plan.check(text, INFO)
    assert r["ok"], r["problems"]
    b = r["plan"]["beats"]
    assert [x["show"] for x in b] == ["whole", "apart", "close"]
    assert b[1]["labels"] == {"magnet": "Ferrite magnet", "voice_coil": "Voice coil"}
    assert b[2]["parts"] == ["cone", "voice_coil"]
    assert b[2]["move"] == {"parts": ["cone", "dust_cap"], "how": "vibrate", "with": "sound", "axis": "up",
                            "amount": pytest.approx(2.475), "speed": 4.0}
    assert r["plan"]["sound"] == "bass_beat"


def test_problems_say_where_and_how_to_fix():
    bad = json.loads(json.dumps(GOOD))
    bad["beats"][2]["parts"] = ["membrane"]
    bad["beats"][2]["labels"] = {"cone": "The cone, which pushes the air back and forth"}
    bad["beats"].append({"show": "fly", "seconds": 30})
    r = plan.check(bad, INFO)
    assert not r["ok"]
    where = {p["where"] for p in r["problems"]}
    assert {"beats[2].parts[0]", "beats[2].labels.cone", "beats[3].show", "beats[3].seconds"} <= where
    assert all(p["fix"] for p in r["problems"])
    assert "cone" in next(p for p in r["problems"] if p["where"] == "beats[2].parts[0]")["fix"]


def test_truth_warning_for_parts_that_do_not_move():
    p = json.loads(json.dumps(GOOD))
    p["beats"][2]["move"]["parts"] = ["cone", "magnet"]
    r = plan.check(p, INFO)
    assert r["ok"] and any("magnet" in w for w in r["warnings"])


def test_sound_none_with_a_sound_move_is_a_problem():
    p = json.loads(json.dumps(GOOD))
    p["sound"] = "none"
    r = plan.check(p, INFO)
    assert any(x["where"] == "plan.sound" for x in r["problems"])


def test_not_json():
    r = plan.check("make a cool video of the woofer", INFO)
    assert not r["ok"] and r["problems"][0]["where"] == "plan"


def test_timeline_apart_close_together():
    p = plan.check(GOOD | {"beats": GOOD["beats"] + [{"show": "together", "seconds": 2}]}, INFO)["plan"]
    tl = plan.timeline(p, TRAVEL)
    assert [round(b["start"], 3) for b in tl] == [0, 2, 6, 12]
    assert plan.explode_at(tl, 1.0) == {k: 0.0 for k in TRAVEL}
    e = plan.explode_at(tl, 5.9)
    assert e["dust_cap"] == pytest.approx(1) and e["magnet"] == pytest.approx(1) and e["basket"] == 0
    assert plan.explode_at(tl, 13.99)["cone"] == pytest.approx(0, abs=1e-6)
    assert tl[2]["sound"] == (6 + plan.SOUND_DELAY_S, 12, "bass_beat")
    assert all(b["sound"] is None for i, b in enumerate(tl) if i != 2)


def test_teardown_setting_becomes_the_same_clip():
    cfg = {"moving": ["diaphragm"], "focus": ["diaphragm", "magnet"], "travel_mm": 2.4, "wiggle_hz": 4,
           "pointers": {"diaphragm": "Diaphragm"}, "titles": {"start": "Dynamic microphone"}}
    p = plan.from_teardown(cfg, {"diaphragm": "Diaphragm", "magnet": "Magnet"}, "dynamic_mic")
    assert sum(b["seconds"] for b in p["beats"]) == pytest.approx(12)
    tl = plan.timeline(p, {"diaphragm": 100, "magnet": 80})
    assert tl[2]["sound"][0] == pytest.approx(7.0)


def test_schema_lists_the_parts():
    s = plan.schema(INFO)
    beat = s["properties"]["beats"]["items"]
    assert beat["properties"]["parts"]["items"]["enum"] == [p["name"] for p in INFO["parts"]]
    assert set(beat["properties"]["show"]["enum"]) == set(plan.SHOWS)


@pytest.mark.parametrize("name", sorted(sounds.PRESETS))
def test_every_sound_fills_its_window(name):
    y = sounds.place(6, [(2.0, 6.0, name)])
    assert np.abs(y[: int(1.99 * sounds.SR)]).max() == 0
    assert np.abs(y[int(2 * sounds.SR):]).max() > 0.5


def test_label_sides_stay_fixed():
    from vc3d.animate import label_sides
    beats = [{"labels": {"cone": "Cone", "magnet": "Magnet"}}, {"labels": {"cone": "Cone"}}]
    frames = [
        {"beat": 0, "spots": {"cone": [0.5001, 0.4], "magnet": [0.2, 0.7]}},
        {"beat": 0, "spots": {"cone": [0.4999, 0.4], "magnet": [0.21, 0.7]}},
        {"beat": 1, "spots": {"cone": [0.3, 0.5]}},  # later moves left: label keeps its first side
    ]
    assert label_sides(frames, beats) == {"cone": "left", "magnet": "right"}
