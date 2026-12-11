"""The Claude Code guard hook refuses protected files through shell commands too, not only through Edit/Write."""
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guard", ROOT / ".claude" / "hooks" / "guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def _run(payload, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    return guard.main()


def test_edit_tools_still_blocked_by_path(monkeypatch):
    assert _run({"tool_name": "Write", "tool_input": {"file_path": "C:\\x\\config\\pipeline.local.json"}}, monkeypatch) == 2
    assert _run({"tool_name": "Edit", "tool_input": {"file_path": "pipeline/core/build.py"}}, monkeypatch) == 0


def test_shell_writes_to_protected_files_are_blocked():
    for cmd in ["echo {} > config/pipeline.local.json",
                "sed -i 's/a/b/' config/pipeline.local.json",
                "rm library/voices/en/anchor.wav",
                "cp other.wav ./library/voices/es/anchor.wav",
                "python -c \"open('topics/x/out/publish/l1-en/package.json','w').write('{}')\"",
                "Set-Content -Path config\\\\pipeline.local.json -Value '{}'",
                "mv lesson.fcproj old.fcproj"]:
        assert guard.check_command(cmd), cmd


def test_shell_never_names_secrets_even_to_read():
    for cmd in ["cat .env", "type data\\\\secrets\\\\token.json", "less config/google/client_secret_1.json"]:
        assert guard.check_command(cmd), cmd


def test_ordinary_commands_and_reads_pass():
    for cmd in ["python -m pytest -q", "git status", "cat config/pipeline.local.json",
                "ffprobe topics/x/out/publish/l1-en/l1-en.mp4", "ruff check .", "echo hi > notes.txt"]:
        assert guard.check_command(cmd) is None, cmd


def test_bash_payload_goes_through_main(monkeypatch):
    assert _run({"tool_name": "Bash", "tool_input": {"command": "rm library/voices/en/anchor.txt"}}, monkeypatch) == 2
    assert _run({"tool_name": "Bash", "tool_input": {"command": "git log -1"}}, monkeypatch) == 0
