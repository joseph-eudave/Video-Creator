"""The GUI's brain is Claude through the Claude Code CLI (the owner's Claude plan) by default; the paid API is only
used when picked, `claude -p` never sees an API key, and each job shows which brain answered."""
import json
import subprocess
from pathlib import Path

from brain import llm
from gui import server

ROOT = Path(__file__).resolve().parents[1]


def test_claude_cli_order_never_reaches_the_paid_api():
    order = server.BRAIN_ORDERS["claude-cli"]
    assert order[0] == "claude-cli" and not {"claude-sdk", "cloud"} & set(order)
    assert server._brain_order(order) == "claude-cli" and server._brain_order([]) == "claude-cli"
    assert server._brain_order(server.BRAIN_ORDERS["claude"]) == "claude"      # the API order is still there to pick
    page = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    sel = page[page.index('<select id="setBrain">'):page.index("</select>", page.index('<select id="setBrain">'))]
    assert sel.index('value="claude-cli"') < sel.index('value="claude"') and "never the paid API" in sel


def test_the_shared_default_is_the_cli_on_the_plan():
    chain = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))["brain"]["chain"]
    assert chain[0] == "claude-cli" and "claude-sdk" not in chain and "cloud" not in chain


def test_claude_p_runs_without_api_key_variables(monkeypatch):
    seen = {}

    def run(cmd, **kw):
        seen.update(cmd=cmd, env=kw.get("env"))
        out = {"is_error": False, "result": "", "structured_output": {"ok": True}, "usage": {}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

    monkeypatch.setattr(llm.shutil, "which", lambda n: "C:/Users/x y/.local/bin/claude.exe")
    monkeypatch.setattr(llm.subprocess, "run", run)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("CLAUDE_CODE_USE_BEDROCK", "1")
    monkeypatch.setenv("PATH_KEPT_FOR_TEST", "yes")
    assert json.loads(llm._claude_cli("p", "s", "sonnet", 60, {"type": "object"})) == {"ok": True}
    env = seen["env"]
    assert "ANTHROPIC_API_KEY" not in env and "CLAUDE_CODE_USE_BEDROCK" not in env
    assert env["PATH_KEPT_FOR_TEST"] == "yes" and "--json-schema" in seen["cmd"]


def test_a_job_shows_the_brain_that_answered(tmp_path):
    log = tmp_path / "job 1.log"
    log.write_text("\n".join([
        "  brain: planner -> claude-cli (sonnet), 900 chars",
        "  brain: claude-cli failed, trying next (claude usage limit)",
        "  brain: planner -> lmstudio (qwen3.5-9b), 900 chars",
        "  brain: planner answered in 20s",
        "  brain: writer -> lmstudio (qwen3.5-9b), 20509 chars",
        "  brain: writer answered in 27s",
        "  brain: reviewer -> claude-cli (opus), 4000 chars",
        "  brain: reviewer answered in 9s",
    ]), encoding="utf-8")
    assert server.brains_used(log) == ["LM Studio qwen3.5-9b", "Claude CLI (plan) opus"]
    assert server.brains_used(tmp_path / "missing.log") == []
    view = server.jobs_view([{"id": "j1", "title": "t", "args": [], "status": "done", "log": str(log)}])
    assert view[0]["brains"] == ["LM Studio qwen3.5-9b", "Claude CLI (plan) opus"]
    page = (ROOT / "pipeline" / "gui" / "static" / "index.html").read_text(encoding="utf-8")
    assert "j.brains" in page
