"""PreToolUse guard for Edit/Write/MultiEdit/NotebookEdit: refuse files that hold secrets or the owner's own work.
Exit 2 blocks the edit and tells Claude why. Native Windows has no Bash sandbox, so this is the hard stop."""
import json
import re
import sys

PROTECTED = [
    (r"(^|/)\.env(\..*)?$", "secrets file"),
    (r"(^|/)config/google/", "Google OAuth secrets"),
    (r"(^|/)data/secrets/", "secrets folder"),
    (r"\.(pem|key)$", "private key"),
    (r"(^|/)config/pipeline\.local\.json$", "this PC's own settings (edit by hand or through the GUI)"),
    (r"(^|/)library/voices/[^/]+/anchor\.(wav|txt)$", "channel narrator reference"),
    (r"\.fcproj$", "FilmCraft project (may hold hand edits)"),
    (r"(^|/)topics/[^/]+/out/", "generated output (rebuild it instead)"),
    (r"(^|/)tools/\.venv/", "render environment"),
]


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    ti = data.get("tool_input") or {}
    path = str(ti.get("file_path") or ti.get("notebook_path") or "").replace("\\", "/")
    for pat, why in PROTECTED:
        if re.search(pat, path, re.I):
            print(f"Blocked: {path} is a {why}. Ask the owner if this really needs to change.", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
