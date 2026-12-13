"""Settings > Brain cloud API key, the speech-recognition choice, and Health's one-click installers."""
import json
import sys
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from brain import llm
from core import apikeys, config, health, installers, qa
from gui import server

BASE = {"languages": ["en"], "formats": {"platform_profiles": {"selected": ["youtube"], "youtube": {}}},
        "engines": {"music": {"default": "pad"}}, "audio": {"music_rel_db": -20, "voice_check": {"model": "small"}},
        "qa": {"asr_engine": "faster-whisper"},
        "brain": {"chain": ["claude-cli", "claude-sdk", "cloud", "lmstudio", "ollama"],
                  "models": {"claude-sdk": "claude-sonnet-5-5", "cloud": None}}}
KEY = "sk-test-0123456789abcdef"


@pytest.fixture
def home(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps(BASE), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(apikeys, "FILE", tmp_path / "data" / "secrets" / "api-keys.json")
    for env in apikeys.ENV.values():
        monkeypatch.delenv(env, raising=False)
    yield tmp_path
    llm.CLOUD.update(provider=None, base_url=None, key=None, key_for=None)


def test_key_is_saved_apart_and_only_its_end_is_shown(home):
    state = server.save_settings({"cloud_provider": "openai", "cloud_model": "gpt-test", "cloud_api_key": KEY,
                                  "brain_order": "cloud"})
    local = json.loads((home / "config" / "pipeline.local.json").read_text())
    assert local["brain"]["cloud"] == {"provider": "openai", "base_url": None}
    assert local["brain"]["models"]["cloud"] == "gpt-test" and local["brain"]["chain"][:2] == ["claude-sdk", "cloud"]
    assert KEY not in json.dumps(local) and KEY not in json.dumps(state)          # never in config, never to the page
    assert apikeys.get("openai") == KEY and state["cloud_keys"]["openai"]["masked"] == "••••cdef"
    server.save_settings({"cloud_provider": "openai", "cloud_forget_key": True})
    assert apikeys.get("openai") is None


def test_claude_api_key_goes_to_the_official_sdk(home, monkeypatch):
    server.save_settings({"cloud_provider": "anthropic", "cloud_model": "claude-opus-5-5", "cloud_api_key": KEY})
    assert config.load()["brain"]["models"]["claude-sdk"] == "claude-opus-5-5"
    seen = {}

    class Client:
        def __init__(self, api_key, timeout):
            seen["key"] = api_key
            self.messages = self

        def create(self, **kw):
            seen.update(kw)
            return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text='{"ok": true}')])

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Client))
    assert llm._claude_sdk("hi", "sys", "claude-opus-5-5", 10) == '{"ok": true}'
    assert seen["key"] == KEY and seen["model"] == "claude-opus-5-5" and "tools" not in seen


def test_odd_values_are_refused(home):
    for body in ({"cloud_provider": "evilcorp"}, {"cloud_provider": "custom", "cloud_base_url": "http://example.com/v1"},
                 {"cloud_provider": "openai", "cloud_api_key": "has a space in it"},
                 {"cloud_api_key": KEY, "cloud_provider": ""}):
        with pytest.raises(ValueError):
            server.save_settings(body)
    assert apikeys.get("openai") is None


