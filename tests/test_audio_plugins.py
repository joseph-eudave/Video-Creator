"""Real synth demos (sound/plugins.py + sound/vst_render.py): Surge XT through Pedalboard. The vocabulary, the
checks, the JUCE state codec and the batch worker are tested without the plugin; one test plays a real patch
when Surge XT and the render environment are installed (skipped in CI)."""
import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from sound import plugins, recipe
from visuals import beats

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = ROOT / "tools" / ".venv" / "Scripts" / "python.exe"


def synth(**kw):
    return {"type": "synth", "patch": "electric piano", "notes": ["C4", "E4", "G4"], **kw}


@pytest.mark.parametrize("src, problem", [
    (synth(patch="Alias Pornography"), "not one of"),             # raw factory names never reach the screen
    (synth(notes=[]), "needs notes"),
    (synth(notes=["H2"]), "must look like"),
    (synth(notes=["C4"] * 17), "at most 16"),
    (synth(play="strum"), "play 'strum'"),
    (synth(play="sequence"), "durations"),
    (synth(play="sequence", durations=[1, 1]), "durations"),
])
def test_bad_synth_sources_are_caught(src, problem):
    assert any(problem in e for e in plugins.check(src)), plugins.check(src)


def test_good_synth_sources_pass_and_reach_the_writer():
    assert plugins.check(synth()) == []
    assert plugins.check(synth(patch="Sync Lead", play="sequence", durations=[0.5, 0.5, 1])) == []  # any case
    seg = {"id": "s2", "narration": "x", "visual": {"type": "scope"}, "demo": {"source": synth(patch="disco")}}
    assert beats.check([seg])[0].startswith("s2: demo synth patch")
    assert "synth" in beats.SOURCES and "electric piano" in beats.DSL_DOC and "SYNTH_PATCHES" not in beats.DSL_DOC


def test_every_patch_word_is_plain_and_points_at_a_category():
    for word, (plugin, rel) in plugins.PATCHES.items():
        assert plugin in plugins.PLUGINS and word == word.lower()
        assert rel is None or rel.split("/")[0] in {"Keys", "Basses", "Leads", "Brass", "Pads", "Plucks"}


def test_chord_arp_and_sequence_timing():
    ev, dur = plugins.events(synth(dur=2))
    assert dur == 2 and sorted(t for k, _, t in ev if k == "on") == [0, 0, 0]
    assert {t for k, _, t in ev if k == "off"} == {1.6}
    ev, _ = plugins.events(synth(play="arp", dur=3))
    assert [round(t, 2) for k, _, t in ev if k == "on"] == [0, 0.8, 1.6]
    ev, dur = plugins.events(synth(play="sequence", durations=[0.5, 0.25, 1]))
    assert [t for k, _, t in ev if k == "on"] == [0, 0.5, 0.75] and dur == pytest.approx(2.35)
    assert [n for k, n, _ in ev if k == "on"] == [60, 64, 67]


def test_juce_base64_round_trips_and_marks_its_size():
    for data in (b"", b"\x01", b"sub3\x00\xff" * 37, bytes(range(256))):
        enc = plugins.juce_b64_encode(data)
        assert enc.startswith(f"{len(data)}.") and plugins.juce_b64_decode(enc) == data
    assert plugins.juce_b64_encode(b"\x01") == "1.A."                  # bit 0 first: 1 -> 'A', then the last 2 bits


def fxp(chunk: bytes, name=b"Test") -> bytes:
    head = b"CcnK" + struct.pack(">I", 52 + len(chunk)) + b"FPCh" + struct.pack(">I", 1) + b"cjs3" + \
        struct.pack(">II", 1, 1) + name.ljust(28, b"\0") + struct.pack(">I", len(chunk))
    assert len(head) == 60
    return head + chunk


def test_a_factory_patch_chunk_replaces_the_component_state():
    chunk = b"sub3" + b"\x00" * 28 + b"<?xml patch?>"
    assert plugins.fxp_chunk(fxp(chunk)) == chunk
    with pytest.raises(ValueError):
        plugins.fxp_chunk(b"RIFF" + b"\0" * 80)
    xml = ('<?xml version="1.0"?> <VST3PluginState><IComponent>' + plugins.juce_b64_encode(b"sub3old")
           + "</IComponent><IEditController>4.AAAA</IEditController></VST3PluginState>").encode()
    state = b"VC2!" + struct.pack("<I", len(xml)) + xml + b"\0"
    new = plugins.with_component(state, chunk)
    size = struct.unpack("<I", new[4:8])[0]
    body = new[8:8 + size].decode()
    assert new[:4] == b"VC2!" and new[8 + size:] == b"\0"
    comp = body.split("<IComponent>")[1].split("</IComponent>")[0]
    assert plugins.juce_b64_decode(comp) == chunk and "<IEditController>4.AAAA" in body


def test_the_loadable_file_is_inside_the_vst3_bundle(tmp_path):
    bundle = tmp_path / "video creator" / "Surge XT.vst3"                # spaces, as on the studio PCs
    inner = bundle / "Contents" / "x86_64-win" / "Surge XT.vst3"
    inner.parent.mkdir(parents=True)
    assert plugins.vst3_file(bundle) is None
    inner.write_bytes(b"dll")
    assert plugins.vst3_file(bundle) == inner and plugins.vst3_file(inner) == inner


