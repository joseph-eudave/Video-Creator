import json
import subprocess

import pytest

from brain import llm, schemas, writer

GOOD_SCRIPT = {"title": "Sine", "segments": [{"id": "s01", "narration": "A pure tone.", "visual": {"type": "statement", "text": "Pure tone"}}]}


def test_schema_problems_name_the_exact_place():
    assert schemas.problems({"script": GOOD_SCRIPT}, schemas.WRITE_EN) == []
    bad = {"script": {"title": "x", "segments": [{"id": "intro", "narration": "", "visual": "statement"}]}}
    p = schemas.problems(bad, schemas.WRITE_EN)
    assert any("segments[0].id" in x for x in p)
    assert any("segments[0].narration: empty" in x for x in p)
    assert any("segments[0].visual: expected object" in x for x in p)
    assert schemas.problems({"claims": [{"segment": "s01", "claim": "c", "verdict": "maybe"}]}, schemas.REVIEW)
    assert schemas.problems({"lessons": []}, schemas.PLAN) == ["$.lessons: needs at least 1 item(s)"]
    assert schemas.problems({"chosen_hook": True, "script": GOOD_SCRIPT}, schemas.WRITE_EN)   # bool is not an integer


def test_cli_gets_the_schema_without_regex_and_reads_structured_output(monkeypatch):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        out = {"result": "ignored prose", "structured_output": {"script": GOOD_SCRIPT}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

    monkeypatch.setattr(llm.shutil, "which", lambda _: "claude")
    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    text = llm._claude_cli("hi", "sys", None, 10, schemas.WRITE_EN)
    assert json.loads(text) == {"script": GOOD_SCRIPT}
    sent = seen["cmd"][seen["cmd"].index("--json-schema") + 1]
    assert "pattern" not in sent and "^" not in sent and json.loads(sent)["required"] == ["script"]


def _brain(monkeypatch, replies, cfg=None):
    calls = []

    def fake(prompt, system, model, timeout, schema=None):
        calls.append((prompt, schema))
        return replies.pop(0)

    monkeypatch.setitem(llm.BACKENDS, "fake", fake)
    b = llm.Brain(cfg or {"brain": {"chain": ["fake"]}}, "writer", log=lambda *_: None)
    return b, calls


def test_a_reply_that_does_not_fit_gets_one_retry_with_the_problems(monkeypatch):
    b, calls = _brain(monkeypatch, ['{"script": {"title": "x"}}', json.dumps({"script": GOOD_SCRIPT})])
    assert b.ask_json("write", "sys", schemas.WRITE_EN) == {"script": GOOD_SCRIPT}
    assert len(calls) == 2 and "missing 'segments'" in calls[1][0]
    assert calls[0][1] is schemas.WRITE_EN


def test_two_bad_replies_move_on_to_the_next_backend(monkeypatch):
    b, _ = _brain(monkeypatch, ['{"x": 1}', '{"x": 2}'])
    with pytest.raises(llm.LLMError, match="still doesn't fit"):
        b.ask_json("write", "sys", schemas.WRITE_EN)


def test_schema_can_be_kept_from_the_backend_but_is_still_checked(monkeypatch):
    b, calls = _brain(monkeypatch, [json.dumps({"script": GOOD_SCRIPT})],
                      {"brain": {"chain": ["fake"], "structured_output": False}})
    b.ask_json("write", "sys", schemas.WRITE_EN)
    assert calls[0][1] is None


def test_calls_without_a_schema_behave_as_before(monkeypatch):
    b, calls = _brain(monkeypatch, ['{"anything": 1}'])
    assert b.ask_json("hi", "sys") == {"anything": 1}
    assert calls[0][1] is None


class FakeBrain:
    def __init__(self, replies):
        self.replies, self.prompts, self.used = list(replies), [], "fake"

    def ask_json(self, prompt, system, schema=None):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_fact_check_rechecks_a_revision_and_counts_only_open_flags(monkeypatch):
    monkeypatch.setattr(writer, "_fix_loop", lambda br, sc, *a: (sc, {"ok": True, "errors": [], "warnings": []}))
    wrong = {"claims": [{"segment": "s01", "claim": "sound is faster in air", "verdict": "wrong", "fix": "slower"}],
             "sources": ["a"]}
    clean = {"claims": [{"segment": "s01", "claim": "sound is slower in air", "verdict": "correct"}], "sources": ["b"]}
    reviewer, wr = FakeBrain([wrong, clean]), FakeBrain([{"script": GOOD_SCRIPT}])
    script, result, rv = writer._fact_check(wr, reviewer, {"title": "old"}, {}, lambda sc: f"review {sc['title']}",
                                            "es", {}, "", {}, lambda *_: None)
    assert script == GOOD_SCRIPT
    assert reviewer.prompts == ["review old", "review Sine"]          # the revision itself was checked
    assert rv["flags_first"] == 1 and writer.flagged(rv) == [] and rv["sources"] == ["a", "b"]
    assert "is wrong; fix: slower" in wr.prompts[0]


def test_tone_notes_alone_get_a_revision_but_no_second_review(monkeypatch):
    monkeypatch.setattr(writer, "_fix_loop", lambda br, sc, *a: (sc, {"ok": True}))
    reviewer, wr = FakeBrain([{"claims": [], "tone": ["s01: hype"]}]), FakeBrain([{"script": GOOD_SCRIPT}])
    _, _, rv = writer._fact_check(wr, reviewer, {"title": "old"}, {}, lambda sc: "r", "en", {}, "", {}, lambda *_: None)
    assert len(reviewer.prompts) == 1 and rv["flags_first"] == 0


def test_hand_made_scripts_without_visuals_still_fit_the_schema():
    from core import config
    for f in (config.ROOT / "projects" / "fourier-30s").glob("script*.json"):
        assert schemas.problems(json.loads(f.read_text(encoding="utf-8-sig")), schemas.SCRIPT) == [], f


def test_glossary_warnings_survive_the_fact_check_revision(tmp_path, monkeypatch):
    tdir = tmp_path / "t"
    ldir = tdir / "lessons" / "l1"
    ldir.mkdir(parents=True)
    (tdir / "topic.json").write_text(json.dumps({"topic": "x"}), encoding="utf-8")
    (ldir / "script.en.json").write_text(json.dumps(GOOD_SCRIPT), encoding="utf-8")
    brains = {"writer": FakeBrain([{"script": GOOD_SCRIPT}, {"script": GOOD_SCRIPT}]), "reviewer": FakeBrain([])}
    monkeypatch.setattr(writer, "Brain", lambda cfg, role, log: brains[role])
    monkeypatch.setattr(writer, "_fix_loop", lambda br, sc, *a: (sc, {"ok": True, "errors": [], "warnings": []}))
    monkeypatch.setattr(writer.glossary, "for_script", lambda *a: {})
    monkeypatch.setattr(writer.glossary, "check", lambda *a: ["glossary: 'sine wave' should be 'onda senoidal' in es"])
    monkeypatch.setattr(writer, "_fact_check",          # a revision: a fresh result without earlier warnings
                        lambda wr, rv, sc, res, ask, lang, *a: (sc, {"ok": True, "errors": [], "warnings": []},
                                                                {"claims": [], "flags_first": 1}))
    cfg = {"engines": {"visuals": {"preflight": False}}, "formats": {"platform_profiles": {}}}
    rep = writer.write_lesson(cfg, tdir, {"id": "l1"}, ["en", "es"], log=lambda *_: None)
    assert rep["languages"]["es"]["warnings"] == ["glossary: 'sine wave' should be 'onda senoidal' in es"]
    saved = json.loads((ldir / "script.es.json").read_text(encoding="utf-8"))
    assert saved["checks"]["warnings"] == rep["languages"]["es"]["warnings"]
