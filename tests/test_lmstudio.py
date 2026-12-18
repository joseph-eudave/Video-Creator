"""LM Studio backend: OpenAI-compatible local server, schema passed as response_format, no tools ever."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from brain import llm

SEEN = []


class Fake(BaseHTTPRequestHandler):
    models = [{"id": "text-embedding-nomic"}, {"id": "qwen/qwen3-14b"}]

    def log_message(self, *a):
        pass

    def _send(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send({"data": self.models})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(body)
        self._send({"choices": [{"message": {"content": '{"ok": true}'}}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 3}})


@pytest.fixture
def lms(monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("LMSTUDIO_HOST", f"http://127.0.0.1:{srv.server_address[1]}")
    SEEN.clear()
    yield
    srv.shutdown()


def test_picks_the_loaded_chat_model_and_sends_the_schema(lms):
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    out = llm._lmstudio("hi", "sys", None, 10, schema)
    assert json.loads(out) == {"ok": True}
    body = SEEN[-1]
    assert body["model"] == "qwen/qwen3-14b"                                 # embeddings model skipped
    assert body["response_format"]["json_schema"]["schema"] == schema
    assert "tools" not in body and body["messages"][0] == {"role": "system", "content": "sys"}


def test_configured_model_wins_and_no_schema_means_no_response_format(lms):
    llm._lmstudio("hi", "sys", "my-model", 10, None)
    assert SEEN[-1]["model"] == "my-model" and "response_format" not in SEEN[-1]


def test_brain_chain_uses_lmstudio(lms):
    cfg = {"brain": {"chain": ["lmstudio"], "models": {}}}
    b = llm.Brain(cfg, "planner", log=lambda *_: None)
    assert b.ask_json("hi", "sys") == {"ok": True} and b.used == "lmstudio"


def test_unreachable_server_is_an_llm_error_that_says_how_to_start_it(monkeypatch):
    monkeypatch.setenv("LMSTUDIO_HOST", "http://127.0.0.1:9")
    with pytest.raises(llm.LLMError, match="Start server"):
        llm._lmstudio("hi", "sys", None, 2, None)


@pytest.mark.parametrize("typed,root", [("http://localhost:1235/v1", "http://localhost:1235"),
                                        ("localhost:1235/v1/", "http://localhost:1235"),
                                        (" http://127.0.0.1:1234/ ", "http://127.0.0.1:1234"), ("", "")])
def test_typed_address_is_reduced_to_the_server_root(typed, root):
    assert llm.normalize_lmstudio_host(typed) == root


def test_gui_test_button_and_builds_use_the_typed_address_and_model(lms, monkeypatch, tmp_path):
    """The owner typed another port (with /v1): the test uses it before saving, and builds use it after Save."""
    from gui import server
    from core import config
    port_url = llm.os.environ["LMSTUDIO_HOST"]                               # the fake server, not the env var
    monkeypatch.delenv("LMSTUDIO_HOST")
    monkeypatch.setattr(config, "load", lambda *a, **k: {"brain": {"chain": ["lmstudio"]}})
    llm.LMSTUDIO["host"] = None

    r = server.test_brain("lmstudio", port_url + "/v1", "my-model")           # typed, not saved
    assert r["ok"] and r["model"] == "my-model" and SEEN[-1]["model"] == "my-model"

    llm.LMSTUDIO["host"] = None                                               # a build: the saved address
    b = llm.Brain({"brain": {"chain": ["lmstudio"], "lmstudio_host": port_url + "/v1/",
                             "models": {"lmstudio": "saved-model"}}}, "writer", log=lambda *_: None)
    assert llm.lmstudio_host() == port_url
    assert b.ask_json("hi", "sys") == {"ok": True} and SEEN[-1]["model"] == "saved-model"

    with pytest.raises(ValueError):
        server.test_brain("lmstudio", "http://evil.example.com:1234", None)
    llm.LMSTUDIO["host"] = None


def test_save_accepts_an_address_with_v1():
    from gui import server
    assert server._lmstudio_host("http://localhost:1235/v1") == "http://localhost:1235"
    assert server._lmstudio_host("192.168.1.20:1234") == "http://192.168.1.20:1234"
    with pytest.raises(ValueError):
        server._lmstudio_host("http://evil.example.com:1234")


class Refuses(Fake):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data = json.dumps({"error": {"message": "No models loaded. Please load a model in the developer page.",
                                     "type": "invalid_request_error"}}).encode()
        self.send_response(400)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def test_a_refused_request_shows_lm_studios_own_reason(monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Refuses)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("LMSTUDIO_HOST", f"http://127.0.0.1:{srv.server_address[1]}")
    try:
        with pytest.raises(llm.LLMError, match="LM Studio says: No models loaded") as e:
            llm._lmstudio("hi", "sys", None, 10, None)
        assert "unreachable" not in str(e.value) and "qwen/qwen3-14b" in str(e.value)
    finally:
        srv.shutdown()
