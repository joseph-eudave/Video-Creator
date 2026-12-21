"""Sound library (pipeline/sound/sfximport.py, sfxlib.py): free recorded packs in library/sfx, normalised with a
licence sidecar per file, indexed without their raw downloads, and picked first by the sfx stage (Stable Audio 3
only for tags the library has nothing fitting for). Small synthetic WAVs; no GPU, network or ffmpeg."""
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest

from core import build, config
from sound import sfxcheck, sfximport, sfxlib, variety

SR = 48000


def tone(seconds=0.3, freq=600.0, level=0.3, rise=False, lead_s=0.1):
    """A decaying tone (a pop or a click) or a rising sweep, after lead_s of silence."""
    t = np.arange(int(SR * seconds)) / SR
    if rise:
        sig = np.sin(2 * np.pi * (200 + 400 * t / seconds) * t) * (t / seconds)
    else:
        sig = np.sin(2 * np.pi * freq * t) * np.exp(-t * 8 / seconds)
    return np.concatenate([np.zeros(int(SR * lead_s)), level * sig])[None, :]


def wav(path: Path, x, sr=SR) -> Path:
    variety._write(path, x, sr)
    return path


SOURCES = {"sources": {
    "zipped": {"title": "Zipped pack", "kind": "zip", "raw": "packs-dl/zipped.zip", "licence": "CC0-1.0",
               "licence_url": "https://creativecommons.org/publicdomain/zero/1.0/", "source_url": "https://example.org/zipped",
               "attribution_required": False, "credit_line": "Zipped Person", "skip": ["error"]},
    "loose": {"title": "Folder unpacked at the root", "kind": "zip", "raw": "Bundle-Part*", "licence": "Bundle licence",
              "source_url": "https://example.org/bundle", "attribution_required": True, "credit_line": "Sound by Loose",
              "conditions": ["never share the files themselves"], "include": ["WHSH"]},
    "pages": {"title": "One folder per page", "kind": "dir", "raw": "oga/ambience", "licence": "CC0-1.0",
              "page_url": "https://example.org/content/{folder}", "attribution_required": False, "tags": ["ambience"],
              "authors": {"park-ambiences": "Thimras"}},
    "absent": {"title": "Not downloaded", "kind": "zip", "raw": "nothing/here.zip", "licence": "CC0-1.0", "manual": True,
               "get": "by hand"}}}


@pytest.fixture()
def lib(tmp_path):
    """tmp library/sfx with a zip in raw/, a bundle folder at the root and a page folder in raw/."""
    root = tmp_path / "library" / "sfx"
    src = tmp_path / "src"
    wav(src / "pop_01.wav", tone(0.3))
    wav(src / "error_buzz.wav", tone(0.3, 200))
    noise = np.random.default_rng(1).uniform(-1, 1, (1, SR))
    wav(src / "noise_hiss.wav", noise)
    (root / "raw" / "packs-dl").mkdir(parents=True)
    with zipfile.ZipFile(root / "raw" / "packs-dl" / "zipped.zip", "w") as z:
        for f in ("pop_01.wav", "error_buzz.wav", "noise_hiss.wav"):
            z.write(src / f, f"Audio/{f}")
    wav(root / "Bundle-Part5" / "Air Moves" / "WHSH_Air Swoosh 01.wav", tone(0.5, 900))
    wav(root / "Bundle-Part5" / "Trains" / "TRN_Pass By.wav", tone(0.5, 300))
    wav(root / "raw" / "oga" / "ambience" / "park-ambiences" / "park_birds.wav", tone(6.0, 1200, lead_s=0.0))
    return root


def test_a_pack_is_normalised_into_packs_with_a_licence_sidecar_per_file(lib):
    rep = sfximport.import_source("zipped", root=lib, sources=SOURCES, log=lambda *_: None)
    out = lib / "packs" / "zipped"
    assert rep["imported"] == 1 and rep["broken"] == 1              # the hiss is noise; the error sound is skipped
    assert [p.name for p in out.glob("*.wav")] == ["pop_01.wav"]
    side = json.loads((out / "pop_01.wav.licence.json").read_text(encoding="utf-8"))
    assert side["licence"] == "CC0-1.0" and side["commercial_ok"] is True and side["source"] == "zipped"
    assert side["source_url"] == "https://example.org/zipped" and side["original"] == "Audio/pop_01.wav"
    assert {"pop"} <= set(side["tags"]) and side["imported"]
    assert abs(side["loud_db"] - sfximport.TARGET_DB) < 0.6 and side["peak_db"] <= sfximport.PEAK_DB + 0.01
    assert side["sync_s"] < 0.05                                     # leading silence trimmed: the hit is at the start
    assert side["harsh"] and "highs" in side["harsh"]               # numbers for the per-tag harshness check
    again = sfximport.import_source("zipped", root=lib, sources=SOURCES, log=lambda *_: None)
    assert again["kept"] == 1 and again["imported"] == 0           # a second import keeps what is there
    narrower = {"sources": {"zipped": dict(SOURCES["sources"]["zipped"], skip=["error", "pop_01"])}}
    pruned = sfximport.import_source("zipped", root=lib, sources=narrower, log=lambda *_: None)
    assert pruned["removed"] == 1 and not list(out.iterdir())     # a filtered-out copy goes, with its sidecar


