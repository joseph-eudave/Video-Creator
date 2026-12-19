"""Local-model (LM Studio, qwen3.5-9b) scripts must end as animations, not text slides.

The beats below are the ones qwen3.5-9b wrote for "What is filter resonance?" (3D style) on 2026-12-18 after three
revisions; the old lossy repair turned four of them into statements and the visuals stage then stopped the build.
"""

import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))

from visuals import beats, styles, visual_gate  # noqa: E402

BIONIC_SEGMENTS = [
    {"id": "s01", "narration": "Turn this knob and a tone starts to ring.",
     "visual": {"type": "assembly", "parts": [{"shape": "cylinder", "id": "cylinder"}], "moves": [],
                "shots": [{"camera": "push_in", "target": "all", "at": 0}], "effects": []}},
    {"id": "s02", "narration": "Here is a flat sound wave.",
     "visual": {"type": "plot", "expr": "exp(-0.3*x)*sin(4*x)+15*max(0, x-6)*(sin(x-6+pi/6)) if x>=6 else 0"}},
    {"id": "s03", "narration": "A filter shapes it.",
     "visual": {"type": "scene", "items": [{"kind": "model", "model": "synth filter"}], "style": "3d"}},
    {"id": "s04", "narration": "Low frequencies stay the same.",
     "visual": {"type": "compare", "left": {"title": "Low", "text": "Unchanged"},
                "right": {"title": "High", "text": "Unchanged"}}},
    {"id": "s05", "narration": "Notice how the amplitude grows.", "visual": {"type": "waveform"}},
    {"id": "s06", "narration": "Set a high Q.", "visual": {"type": "steps", "items": ["Set High Q", "Resonance rises"]}},
    {"id": "s07", "narration": "Every synth has one.",
     "visual": {"type": "icons", "names": ["mdi:microphone", "mdi:keyboard"], "labels": ["Mic", "Synth"]}},
    {"id": "s08", "narration": "That is filter resonance.", "visual": {"type": "statement", "text": "Filter Resonance"}},
]


def _style():
    return styles.resolve({}, "3d")


def test_bionic_beats_end_animated_in_3d_style():
    segs = copy.deepcopy(BIONIC_SEGMENTS)
    beats.repair(segs)                       # every revision round
    beats.repair(segs, lossy=True)           # when the revision loop gives up
    script = {"segments": segs}
    visual_gate.promote(script, _style())
    assert beats.check(segs) == []
    text = [s["id"] for s in segs if s["visual"]["type"] in styles.TEXT_ONLY]
    assert text == ["s08"]                   # only the one the model meant as text
    assert visual_gate.check(script, _style()) == []
    assert segs[0]["visual"]["type"] == "scene" and segs[0]["visual"]["repaired_from"] == "assembly"
    assert segs[4]["visual"]["type"] == "scene" and segs[4]["visual"]["items"][0]["kind"] == "line"


def test_one_part_assembly_becomes_scene_without_lossy():
    segs = copy.deepcopy(BIONIC_SEGMENTS[:1])
    notes = beats.repair(segs)
    v = segs[0]["visual"]
    assert v["type"] == "scene" and v["style"] == "3d" and v["camera"] == "push_in"
    assert v["items"][0] == {"kind": "shape", "shape": "cylinder", "size": 0.5, "motion": "spin"}
    assert beats.check(segs) == [] and any("one part" in n for n in notes)


def test_named_one_part_assembly_becomes_model():
    b = {"type": "assembly", "parts": [{"id": "x", "shape": "capsule2", "label": "resonance knob"}]}
    assert beats.assembly_as_scene(b)["items"][0] == {"kind": "model", "model": "resonance knob"}


def test_python_expressions_made_safe():
    assert beats.fix_expr("exp(-0.3*x)*sin(4*x) if x>=6 else 0") == "exp(-0.3*x)*sin(4*x)"
    assert beats.fix_expr("np.sin(x) + max(0, x-2)") == "sin(x) + maximum(0, x-2)"
    assert beats.fix_expr("x^2") == "x**2"
    assert beats.fix_expr("os.system(1)") is None


def test_live_without_demo_left_alone_until_lossy_and_with_demo_untouched():
    seg = {"id": "s01", "narration": "Listen.", "visual": {"type": "waveform"}}
    beats.repair([seg])
    assert seg["visual"]["type"] == "waveform"
    with_demo = {**copy.deepcopy(seg), "demo": {"source": {"type": "osc", "wave": "saw", "freq": 110, "dur": 2}}}
    beats.repair([with_demo], lossy=True)
    assert with_demo["visual"]["type"] == "waveform"
    spec = {"id": "s01", "narration": "Listen.", "visual": {"type": "spectrum"}}
    beats.repair([spec], lossy=True)          # no true shape without the sound: text, as before
    assert spec["visual"]["type"] == "statement"


