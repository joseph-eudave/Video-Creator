"""Prepare the official Postiz docker-compose.yaml for this PC behind a Cloudflare Tunnel.

    python postiz_setup.py <compose dir> <public host, e.g. postiz.example.com>

Edits in place (keeps a .orig copy): public URLs -> https://<host>, a random JWT secret, API_LIMIT raised
so the pipeline is not throttled by Postiz itself (the platforms keep their own limits).
"""
import re
import secrets
import shutil
import sys
from pathlib import Path

d, host = Path(sys.argv[1]), sys.argv[2].strip().removeprefix("https://").rstrip("/")
f = d / "docker-compose.yaml"
if not (f.with_suffix(".yaml.orig")).exists():
    shutil.copy2(f, f.with_suffix(".yaml.orig"))
s = f.with_suffix(".yaml.orig").read_text(encoding="utf-8")
url = f"https://{host}"


def setv(text, key, value):
    pat = re.compile(rf"^(\s*{key}:\s*).*$", re.M)
    if not pat.search(text):
        raise SystemExit(f"{key} not found in docker-compose.yaml; the official file changed - edit it by hand")
    return pat.sub(lambda m: f"{m.group(1)}'{value}'", text, count=1)


s = setv(s, "MAIN_URL", url)
s = setv(s, "FRONTEND_URL", url)
s = setv(s, "NEXT_PUBLIC_BACKEND_URL", url + "/api")
old = re.search(r"^\s*JWT_SECRET:\s*'([0-9a-f]{64})'", f.read_text(encoding="utf-8"), re.M)
s = setv(s, "JWT_SECRET", old.group(1) if old else secrets.token_hex(32))   # rerun keeps sign-ins valid
try:
    s = setv(s, "API_LIMIT", "300")
except SystemExit:
    pass
f.write_text(s, encoding="utf-8")
print(f"docker-compose.yaml ready for {url}  (original kept as docker-compose.yaml.orig)")