def test_a_folder_the_owner_unpacked_into_library_sfx_is_read_in_place(lib):
    assert sfximport.raw_paths(lib, SOURCES["sources"]["loose"]) == [lib / "Bundle-Part5"]
    rep = sfximport.import_source("loose", root=lib, sources=SOURCES, log=lambda *_: None)
    assert rep["imported"] == 1                                      # only the include pattern (WHSH), not the train
    side = json.loads(next((lib / "packs" / "loose").glob("*.licence.json")).read_text(encoding="utf-8"))
    assert side["attribution_required"] is True and side["credit_line"] == "Sound by Loose"
    assert side["conditions"] == ["never share the files themselves"]


def test_a_page_folder_records_its_own_page_as_the_source(lib):
    sfximport.import_source("pages", root=lib, sources=SOURCES, log=lambda *_: None)
    side = json.loads(next((lib / "packs" / "pages").glob("*.licence.json")).read_text(encoding="utf-8"))
    assert side["source_url"] == "https://example.org/content/park-ambiences" and side["author"] == "Thimras"
    assert "ambience" in side["tags"] and side["seconds"] > 4


def test_a_missing_download_is_reported_not_an_error(lib):
    msgs = []
    rep = sfximport.import_source("absent", root=lib, sources=SOURCES, log=msgs.append)
    assert rep["missing"] and "by hand" in msgs[0]
    st = {r["source"]: r for r in sfximport.status(root=lib, sources=SOURCES)}
    assert st["absent"]["downloaded"] is False and st["zipped"]["downloaded"] is True and st["loose"]["downloaded"]


def test_credits_list_every_imported_source_and_the_required_lines(lib):
    for n in ("zipped", "loose"):
        sfximport.import_source(n, root=lib, sources=SOURCES, log=lambda *_: None)
    data = sfximport.credits(root=lib, sources=SOURCES)
    assert [r["source"] for r in data["sources"]] == ["loose", "zipped"]
    assert data["required_credits"] == ["Sound by Loose"] and data["optional_credits"] == ["Zipped Person"]
    md = (lib / "CREDITS.md").read_text(encoding="utf-8")
    assert "required: Sound by Loose" in md and "never share the files themselves" in md


@pytest.fixture()
def indexed(lib, tmp_path, monkeypatch):
    for n in ("zipped", "loose", "pages"):
        sfximport.import_source(n, root=lib, sources=SOURCES, log=lambda *_: None)
    wav(lib / "packs" / "zipped" / "stray_click.wav", tone(0.1))        # no sidecar: no licence known
    (tmp_path / "library" / "LICENCE.json").write_text(json.dumps({"licence": "royalty-free", "commercial_ok": True}),
                                                       encoding="utf-8")
    monkeypatch.setattr(sfxlib, "LIB", tmp_path / "library")
    monkeypatch.setattr(sfxlib, "INDEX", tmp_path / ".zwork" / "library-index.json")
    monkeypatch.setattr(sfxlib, "LEGACY_INDEX", tmp_path / "library" / "index.json")
    monkeypatch.setattr(sfximport, "library_root", lambda cfg=None: lib)
    monkeypatch.setattr(sfximport, "load_sources", lambda: SOURCES)
    return sfxlib.build(log=lambda *_: None)


def test_the_index_skips_downloads_and_trusts_only_pack_sidecars(indexed):
    files = {r["path"]: r for r in indexed["files"]}
    assert not [p for p in files if "/raw/" in p or "Bundle-Part5" in p]   # downloads never picked directly
    assert files["sfx/packs/zipped/pop_01.wav"]["commercial_ok"] is True
    assert files["sfx/packs/zipped/pop_01.wav"]["source"] == "zipped"
    assert files["sfx/packs/zipped/stray_click.wav"]["commercial_ok"] is False   # owner's declaration does not cover packs
    assert files["sfx/packs/loose/Air_Moves-WHSH_Air_Swoosh_01.wav"]["credit_line"] == "Sound by Loose"


def test_find_gives_each_tag_only_sounds_that_fit_it(indexed):
    assert [r["source"] for r in sfxlib.find("pop", idx=indexed)] == ["zipped"]
    assert [r["source"] for r in sfxlib.find("whoosh", idx=indexed)] == ["loose"]        # WHSH/swoosh -> whoosh
    assert [r["source"] for r in sfxlib.find("ambience", idx=indexed)] == ["pages"]      # 6 s fits an ambience
    assert sfxlib.find("click", idx=indexed) == []          # the stray click has no licence; nothing else is a click


