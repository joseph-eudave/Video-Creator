"""A local model's off-pattern segment ids ("s01_demo") are renumbered instead of failing the lesson.
Seen in a real build: qwen3.5-9b gave each demo its own segment and named it s01_demo, s02_demo...;
two replies like that failed the Spanish script of a lesson."""
import json

import pytest

from brain import llm, schemas

# the shape of the reply that failed (ids as the model gave them)
FAILED = {"script": {"title": "Compresión", "segments": [
    {"id": "s01", "narration": "Un compresor baja lo fuerte.", "visual": {"type": "statement", "text": "Compresor"}},
    {"id": "s01_demo", "narration": "Escucha la diferencia.", "visual": {"type": "statement", "text": "Antes y después"}},
    {"id": "s02", "narration": "El umbral decide cuándo actúa.", "visual": {"type": "statement", "text": "Umbral"}},
    {"id": "s02_demo", "narration": "Ahora con umbral bajo.", "visual": {"type": "statement", "text": "Umbral bajo"}},
]}}


def ids(d):
    return [s["id"] for s in d["script"]["segments"]]


def test_the_failed_reply_is_renumbered_in_order_and_then_fits():
    d = json.loads(json.dumps(FAILED))
    assert schemas.problems(d, schemas.WRITE_NATIVE)                     # as it came, it did not fit
    notes = schemas.mend(d)
    assert ids(d) == ["s01", "s02", "s03", "s04"] and len(notes) == 1 and "'s01_demo'" in notes[0]
    assert [s["narration"] for s in d["script"]["segments"]] == [s["narration"] for s in FAILED["script"]["segments"]]
    assert schemas.problems(d, schemas.WRITE_NATIVE) == []


def test_good_ids_are_left_exactly_as_they_are():
    d = {"script": {"title": "t", "segments": [{"id": "s01"}, {"id": "s03"}, {"id": "s100"}]}}
    assert schemas.mend(d) == [] and ids(d) == ["s01", "s03", "s100"]        # gaps are fine: not touched


def test_repeated_missing_or_odd_ids_are_renumbered_too():
    for given in (["s01", "s01"], ["s01", None], ["intro", "s02"], [1, 2], ["S01", "s02"]):
        d = {"segments": [{"id": i, "narration": "x"} for i in given]}         # a bare script (SCRIPT, REVISE)
        assert schemas.mend(d) and [s["id"] for s in d["segments"]] == ["s01", "s02"]
    big = {"segments": [{"id": "x"} for _ in range(120)]}
    schemas.mend(big)
    assert big["segments"][0]["id"] == "s001" and big["segments"][-1]["id"] == "s120"


def test_replies_without_segments_are_not_touched():
    for d in ({"claims": []}, {"script": "text"}, {"segments": "x"}, {"segments": [1, 2]}, [], None, "x"):
        before = json.dumps(d)
        assert schemas.mend(d) == [] and json.dumps(d) == before


def test_the_brain_accepts_that_reply_without_asking_again(monkeypatch):
    calls, logged = [], []

    def fake(prompt, system, model, timeout, schema=None):
        calls.append(prompt)
        return json.dumps(FAILED)

    monkeypatch.setitem(llm.BACKENDS, "fake", fake)
    b = llm.Brain({"brain": {"chain": ["fake"]}}, "writer", log=logged.append)
    got = b.ask_json("write es", "sys", schemas.WRITE_NATIVE)
    assert ids(got) == ["s01", "s02", "s03", "s04"] and len(calls) == 1
    assert any("reply mended: segment ids" in m for m in logged)


def test_calls_without_a_schema_are_never_mended(monkeypatch):
    monkeypatch.setitem(llm.BACKENDS, "fake", lambda *a, **k: json.dumps(FAILED))
    got = llm.Brain({"brain": {"chain": ["fake"]}}, "writer", log=lambda *_: None).ask_json("x", "sys")
    assert ids(got) == ids(FAILED)


def test_vc_trellis_and_vc_image_wait_for_the_gpu_lock():
    from pathlib import Path
    src = (Path(llm.__file__).parents[1] / "vc.py").read_text(encoding="utf-8")
    trellis = src[src.index("def cmd_trellis"):src.index("def cmd_image")]
    image = src[src.index("def cmd_image"):src.index("\ndef ", src.index("def cmd_image") + 10)]
    assert "with gpu_lock(" in trellis and trellis.index("with gpu_lock(") < trellis.index("trellis2.generate(")
    assert "gpu_lock(" in image.split("comfy_images.generate(")[1].split("log=print)")[0]


# ----------------------------------------------------------------------------- LM Studio replies are capped
def _lms(monkeypatch, replies, cap=None):
    sent = []

    def post(host, body, timeout):
        sent.append(json.loads(json.dumps(body)))
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(llm, "_lms_post", post)
    monkeypatch.setitem(llm.LMSTUDIO, "max_tokens", cap)
    monkeypatch.setitem(llm.LMSTUDIO, "thinking", False)
    return sent


def ok(text, finish="stop"):
    return {"choices": [{"message": {"content": text}, "finish_reason": finish}], "usage": {}}


def test_lmstudio_replies_are_capped_and_a_runaway_is_asked_again_cooler(monkeypatch):
    sent = _lms(monkeypatch, [ok('{"a": [1, 1, 1', "length"), ok('{"a": 1}')])
    assert llm._lmstudio("p", "s", "qwen3.5-9b", 600) == '{"a": 1}'
    assert sent[0]["max_tokens"] == 4000 and sent[0]["temperature"] == 0.6 and sent[1]["temperature"] == 0.2


def test_two_runaways_fail_with_a_clear_reason(monkeypatch):
    _lms(monkeypatch, [ok("[", "length"), ok("[", "length")], cap=2500)
    with pytest.raises(llm.LLMError, match="ran past 2500 tokens twice"):
        llm._lmstudio("p", "s", "qwen3.5-9b", 600)


def test_a_timeout_is_not_called_unreachable(monkeypatch):
    import urllib.error
    _lms(monkeypatch, [TimeoutError("timed out")])
    with pytest.raises(llm.LLMError, match="did not answer within 600s"):
        llm._lmstudio("p", "s", "m", 600)
    _lms(monkeypatch, [urllib.error.URLError("timed out")])
    with pytest.raises(llm.LLMError, match="did not answer within 600s"):
        llm._lmstudio("p", "s", "m", 600)
    _lms(monkeypatch, [ConnectionRefusedError("refused")])
    with pytest.raises(llm.LLMError, match="unreachable"):
        llm._lmstudio("p", "s", "m", 600)


def test_the_cap_comes_from_config():
    llm.Brain({"brain": {"chain": ["lmstudio"], "lmstudio_max_tokens": 3000}}, "writer", log=lambda *_: None)
    assert llm.LMSTUDIO["max_tokens"] == 3000
    llm.Brain({"brain": {"chain": ["lmstudio"]}}, "writer", log=lambda *_: None)
    assert llm.LMSTUDIO["max_tokens"] == 4000
