"""SessionStart: where this checkout stands (useful when switching between the two PCs or a cloud session)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def git(*a) -> str:
    try:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def main() -> int:
    lines = [f"Branch: {git('branch', '--show-current') or '?'}", f"Last commit: {git('log', '-1', '--format=%h %s (%cr)')}"]
    st = git("status", "--short")
    lines.append("Uncommitted: " + (f"{len(st.splitlines())} files" if st else "none"))
    h = ROOT / "HANDOFF.md"
    if h.exists():
        text = h.read_text(encoding="utf-8", errors="replace")
        i = text.find("## Next")
        if i >= 0:
            lines.append(text[i:i + 1200])
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
