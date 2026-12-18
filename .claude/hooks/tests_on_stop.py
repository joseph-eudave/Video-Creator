"""Stop hook: if Python files changed in the working tree, run the fast tests before Claude finishes.
Exit 2 sends the failures back so Claude fixes them instead of reporting done. Runs once per stop."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    if data.get("stop_hook_active"):
        return 0
    try:
        changed = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True,
                                 timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if ".py" not in changed:
        return 0
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-m", "not gpu"], cwd=ROOT,
                           capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        return 0
    if r.returncode in (0, 5):          # 5 = no tests collected
        return 0
    if "No module named pytest" in r.stderr:
        return 0
    print("Tests fail after your changes; fix them before finishing:\n" + (r.stdout + r.stderr)[-4000:],
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
