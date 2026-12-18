#!/usr/bin/env bash
# Runs a hook script with whichever Python this machine has: the render env on the studio PCs, else python3/python.
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
for py in "$root/tools/.venv/Scripts/python.exe" "$root/tools/.venv/bin/python" python3 python; do
  if command -v "$py" >/dev/null 2>&1 || [ -x "$py" ]; then exec "$py" "$here/$1"; fi
done
exit 0   # no Python: never block the session over a missing hook runtime