def test_a_library_sound_too_harsh_for_its_tag_is_not_picked():
    rec = {"kind": "sfx", "seconds": 0.8, "tags": ["chime"], "harsh": {"highs": 0.5, "ring": 0.0, "ring_hz": 0.0}}
    assert "harsh highs" in sfxlib.fits(rec, "chime")
    assert sfxcheck.harsh_from({"highs": 0.01, "ring": 0.0, "ring_hz": 0.0}, "chime") is None
    assert "outside" in sfxlib.fits(dict(rec, seconds=2.0, harsh=None, tags=["ambience"]), "ambience")


def test_candidates_can_leave_generated_takes_out(indexed):
    gen = {"path": "sfx/generated/pop-1.wav", "root": "library", "kind": "sfx", "commercial_ok": True,
           "seconds": 0.3, "tags": ["pop", "generated"]}
    idx = {"files": indexed["files"] + [gen]}
    Path(sfxlib.LIB / gen["path"]).parent.mkdir(parents=True, exist_ok=True)
    wav(sfxlib.LIB / gen["path"], tone(0.3))
    both = sfxlib.candidates("pop", "lesson", 4, idx=idx)
    rec = sfxlib.candidates("pop", "lesson", 4, idx=idx, recorded_only=True)
    assert len(both) == 2 and [r["path"] for r in rec] == ["sfx/packs/zipped/pop_01.wav"]


# ------------------------------------------------------------------ the sfx stage: library first, Stable Audio after
def _lesson(tmp_path, n=4):
    d = tmp_path / "01-x"
    d.mkdir(parents=True, exist_ok=True)
    segs = [{"id": f"s{i:02d}", "narration": f"Line {i}."} for i in range(1, n + 1)]
    segs[1]["sfx"] = "pop"
    segs[2]["sfx"] = "rise"
    for lang in ("en", "es"):
        (d / f"script.{lang}.json").write_text(json.dumps({"segments": segs}), encoding="utf-8")
    L = build.Lesson("01-x", d, {})
    b = L.build_dir("en")
    b.mkdir(parents=True, exist_ok=True)
    (b / "timing.json").write_text(json.dumps({"segments": [
        {"id": f"s{i:02d}", "start_s": 4.0 * (i - 1), "fit_s": 3.5} for i in range(1, n + 1)]}), encoding="utf-8")
    return L


def test_each_cue_takes_a_fitting_library_sound_first_and_stable_audio_only_fills_gaps(indexed, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    jobs = []

    def stream(cmd, log, cwd=None, env=None):                  # stands in for Stable Audio 3: a WAV per job
        for j in json.loads(Path(cmd[cmd.index("--jobs") + 1]).read_text(encoding="utf-8")):
            jobs.append(j["tag"])
            wav(Path(j["out"]), tone(2.5, rise=True, lead_s=0.0), sr=44100)
    monkeypatch.setattr(build, "_stream", stream)
    py = tmp_path / "sa3-python.exe"
    py.write_text("")
    cfg = {"engines": {"fx": {"generate": {"default": "stable-audio-3-small-sfx", "stable-audio-3-small-sfx": {
        "enabled": True, "python": str(py), "takes": 2, "licence": "stable-audio-community", "seconds": {"default": 2.5},
        "prompts": {"rise": "a rising swell", "whoosh": "a soft whoosh", "pop": "a soft pop"}}}}},
        "audio": {"sfx": {"transitions": "whoosh", "rel_db": -14, "variety": False}}}
    L = _lesson(tmp_path)
    build.Sfx().run(build.Ctx(cfg, Path("."), {}, ["en"]), L, "en", lambda *_: None)
    items = json.loads((L.build_dir("en") / "sfx.json").read_text(encoding="utf-8"))
    by = {}
    for i in items:
        by.setdefault(i["tag"], []).append(Path(i["path"]))
    assert set(jobs) == {"rise"}                               # pop and whoosh came from the library
    assert all("packs" in p.parts for p in by["pop"] + by["whoosh"])
    assert all(p.parent.name == "generated" for p in by["rise"])
    cuts = {4.0 * k for k in range(1, 4)}                      # library whooshes peak ON the cut (their sync point),
    assert all(min(abs(i["at_s"] - c) for c in cuts) < 0.06 for i in items if i["tag"] == "whoosh")
    assert all(abs(i["at_s"] - 3.75) > 0.1 for i in items if i["tag"] == "whoosh")   # not 0.25 s early as before


def test_a_tag_in_the_file_name_and_a_video_pack_rank_first(monkeypatch):
    base = {"kind": "sfx", "commercial_ok": True, "seconds": 0.5, "root": "sound-library"}
    idx = {"files": [dict(base, path="a/whooshes/air_soft.wav", tags=["whooshes", "whoosh", "air", "soft"], source="ui"),
                     dict(base, path="b/zz_whoosh_soft.wav", tags=["zz", "whoosh", "soft"], source="ui"),
                     dict(base, path="c/zz_whoosh_soft.wav", tags=["zz", "whoosh", "soft"], source="kit", priority=2)]}
    monkeypatch.setattr(sfxlib, "resolve", lambda r: Path(__file__))     # every record "exists"
    assert [r["source"] + r["path"][0] for r in sfxlib.find("whoosh", idx=idx)] == ["kitc", "uib", "uia"]
