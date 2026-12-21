"""When YouTube's AI-use box is ticked, and no synthetic narrator on sensitive advice (research 2026-12-20,
suggestion 8)."""
import json

import pytest

from core import config, outbox
from publish import disclosure

CFG = {"engines": {"music": {"default": "ace-step-1.5"}, "voice": {"narrator": {"es": "joseph"}}},
       "publishing": {"disclosure_line": {"en": "Narration generated with a synthetic voice."},
                      "disclosure_line_cloned": {"en": "Narrated by an AI clone of Joseph's own voice."}}}
PLAIN = {"segments": [{"id": "s01", "visual": {"type": "plot"}}, {"id": "s02", "visual": {"type": "assembly"}}]}


def test_generated_anchor_and_animation_need_no_box():
    d = disclosure.decide(CFG, PLAIN, "anchor", "en")
    assert d == {"tick": False, "reasons": [], "narrator": "anchor", "line": "Narration generated with a synthetic voice."}


def test_each_realistic_case_ticks_it():
    clone = disclosure.decide(CFG, PLAIN, "es/joseph", "en")
    assert clone["tick"] and "real person" in clone["reasons"][0] and "Joseph" in clone["line"]
    insert = {"segments": [{"id": "s01", "visual": {"type": "ai_video"}},
                           {"id": "s02", "visual": {"type": "scene", "realistic": True}}]}
    assert disclosure.decide(CFG, insert, "anchor", "en")["reasons"] == ["realistic AI picture or video in s01, s02"]
    music = {**PLAIN, "music_focus": True}
    assert disclosure.decide(CFG, music, "anchor", "en")["tick"]
    lib = {**CFG, "engines": {"music": {"default": "library"}}}
    assert not disclosure.decide(lib, music, "anchor", "en")["tick"]           # not AI music


def test_narrator_of_a_lesson(tmp_path):
    assert disclosure.narrator_id(CFG, tmp_path, "en") == "anchor"
    assert disclosure.narrator_id(CFG, tmp_path, "es") == "joseph"
    (tmp_path / "voice.json").write_text(json.dumps({"en": "maria"}))
    assert disclosure.narrator_id(CFG, tmp_path, "en") == "maria"            # the Editor's per-video choice wins
    assert disclosure.is_cloned("maria") and disclosure.is_cloned("es/joseph") and not disclosure.is_cloned("en/anchor")


@pytest.mark.parametrize("topic,cat", [("How to invest in bitcoin", "finance"), ("Compound interest explained", "finance"),
                                       ("Symptoms of tinnitus and how to cure it", "health"),
                                       ("Is it legal to sample a song", "legal"), ("Who to vote for", "political"),
                                       ("Cómo invertir en criptomonedas", "finance")])
def test_sensitive_advice_topics_are_named(topic, cat):
    assert disclosure.sensitive(topic) == cat


@pytest.mark.parametrize("topic", ["Acoustic treatment for a small room", "What does a compressor do",
                                   "How reverb works", "Por qué hay 12 notas", "What is a decibel"])
def test_audio_topics_pass(topic):
    assert disclosure.sensitive(topic) is None


def test_planning_stops_a_sensitive_topic_before_any_brain_call(monkeypatch):
    from brain import writer
    monkeypatch.setattr(writer, "Brain", lambda *a, **k: pytest.fail("no brain call for a refused topic"))
    with pytest.raises(ValueError, match="never gives finance"):
        writer.plan_topic(config.load(), "How to invest your savings in stocks", slug="zz-test-refused")


def test_shared_config_says_auto_and_has_the_cloned_line():
    pub = config.load()["publishing"]
    assert pub["flags"]["containsSyntheticMedia"] == "auto"
    assert set(pub["disclosure_line_cloned"]) == {"en", "es"}


def test_ready_md_shows_the_box(tmp_path):
    tdir = tmp_path / "topics" / "t"
    out = tmp_path / "output" / "t"
    out.mkdir(parents=True)
    for lid, ai in (("01-a", {"tick": True, "reasons": ["cloned voice"]}), ("02-b", {"tick": False, "reasons": []})):
        (out / f"{lid}-en.mp4").write_bytes(b"v")
        p = tdir / "out" / "publish" / f"{lid}-en" / "package.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"title": lid, "ai_use": ai}))
    md = outbox.write_index({"output": {"folder": str(tmp_path / "output")}}, tdir).read_text(encoding="utf-8")
    assert "| AI-use box |" in md and "YES: cloned voice" in md and "| no |" in md
    assert "youtube-studio-steps.md" in md
