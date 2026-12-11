import json
import subprocess

from brain import llm


def test_claude_cli_runs_without_tools_or_mcp_from_an_empty_folder(monkeypatch, tmp_path):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["cwd"] = cmd, kw.get("cwd")
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": '{"ok": true}'}), stderr="")

    monkeypatch.setattr(llm.shutil, "which", lambda _: "claude")
    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    assert llm._claude_cli("hi", "sys", None, 10) == '{"ok": true}'
    cmd = seen["cmd"]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in cmd
    assert "vc-brain-" in seen["cwd"]
