"""ffmpeg comes from PATH; a cut-down build earlier on PATH (TouchDesigner's, no lavfi) is skipped."""
import pytest

from core import config


def _path(monkeypatch, tmp_path, names):
    dirs = []
    for n in names:
        d = tmp_path / n
        d.mkdir()
        (d / ("ffmpeg.exe" if config.IS_WINDOWS else "ffmpeg")).write_bytes(b"")
        dirs.append(str(d))
    monkeypatch.setenv("PATH", config.os.pathsep.join(dirs))
    return dirs


def test_the_first_full_ffmpeg_on_path_wins_over_a_cut_down_one(tmp_path, monkeypatch):
    td, full = _path(monkeypatch, tmp_path, ["TouchDesigner", "Gyan"])
    monkeypatch.setattr(config, "_full_ffmpeg", lambda p: "Gyan" in p)
    assert config.ffmpeg({"tools": {"ffmpeg": None}}).startswith(full)


def test_with_only_cut_down_builds_the_first_is_used(tmp_path, monkeypatch):
    td, other = _path(monkeypatch, tmp_path, ["a", "b"])
    monkeypatch.setattr(config, "_full_ffmpeg", lambda p: False)
    assert config.ffmpeg({}).startswith(td)


def test_a_local_override_still_wins(tmp_path, monkeypatch):
    _path(monkeypatch, tmp_path, ["Gyan"])
    own = tmp_path / ("own.exe" if config.IS_WINDOWS else "own")
    own.write_bytes(b"")
    assert config.ffmpeg({"tools": {"ffmpeg": str(own)}}) == str(own)


def test_no_ffmpeg_anywhere_is_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="Gyan.FFmpeg"):
        config.ffmpeg({})


def test_a_missing_or_broken_binary_is_not_full():
    config._full_ffmpeg.cache_clear()
    assert config._full_ffmpeg("no-such-ffmpeg-here.exe") is False


def test_full_means_a_real_test_encode_succeeds(monkeypatch):
    import subprocess
    seen = []

    def run(cmd, **k):
        seen.append(cmd)
        return subprocess.CompletedProcess(cmd, 0 if "good" in cmd[0] else 1)
    monkeypatch.setattr(subprocess, "run", run)
    config._full_ffmpeg.cache_clear()
    assert config._full_ffmpeg("good-ffmpeg.exe") is True
    assert config._full_ffmpeg("cut-ffmpeg.exe") is False
    assert "lavfi" in seen[0] and "libx264" in seen[0]
    config._full_ffmpeg.cache_clear()
