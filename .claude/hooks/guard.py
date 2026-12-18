"""PreToolUse guard: refuse edits to files that hold secrets or the owner's own work.
Edit/Write/MultiEdit/NotebookEdit are checked by path. Bash and PowerShell commands are checked too: any command
that names a secrets file is refused, and a command that names another protected file is refused when it could
write to it (redirection, sed -i, rm, mv, cp, tee, Set-Content, ...). Exit 2 blocks the call and tells Claude why.
Native Windows has no Bash sandbox, so this is the hard stop. It is a guard against mistakes, not a sandbox."""
import json
import re
import shlex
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
SECRETS = 4                       # the first PROTECTED entries: never named in a shell command at all
WRITES = re.compile(r"(>|\btee\b|\bsed\b[^|;&]*\s-i|\brm\b|\bdel\b|\bmv\b|\bmove\b|\bcp\b|\bcopy\b|\btruncate\b|"
                    r"\btouch\b|\bdd\b|\bperl\b[^|;&]*\s-i|Set-Content|Add-Content|Out-File|Remove-Item|Move-Item|"
                    r"Copy-Item|Clear-Content|New-Item|WriteAll|open\([^)]*['\"][wa]|write_text|write_bytes|unlink)", re.I)


def _blocked_path(path: str) -> str | None:
    path = re.sub(r"/+", "/", path.replace("\\", "/"))
    for pat, why in PROTECTED:
        if re.search(pat, path, re.I):
            return why
    return None


def _words(cmd: str) -> list[str]:
    try:
        parts = shlex.split(cmd, posix=True)
    except ValueError:
        parts = cmd.split()
    out = []
    for p in parts:                                   # also split on shell punctuation glued to paths
        out += [w for w in re.split(r"[\s;|&<>()=,'\"`]+", p) if w]
    return out


def check_command(cmd: str) -> str | None:
    """Why a shell command is refused, or None."""
    writes = bool(WRITES.search(cmd))
    for w in _words(cmd):
        w = re.sub(r"/+", "/", w.replace("\\", "/"))
        while w.startswith("./"):
            w = w[2:]
        for i, (pat, why) in enumerate(PROTECTED):
            if re.search(pat, w, re.I) and (i < SECRETS or writes):
                return f"Blocked: the command touches {w}, a {why}. Ask the owner if this really needs to change."
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    ti = data.get("tool_input") or {}
    if data.get("tool_name") in ("Bash", "PowerShell") or ("command" in ti and "file_path" not in ti):
        why = check_command(str(ti.get("command") or ""))
        if why:
            print(why, file=sys.stderr)
            return 2
        return 0
    path = str(ti.get("file_path") or ti.get("notebook_path") or "")
    why = _blocked_path(path)
    if why:
        print(f"Blocked: {path} is a {why}. Ask the owner if this really needs to change.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
