"""House rules: banned looks and rhythm (pipeline/visuals/house_rules.py), in the writer's checks."""
from brain import prompts
from visuals import house_rules as H


def seg(i, t="statement", narr="Short line.", **v):
    return {"id": f"s{i:02d}", "narration": narr, "visual": {"type": t, "text": "label", **v}}


def test_banned_looks_in_style_fields_and_code_are_errors():
    sc = {"segments": [seg(1, anim="typewriter"), seg(2, t="plot", style={"glow": True}),
                       seg(3, t="manim", code="t=Text('a').set_color_by_gradient(BLUE, PURPLE)"),
                       seg(4, t="bars", background="purple-blue gradient"), seg(5, t="steps", easing="bounce")]}
    errs = " | ".join(H.check(sc)[0])
    for rid in ("typewriter", "glow", "text_gradient", "gradient_background", "bounce"):
        assert f"banned look '{rid}'" in errs


def test_what_the_text_says_is_never_a_look():
    sc = {"segments": [seg(1, narr="Sound bounces off walls and the tube glows.", text="Echoes bounce"),
                       seg(2, t="plot", label="glow of a valve")]}
    assert H.check(sc)[0] == []


def test_fade_only_scene_code_and_emoji_are_errors():
    code = "a=Text('x')\nb=Text('y')\nc=Text('z')\nself.play(FadeIn(a))\nself.play(FadeIn(b))\nself.play(FadeIn(c))"
    sc = {"segments": [seg(1, t="manim", code=code), {"id": "s02", "narration": "x", "on_screen": ["Loud 🔊"],
                                                        "visual": {"type": "bars"}}]}
    errs = " | ".join(H.check(sc)[0])
    assert "fade_everything" in errs and "'emoji'" in errs
    mixed = code + "\nself.play(Create(Circle()))"
    assert H.check({"segments": [seg(1, t="manim", code=mixed)]})[0] == []


def test_rhythm_warnings():
    long = " ".join(["word"] * 30)
    sc = {"segments": [seg(1), seg(2), seg(3, narr=long),
                       seg(4, t="manim", code="Text('a', font='Inter')\nText('b', font='Arial')\nself.play(Create(x))"),
                       {"id": "s05", "narration": "the speed of sound is fast here", "on_screen": ["speed of sound is fast here"],
                        "visual": {"type": "bars"}}]}
    errs, warns = H.check(sc)
    w = " | ".join(warns)
    assert errs == []
    assert "s03: 'statement' 3 segments in a row" in w and "s03: about 12 s on one still" in w
    assert "2 fonts" in w and "repeats the narration" in w


def test_the_writer_gets_the_rules_and_the_cue_syntax():
    assert "HOUSE RULES" in H.RULES_DOC
    src = open(prompts.__file__, encoding="utf-8").read()
    assert "{RULES_DOC}" in src and "{CUE_DOC}" in src


def test_writer_checks_include_house_rules_and_cues(monkeypatch):
    from brain import writer
    monkeypatch.setattr(writer.validate, "check", lambda *a, **k: {"ok": True, "errors": [], "warnings": [],
                                                                   "stats": {}})
    sc = {"segments": [{"id": "s01", "narration": "Hello there.", "sfx": {"tag": "pop", "on_word": "bye"},
                        "visual": {"type": "statement", "text": "Hi", "anim": "typewriter"}}]}
    r = writer._checked(sc, "en", {}, {})
    assert not r["ok"]
    assert any("typewriter" in e for e in r["errors"]) and any("on_word 'bye'" in e for e in r["errors"])
