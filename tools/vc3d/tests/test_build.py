"""Blender builds: slow (run with -m slow, or everything without -m)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.slow
@pytest.mark.parametrize("name", ["dynamic_mic", "woofer_6in5"])
def test_verify_passes(name):
    p = subprocess.run([sys.executable, "-I", "run.py", "verify", f"examples/{name}", "--no-pictures"],
                       cwd=ROOT, capture_output=True, text=True, timeout=900)
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["pass"], r


@pytest.mark.slow
def test_new_object_builds(tmp_path):
    name = "test_tmp_object"
    dst = ROOT / "examples" / name
    try:
        p = subprocess.run([sys.executable, "-I", "run.py", "new", name], cwd=ROOT,
                           capture_output=True, text=True, timeout=120)
        assert json.loads(p.stdout.strip().splitlines()[-1])["ok"]
        p = subprocess.run([sys.executable, "-I", "run.py", "build", f"examples/{name}"], cwd=ROOT,
                           capture_output=True, text=True, timeout=600)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        assert r["parts"] == ["body"]
    finally:
        import shutil
        shutil.rmtree(dst, ignore_errors=True)
