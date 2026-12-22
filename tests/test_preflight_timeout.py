"""The layout pre-check must give up at its timeout even when a grandchild keeps the output pipe open
(2026-12-21: MiKTeX's latex sat on a hidden install prompt and `vc write` waited for 45 minutes)."""
import sys
import time

from visuals import preflight


def test_timeout_with_grandchild_holding_the_pipe(tmp_path, monkeypatch):
    fake = tmp_path / "manim"
    fake.mkdir()
    (fake / "__init__.py").write_text("")
    (fake / "__main__.py").write_text(
        "import subprocess, sys, time\n"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        "time.sleep(60)\n")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    script = {"segments": [{"id": "s01", "narration": "x", "visual": {"type": "statement", "text": "x"}}]}
    t0 = time.time()
    assert preflight.run(script, python=sys.executable, timeout=2) == []
    assert time.time() - t0 < 20
