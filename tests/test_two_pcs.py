"""Phase 8: no drive letters in the shared config, per-PC library index, setup files that parse."""
import json
import re

import pytest

from core import build, config
from sound import sfxlib


@pytest.fixture
def projects(tmp_path, monkeypatch):
    monkeypatch.setenv("VC_PROJECTS", str(tmp_path))
    return tmp_path


def test_projects_token_and_root_token(projects):
    assert config.local("{projects}/ACE-Step-1.5") == projects / "ACE-Step-1.5"
    assert config.local("{PROJECTS}\\models\\x.gguf") == projects / "models" / "x.gguf"
    assert config.local("{root}/library") == config.ROOT / "library"
    assert config.local("library") == config.ROOT / "library"


def test_old_studio_paths_still_resolve(projects):
    assert config.local("F:/projects/video creator/library") == config.ROOT / "library"
    assert config.local("F:\\projects\\no-such-tool\\build") == projects / "no-such-tool" / "build"


def test_projects_dir_from_local_settings(tmp_path, monkeypatch):
    monkeypatch.delenv("VC_PROJECTS", raising=False)
    monkeypatch.setattr(config, "ROOT", tmp_path / "video creator")
    monkeypatch.setattr(config, "_PROJECTS", {})
    (tmp_path / "video creator" / "config").mkdir(parents=True)
    assert config.projects_dir() == tmp_path                      # default: the folder next to the project
    monkeypatch.setattr(config, "_PROJECTS", {})
    (tmp_path / "video creator" / "config" / "pipeline.local.json").write_text(
        json.dumps({"paths": {"projects": "D:/work"}}), encoding="utf-8")
    assert str(config.projects_dir()).replace("\\", "/") == "D:/work"


def test_shared_config_has_no_drive_letters():
    text = (config.ROOT / "config" / "pipeline.json").read_text(encoding="utf-8")
    # Installed programs (C:/Program Files/...) are the same on both PCs; anything else must use a token.
    assert not re.search(r'"[A-Za-z]:[\\/](?!Program Files)', text)


def test_scripts_have_no_studio_paths():
    for p in list(config.ROOT.glob("*.bat")) + list((config.ROOT / "tools").rglob("*.ps1")):
        if p.name in {"RESUME SINE WAVE.bat", "TEST NEXT TOPIC.bat", "FILMCRAFT PROBE.bat", "FILMCRAFT TEST.bat",
                      "VOICE COMPARE.bat", "voice_compare.ps1"}:
            continue                                              # local-only test files, not in git
        assert not re.search(r"[Ff]:\\projects", p.read_text(encoding="utf-8", errors="replace")), p


def test_voice_cache_key_ignores_where_the_model_folder_is():
    a = build._model_key("F:/projects/models/Drama-3-GGUF/drama-3-Q3_K_S.gguf")
    b = build._model_key("{projects}/models/Drama-3-GGUF/drama-3-Q3_K_S.gguf")
    c = build._model_key("D:\\ai\\drama-3-Q3_K_S.gguf")
    assert a == b == c == "drama-3-Q3_K_S.gguf"
    assert build._model_key("Qwen/Qwen3-TTS-12Hz-1.7B-Base") == "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
    assert build._model_key(None) is None


def test_library_index_is_per_pc_and_rebuilt_when_missing(tmp_path, monkeypatch):
    lib = tmp_path / "library"
    (lib / "sfx" / "whooshes").mkdir(parents=True)
    (lib / "sfx" / "whooshes" / "air.wav").write_bytes(b"RIFF0000WAVE")
    monkeypatch.setattr(sfxlib, "LIB", lib)
    monkeypatch.setattr(sfxlib, "INDEX", tmp_path / ".zwork" / "library-index.json")
    monkeypatch.setattr(sfxlib, "LEGACY_INDEX", lib / "index.json")
    monkeypatch.setattr(sfxlib, "_seconds", lambda f: 1.0)
    idx = sfxlib.load()                                           # no index yet: built on first use
    assert idx["count"] == 1 and sfxlib.INDEX.exists()
    assert not (lib / "index.json").exists()                     # nothing written into the shared folder
    sfxlib.INDEX.write_text("{broken", encoding="utf-8")
    assert sfxlib.load()["count"] == 1                            # a damaged index is rebuilt


def test_library_index_not_in_git():
    gi = (config.ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "library/index.json" in gi.splitlines()


def test_winget_configurations_parse():
    yaml = pytest.importorskip("yaml")
    for p in (config.ROOT / "config" / "winget").glob("*.dsc.yaml"):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        props = doc["properties"]
        assert props["configurationVersion"] == "0.2.0"
        for r in props["resources"]:
            assert r["resource"] == "Microsoft.WinGet.DSC/WinGetPackage"
            assert r["settings"]["source"] == "winget" and r["settings"]["id"]