def test_plugin_and_patch_folders_come_from_the_local_config(tmp_path):
    (tmp_path / "Keys").mkdir()
    (tmp_path / "Keys" / "EP 1.fxp").write_bytes(fxp(b"sub3"))
    cfg = {"engines": {"audio": {"plugins": {"surge-xt": {"patches": str(tmp_path), "vst3": str(tmp_path / "no")}}}}}
    assert plugins.patch_file("electric piano", cfg) == tmp_path / "Keys" / "EP 1.fxp"
    assert plugins.patch_file("init", cfg) is None
    with pytest.raises(FileNotFoundError):
        plugins.patch_file("organ", cfg)
    with pytest.raises(FileNotFoundError, match="not installed"):
        plugins.job(synth(), 48000, cfg)


def test_a_lesson_s_synth_demos_share_one_worker(tmp_path, monkeypatch):
    monkeypatch.setattr(plugins, "find", lambda p, cfg=None: Path("Surge XT.vst3"))
    monkeypatch.setattr(plugins, "patch_file", lambda w, cfg=None: None)
    runs = []

    def fake_run(cmd, **kw):
        runs.append(cmd)
        jobs = json.loads(Path(cmd[-1]).read_text(encoding="utf-8"))["jobs"]
        for j in jobs[:-1]:                                            # the last one "crashes"
            recipe.write_wav(Path(j["out"]), np.full((2, int(j["dur"] * j["sr"])), 0.1), j["sr"])
        return subprocess.CompletedProcess(cmd, 0, "", "[vst_render] failed: boom")
    monkeypatch.setattr(plugins.subprocess, "run", fake_run)
    a, b, c = synth(), synth(patch="organ"), synth(patch="fm bass", notes=["C2"])
    got = plugins.render_many([a, b, a, c], 48000, tmp_path / "work", log=lambda m: None)
    assert len(runs) == 1 and runs[0][1].endswith("vst_render.py")
    assert set(got) == {plugins.key(a), plugins.key(b)}               # deduplicated; the failed one is missing
    assert got[plugins.key(a)].shape == (2, int(3 * 0.8 / 0.8 * 48000))


def test_without_the_plugin_the_demo_still_plays_the_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(plugins, "find", lambda p, cfg=None: None)
    recipe.SYNTH_CACHE.clear()
    m = recipe.render_to({"source": synth(play="arp", dur=2)}, tmp_path / "d.wav")
    x, sr = recipe.read_wav(tmp_path / "d.wav")
    assert m["synth"]["engine"] == "fallback-saw" and "not installed" in m["synth"]["note"]
    assert x.shape[0] == 1 and abs(m["seconds"] - 2) < 0.01 and np.abs(x).max() > 0.5
    spec = np.abs(np.fft.rfft(x[0][: sr // 2]))                        # the first note (C4) is what sounds first
    assert abs(np.fft.rfftfreq(sr // 2, 1 / sr)[spec.argmax()] - 261.6) < 4


def test_compare_mode_knows_where_the_wet_synth_starts(tmp_path, monkeypatch):
    monkeypatch.setattr(plugins, "find", lambda p, cfg=None: None)
    m = recipe.render_to({"source": synth(play="sequence", durations=[0.5, 0.5]), "compare": "dry_then_wet",
                          "chain": [{"fx": "gain", "db": -3}]}, tmp_path / "d.wav")
    assert m["wet_start_s"] == pytest.approx(1.6 + 0.4)


@pytest.mark.skipif(not (VENV_PY.exists() and plugins.find("surge-xt")), reason="needs Surge XT + tools\\.venv")
def test_surge_xt_really_plays_two_different_patches(tmp_path):
    jobs = [{**plugins.job(synth(patch=p), 48000), "out": str(tmp_path / f"{i}.wav")}
            for i, p in enumerate(("electric piano", "init"))]
    (tmp_path / "jobs.json").write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
    r = subprocess.run(plugins.command(tmp_path / "jobs.json", str(VENV_PY)), capture_output=True, text=True,
                       timeout=600)
    assert r.returncode == 0, r.stderr
    (ep, _), (init, _) = (recipe.read_wav(tmp_path / f"{i}.wav") for i in range(2))

    def centroid(x):
        s = np.abs(np.fft.rfft(x.mean(0)))
        return float((s * np.fft.rfftfreq(x.shape[1], 1 / 48000)).sum() / s.sum())
    assert ep.shape[0] == 2 and np.abs(ep).max() > 0.1
    assert centroid(init) > 1.5 * centroid(ep)                         # init is a bright saw; the EP is mellow


def test_every_new_tool_s_licence_record_passes_the_gate(tmp_path):
    """Records written by the four 'adopt first' tools carry the gate's required fields and allowed licences."""
    import hashlib
    from engines import blender_shot, notation, trellis2
    from licence import REQUIRED_FIELDS, _denied_by_class
    data = b"#?RADIANCE"
    hd = blender_shot.find_hdri("studio_small_09", tmp_path, lambda u: json.dumps({"hdri": {"1k": {"hdr": {
        "url": "u", "md5": hashlib.md5(data).hexdigest()}}}}).encode() if "/files/" in u else data)["record"]
    synth_rec = {**plugins.record(synth()), "path": "demo.wav"}
    trellis_rec = {**trellis2.LICENCE, "path": "model.glb"}
    score_src = (ROOT / "pipeline" / "engines" / "notation.py").read_text(encoding="utf-8")
    assert '"licence": "own-render"' in score_src and notation.DOC
    for rec in (hd, synth_rec, trellis_rec):
        assert all(f in rec for f in REQUIRED_FIELDS), rec
        assert rec["commercial_ok"] is True and not _denied_by_class(rec["licence"]), rec
