"""PostToolUse: run ruff on the Python file Claude just changed and show problems (never blocks)."""
import json
import shutil
import subprocess
import sys


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    path = str((data.get("tool_input") or {}).get("file_path") or "")
    if not path.endswith(".py"):
        return 0
    cmd = [shutil.which("ruff")] if shutil.which("ruff") else [sys.executable, "-m", "ruff"]
    try:
        r = subprocess.run([*cmd, "check", "--quiet", path], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if r.returncode not in (0, 1) or not r.stdout.strip():
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": "ruff found:\n" + r.stdout[-3000:]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