class Fake(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append((self.path, self.headers.get("Authorization"), body))
        data = json.dumps({"choices": [{"message": {"content": '{"ok": true}'}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def test_cloud_test_button_uses_a_typed_key_once_and_sends_no_tools(home):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/v1"
    try:
        r = server.test_brain("cloud", cloud={"cloud_provider": "custom", "cloud_model": "m1", "cloud_base_url": url,
                                              "cloud_api_key": KEY})
        assert r["ok"], r
        path, auth, body = Fake.seen[-1]
        assert path == "/v1/chat/completions" and auth == f"Bearer {KEY}" and body["model"] == "m1"
        assert "tools" not in body and "response_format" not in body
        assert apikeys.get("custom") is None and llm.CLOUD["key"] is None           # tested, not saved
    finally:
        srv.shutdown()


def test_cloud_backend_says_what_is_missing(home):
    llm.CLOUD.update(provider="groq", base_url=None)
    with pytest.raises(llm.LLMError, match="no API key"):
        llm._cloud("hi", "sys", "llama", 5)
    llm.CLOUD.update(provider=None)
    with pytest.raises(llm.LLMError, match="no OpenAI-compatible cloud API chosen"):
        llm._cloud("hi", "sys", "x", 5)


def test_health_cloud_row_never_calls_the_api(home, monkeypatch):
    cfg = json.loads(json.dumps(BASE))
    assert health.check_cloud(cfg)["ok"] is None
    cfg["brain"]["cloud"] = {"provider": "openai"}
    cfg["brain"]["models"]["cloud"] = "gpt-test"
    monkeypatch.setattr(apikeys, "get", lambda p: KEY)
    monkeypatch.setattr(apikeys, "masked", lambda p: "••••cdef")
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: 1 / 0)       # any call would blow up
    row = health.check_cloud(cfg)
    assert row["ok"] is True and "••••cdef" in row["detail"] and KEY not in row["detail"]


def test_old_saved_orders_are_still_recognised():
    assert server._brain_order(["claude-cli", "claude-sdk", "lmstudio", "ollama"]) == "claude"
    assert server._brain_order(["lmstudio", "claude-cli", "claude-sdk", "ollama"]) == "local"
    assert server._brain_order(server.BRAIN_ORDERS["cloud"]) == "cloud"


def test_speech_engine_and_size(home):
    with pytest.raises(ValueError, match="non-commercial"):
        server.save_settings({"asr_engine": "crisperwhisper"})
    with pytest.raises(ValueError):
        server.save_settings({"asr_model": "huge"})
    state = server.save_settings({"asr_engine": "faster-whisper", "asr_model": "medium"})
    assert state["asr_model"] == "medium" and qa.asr_size() == "medium"
    assert json.loads((home / "config" / "pipeline.local.json").read_text()) == {"audio": {"voice_check": {"model": "medium"}}}


def test_installers_dry_run_and_unknown_ids(home, monkeypatch, capsys):
    monkeypatch.setattr(config, "refresh_windows_path", lambda: None)
    out = []
    r = installers.run(["ffmpeg", "whisper"], dry_run=True, log=out.append)
    text = "\n".join(out)
    assert r == {"done": [], "failed": [], "would": ["ffmpeg", "whisper"]}
    assert "dry run, nothing installed; would install: ffmpeg, whisper" in text and "\ninstalled:" not in text
    assert "Gyan.FFmpeg" in text and "--accept-package-agreements" in text and "faster-whisper" in text
    assert "WhisperModel('small'" in text
    with pytest.raises(ValueError):
        installers.run(["rm -rf"], log=out.append)


def test_installers_treat_already_installed_as_done_and_keep_going(home, monkeypatch):
    monkeypatch.setattr(config, "refresh_windows_path", lambda: None)
    monkeypatch.setattr(installers.shutil, "which", lambda n: f"C:/bin/{n}.exe")
    codes = iter([-1978335135, 1, 0])                     # winget: already installed; then a failure; then ok

    def fake_run(cmd, **kw):
        assert kw["stdin"] is installers.subprocess.DEVNULL   # a script's "pause" can never block the job
        return types.SimpleNamespace(returncode=next(codes))

    monkeypatch.setattr(installers.subprocess, "run", fake_run)
    r = installers.run(["ffmpeg", "acestep", "anthropic"], log=lambda m: None)
    assert r == {"done": ["ffmpeg", "anthropic"], "failed": ["acestep"]}


def test_pip_install_without_uv_first_puts_pip_in_the_environment(home, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "refresh_windows_path", lambda: None)
    monkeypatch.setattr(installers.shutil, "which", lambda n: None)          # no uv on this PC
    py = tmp_path / "venv" / "Scripts" / "python.exe"
    monkeypatch.setattr(installers, "PY", py)
    ran = []
    monkeypatch.setattr(installers.subprocess, "run",
                        lambda cmd, **kw: ran.append(cmd) or types.SimpleNamespace(returncode=0))
    assert installers.run(["anthropic"], log=lambda m: None) == {"done": ["anthropic"], "failed": []}
    assert ran == [[str(py), "-m", "ensurepip", "--upgrade"], [str(py), "-m", "pip", "install", "anthropic"]]
    (tmp_path / "venv" / "Lib" / "site-packages" / "pip").mkdir(parents=True)   # pip there now: no ensurepip
    ran.clear()
    installers.run(["anthropic"], log=lambda m: None)
    assert ran == [[str(py), "-m", "pip", "install", "anthropic"]]
    monkeypatch.setattr(installers.shutil, "which", lambda n: "C:/bin/uv.exe")  # uv wins when it is there
    ran.clear()
    installers.run(["anthropic"], log=lambda m: None)
    assert ran == [["C:/bin/uv.exe", "pip", "install", "--python", str(py), "anthropic"]]


def test_health_rows_offer_their_installer(monkeypatch):
    monkeypatch.setattr(config, "refresh_windows_path", lambda: None)
    row = health._row
    for name in ("check_gpu", "check_manim", "check_disk"):
        monkeypatch.setattr(health, name, lambda: row("x", "x", True))
    monkeypatch.setattr(health, "check_ffmpeg", lambda cfg: [row("ffmpeg", "ffmpeg", False)])
    monkeypatch.setattr(health, "check_drama3", lambda cfg: row("drama3", "Drama 3", True))
    monkeypatch.setattr(health, "check_voices", lambda cfg: row("voices", "Voices", False))
    monkeypatch.setattr(health, "check_brain", lambda cfg: [row("cloud", "Cloud", None, "none chosen", needed=False)])
    monkeypatch.setattr(health, "check_acestep", lambda cfg: row("acestep", "ACE", None, needed=False))
    monkeypatch.setattr(health, "check_comfyui", lambda cfg: row("comfyui", "Comfy", None, needed=False))
    monkeypatch.setattr(health, "check_whisper", lambda cfg=None: row("whisper", "W", None, needed=False))
    got = {r["id"]: r["install"] for r in health.run({})["checks"]}
    assert got["ffmpeg"] == "ffmpeg" and got["acestep"] == "acestep" and got["whisper"] == "whisper"
    assert got["drama3"] is None and got["voices"] is None and got["cloud"] is None and got["comfyui"] is None
