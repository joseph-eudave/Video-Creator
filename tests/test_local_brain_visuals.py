"""A local brain (LM Studio / Bionic) must still give animated videos: the schema allows only real beat types,
the revision and Spanish prompts show the beat list, beats are repaired instead of becoming plain text, and the
GUI asks before approving a script whose pictures can't be drawn."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from brain import llm, prompts, schemas, writer
from visuals import beats


def seg(visual, narration="Bitcoin is a shared ledger. Everyone keeps a copy.", **kw):
    return {"id": "s01", "narration": narration, "visual": visual, **kw}


# ----------------------------------------------------------------------------- schema
def test_schema_refuses_invented_types_and_empty_beats():
    ok = schemas.problems({"title": "t", "segments": [seg({"type": "diagram", "nodes": ["Wallet", "Node"]})]},
                          schemas.SCRIPT)
    assert ok == []
    bad = schemas.problems({"title": "t", "segments": [seg({"type": "video"})]}, schemas.SCRIPT)
    assert len(bad) == 1 and "'video' is not one of" in bad[0] and "diagram" in bad[0]
    empty = schemas.problems({"title": "t", "segments": [seg({"type": "diagram"})]}, schemas.SCRIPT)
    assert empty == ["$.segments[0].visual: missing 'nodes'"]
    assert schemas.problems({"title": "t", "segments": [seg({"type": "statement", "text": ""})]}, schemas.SCRIPT)


def test_every_beat_type_is_in_the_schema():
    kinds = [k for b in beats.beat_schema()["anyOf"] for k in b["properties"]["type"]["enum"]]
    assert sorted(kinds) == sorted(beats.REQUIRED) and len(kinds) == len(set(kinds))


def test_claude_cli_still_gets_a_schema_that_fits_the_command_line():
    sent = json.dumps(llm.cli_safe(schemas.WRITE_EN), separators=(",", ":"))
    assert len(sent) < 6000 and "anyOf" in sent


# ----------------------------------------------------------------------------- prompts
@pytest.mark.parametrize("text", [
    prompts.revise({"title": "t", "segments": []}, ["s01: unknown visual type 'comparison'"], "md"),
    prompts.write_native({"title": "t", "segments": []}, "es", "md", 150, {}),
])
def test_revision_and_spanish_prompts_show_the_beat_list(text):
    assert "No other type exists" in text and '{"type":"compare"' in text and '{"type":"diagram"' in text


# ----------------------------------------------------------------------------- repair
def test_lossless_repairs_rename_types_and_fields():
    segs = [seg({"type": "comparison", "left": {"title": "Bank"}, "right": {"title": "Bitcoin"}}),
            dict(seg({"type": "flowchart", "items": ["Wallet", "Node", "Block"]}), id="s02"),
            dict(seg({"type": "text_overlay"}, on_screen=["Shared ledger"]), id="s03")]
    notes = beats.repair(segs)
    assert [s["visual"]["type"] for s in segs] == ["compare", "diagram", "statement"]
    assert segs[1]["visual"]["nodes"] == ["Wallet", "Node", "Block"] and segs[2]["visual"]["text"] == "Shared ledger"
    assert beats.check(segs) == [] and len(notes) == 5
    assert all("auto-fixed" in w for w in beats.repaired(segs)) and len(beats.repaired(segs)) == 3


def test_sum_of_with_words_becomes_steps():
    segs = [seg({"type": "sum_of", "terms": ["Transacción A", "Transacción B"]}),
            dict(seg({"type": "sum_of", "terms": ["sin(x)", "0.5*sin(3*x)"]}), id="s02")]
    beats.repair(segs)
    assert segs[0]["visual"] == {"type": "steps", "items": ["Transacción A", "Transacción B"], "repaired_from": "sum_of"}
    assert segs[1]["visual"]["type"] == "sum_of" and beats.check(segs) == []


def test_lossy_repair_turns_a_hopeless_beat_into_a_short_statement():
    long = "La red valida transacciones públicamente sin permiso bancario previo a ningún usuario. Otra frase."
    segs = [seg({"type": "video"}, narration=long), dict(seg({"type": "keep"}), id="s02")]
    assert beats.repair(segs) == []                  # nothing lossless to do: left to the revision loop
    beats.repair(segs, lossy=True)
    v = segs[0]["visual"]
    assert v == {"type": "statement", "text": "La red valida transacciones públicamente sin permiso bancario…",
                 "repaired_from": "video", "why": "s01: unknown visual type 'video'"}
    assert segs[1]["visual"]["type"] == "keep" and beats.check(segs) == []


def test_lossy_repair_fixes_a_first_keep_and_a_missing_visual():
    segs = [seg({"type": "keep"}), {"id": "s02", "narration": "Short line."}]
    beats.repair(segs, lossy=True)
    assert [s["visual"]["type"] for s in segs] == ["statement", "statement"] and beats.check(segs) == []


class FakeBrain:
    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def ask_json(self, prompt, system, schema=None):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_fix_loop_never_ends_with_a_beat_the_renderer_cannot_draw(monkeypatch):
    monkeypatch.setattr(writer.validate, "check", lambda *a, **k: {"ok": True, "errors": [], "warnings": []})
    monkeypatch.setattr(writer.facts, "check", lambda sc: ([], []))
    monkeypatch.setattr(writer, "PRE", {"fn": None})
    still_bad = {"title": "t", "segments": [seg({"type": "video"})]}
    br = FakeBrain([json.loads(json.dumps({"script": still_bad})) for _ in range(writer.MAX_REVISIONS)])
    script, result = writer._fix_loop(br, json.loads(json.dumps(still_bad)), "es", {}, "md", {}, lambda *_: None)
    assert len(br.prompts) == writer.MAX_REVISIONS and "No other type exists" in br.prompts[0]
    assert result["ok"] and script["segments"][0]["visual"]["type"] == "statement"
    assert any("auto-fixed" in w for w in result["warnings"])


def test_fix_loop_repairs_aliases_without_asking_the_model(monkeypatch):
    monkeypatch.setattr(writer.validate, "check", lambda *a, **k: {"ok": True, "errors": [], "warnings": []})
    monkeypatch.setattr(writer.facts, "check", lambda sc: ([], []))
    monkeypatch.setattr(writer, "PRE", {"fn": None})
    br = FakeBrain([])
    sc = {"title": "t", "segments": [seg({"type": "comparison", "left": {"title": "a"}, "right": {"title": "b"}})]}
    script, result = writer._fix_loop(br, sc, "en", {}, "md", {}, lambda *_: None)
    assert br.prompts == [] and result["ok"] and script["segments"][0]["visual"]["type"] == "compare"


# ----------------------------------------------------------------------------- LM Studio thinking
SEEN = []


class Fake(BaseHTTPRequestHandler):
    refuse_effort = False

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(body)
        if self.refuse_effort and "reasoning_effort" in body:
            data, code = json.dumps({"error": {"message": "unknown field reasoning_effort"}}).encode(), 400
        else:
            data, code = json.dumps({"choices": [{"message": {"content": '{"ok": true}'}}]}).encode(), 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def lms(monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("LMSTUDIO_HOST", f"http://127.0.0.1:{srv.server_address[1]}")
    SEEN.clear()
    yield
    Fake.refuse_effort = False
    llm.LMSTUDIO["thinking"] = False
    srv.shutdown()


def test_thinking_is_off_unless_configured(lms):
    llm.Brain({"brain": {"chain": ["lmstudio"], "models": {"lmstudio": "qwen3.5-9b"}}}, "writer").ask_json("hi", "s")
    assert SEEN[-1]["reasoning_effort"] == "none" and SEEN[-1]["model"] == "qwen3.5-9b"
    llm.Brain({"brain": {"chain": ["lmstudio"], "lmstudio_thinking": True, "models": {"lmstudio": "m"}}},
              "writer").ask_json("hi", "s")
    assert "reasoning_effort" not in SEEN[-1]


def test_a_server_that_refuses_reasoning_effort_is_asked_again_without_it(lms):
    Fake.refuse_effort = True
    assert json.loads(llm._lmstudio("hi", "s", "m", 10, None)) == {"ok": True}
    assert "reasoning_effort" in SEEN[0] and "reasoning_effort" not in SEEN[1]


# ----------------------------------------------------------------------------- GUI approval
def test_gui_asks_before_approving_a_script_whose_pictures_cant_be_drawn(tmp_path, monkeypatch):
    from gui import server
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "enqueue", lambda title, args: "job-" + args[0])
    monkeypatch.setattr(server, "_script_checks", lambda *a: {"ok": True, "errors": [], "warnings": []})
    t = tmp_path / "topics" / "btc"
    (t / "lessons" / "l1").mkdir(parents=True)
    (t / "topic.json").write_text(json.dumps({"topic": "Bitcoin", "languages": ["es"], "script_review": True}))
    (t / "plan.json").write_text(json.dumps({"lessons": [{"id": "l1", "title": "BTC"}]}))
    f = t / "lessons" / "l1" / "script.es.json"
    f.write_text(json.dumps({"title": "BTC", "segments": [seg({"type": "video"})]}))
    key = {"slug": "btc", "lesson": "l1", "lang": "es", "approve": True}
    r = server.save_script(dict(key))
    assert r["needs_confirm"] and "unknown visual type 'video'" in r["visual_problems"][0]
    assert "approved" not in json.loads(f.read_text())                     # nothing written
    r = server.save_script(dict(key, anyway=True))
    assert r["approved"] and r["job"] == "job-build"