def test_no_scene_conversions_when_style_has_no_scene():
    segs = copy.deepcopy(BIONIC_SEGMENTS[:1])
    beats.repair(segs, lossy=True, scene_ok=False)
    assert segs[0]["visual"]["type"] == "statement"


def test_promote_only_until_share_is_met():
    st = _style()
    segs = [{"id": f"s0{i}", "visual": {"type": "icons", "names": ["mdi:bank", "mdi:phone"]}} for i in range(1, 6)]
    notes = visual_gate.promote({"segments": segs}, st)
    assert len(notes) == 2                    # 40 % of 5 = 2
    assert [s["visual"]["type"] for s in segs].count("scene") == 2
    assert visual_gate.promote({"segments": segs}, styles.resolve({}, "2d")) == []


def test_error_messages_say_how_to_fix():
    errs = beats.check([{"id": "s01", "visual": {"type": "waveform"}}])
    assert '"demo"' in errs[0]
    errs = visual_gate.check({"segments": [{"id": "s01", "visual": {"type": "bars", "labels": ["a"], "values": [1]}},
                                           {"id": "s02", "visual": {"type": "steps", "items": ["a"]}}]}, _style())
    assert any("turn 1 of s01 (bars)" in e for e in errs)


def test_scene_words_tidied_not_dropped():
    b = {"type": "scene", "style": "3d", "camera": "zoom", "light": "neon",
         "items": [{"kind": "object", "model": "synth"}, {"kind": "shape", "shape": "knob", "color": "teal",
                                                         "enter": "spin", "motion": "wobble"}]}
    seg = {"id": "s01", "narration": "Turn the knob.", "visual": b}
    beats.repair([seg])
    assert beats.check([seg]) == []
    assert [i["kind"] for i in b["items"]] == ["model", "model"] and b["items"][1]["model"] == "knob"
    assert "camera" not in b and "light" not in b


def test_assembly_words_tidied_and_broken_parts_kept_in_3d():
    narr = "The capsule moves inside the magnet."
    b = {"type": "assembly", "parts": [{"id": "Capsule 1", "shape": "capsule", "at": [0, 0, 0], "size": 0.6},
                                       {"id": "magnet", "shape": "horseshoe", "at": [0, 0, 0], "size": 0.6}],
         "moves": [{"part": "Capsule 1", "do": "wiggle"}, {"part": "Capsule 1", "do": "snap", "at": "vibrates"}],
         "shots": [{"camera": "dolly", "target": "all"}, {"camera": "macro", "target": "coil"}]}
    seg = {"id": "s02", "narration": narr, "visual": b}
    beats.repair([seg])
    assert b["parts"][0]["id"] == "capsule_1" and b["parts"][1] == {**b["parts"][1], "shape": "model", "model": "horseshoe"}
    assert b["moves"] == [{"part": "capsule_1", "do": "snap", "at": 0.3}]
    assert b["shots"] == [{"camera": "macro", "target": "all"}]
    assert any("sink" in e for e in beats.check([seg]))       # same spot: still broken
    beats.repair([seg], lossy=True)
    v = seg["visual"]
    assert v["type"] == "scene" and v["repaired_from"] == "assembly" and len(v["items"]) == 2
    assert beats.check([seg]) == []


def test_plot_range_written_into_expression():
    seg = {"id": "s03", "visual": {"type": "plot", "expr": "exp(-0.5*x)*sin(10*(x-2)) + 3*maximum(0, x - 2), [0, 6]"}}
    beats.repair([seg])
    assert seg["visual"]["expr"] == "exp(-0.5*x)*sin(10*(x-2)) + 3*maximum(0, x - 2)" and seg["visual"]["x"] == [0.0, 6.0]
    assert beats.check([seg]) == []


def test_lists_where_words_belong_do_not_crash():
    b = {"type": "assembly", "parts": [{"id": ["a", "b"], "shape": "cube", "at": [-1, 0, 0]},
                                       {"id": "lid", "shape": ["cube"], "at": [1, 0, 0]}],
         "moves": [{"part": ["lid"], "do": "drop"}], "shots": [{"camera": ["orbit"], "target": ["all"]}],
         "effects": [{"kind": "glow", "part": ["lid"]}], "captions": [{"text": ["a"]}]}
    seg = {"id": "s01", "narration": "A box.", "visual": b}
    beats.repair([seg])
    beats.repair([seg], lossy=True)
    sc = {"id": "s02", "narration": "x", "visual": {"type": "scene", "camera": ["orbit"], "light": ["x"],
                                                    "items": [{"kind": ["shape"], "shape": ["cube"], "color": ["red"]}]}}
    beats.repair([sc])
    beats.repair([sc], lossy=True)
