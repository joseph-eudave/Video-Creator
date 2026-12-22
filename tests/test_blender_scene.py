"""Blender scene beats (engines/blender_spec.py): the vocabulary any brain model writes, its checks, the defaults
that make a sloppy spec still render, the cache key and the command. No Blender is run here."""
import json
from pathlib import Path

import pytest

from engines import blender_spec as bs
from visuals import beats

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / ".claude" / "skills" / "blender-animation" / "examples"


def scene(**kw):
    return {"type": "scene", "style": "2d", "items": [{"kind": "shape", "shape": "coin"}], **kw}


def test_the_shipped_examples_are_valid_scenes():
    files = sorted(EXAMPLES.glob("*.json"))
    assert {f.name.split("-")[0] for f in files} == {"2d", "2.5d", "3d"}
    for f in files:
        beat = json.loads(f.read_text(encoding="utf-8"))
        assert bs.check(beat) == [], f.name
        assert beats.check([{"id": "s01", "narration": "x", "visual": beat}]) == [], f.name


@pytest.mark.parametrize("beat, problem", [
    (scene(style="4d"), "style"),
    (scene(camera="dolly_zoom"), "camera"),
    (scene(items=[]), "needs items"),
    (scene(items=[{"kind": "video"}]), "kind 'video'"),
    (scene(items=[{"kind": "shape", "shape": "blob"}]), "shape 'blob'"),
    (scene(items=[{"kind": "text"}]), "needs text"),
    (scene(items=[{"kind": "text", "text": "one two three four five six seven eight nine"}]), "over 8 words"),
    (scene(items=[{"kind": "line", "points": [[0, 0]]}]), "points"),
    (scene(items=[{"kind": "line", "points": [[0, 0], ["a", 1]]}]), "points"),
    (scene(items=[{"kind": "shape", "shape": "coin"}, {"kind": "arrow", "from": 0, "to": 5}]), "index of another item"),
    (scene(items=[{"kind": "shape", "shape": "coin", "enter": "explode"}]), "enter 'explode'"),
    (scene(items=[{"kind": "shape", "shape": "coin", "color": "chartreuse-ish"}]), "color"),
    (scene(camera="orbit"), "orbit needs style 3d"),
    (scene(items=[{"kind": "shape", "shape": "coin"}] * 13), "at most 12"),
])
def test_bad_scenes_are_caught_before_blender_starts(beat, problem):
    errs = bs.check(beat)
    assert any(problem in e for e in errs), errs


def test_scene_problems_reach_the_writer_through_the_beat_checker():
    errs = beats.check([{"id": "s03", "narration": "x", "visual": scene(style="4d")}])
    assert errs and errs[0].startswith("s03: scene style")


def test_the_writer_learns_the_scene_vocabulary_and_the_schema_enforces_it():
    assert '"type":"scene"' in beats.DSL_DOC and "SCENE_DOC_MARKER" not in beats.DSL_DOC
    for word in ("2.5d", "orbit", "slide_left", "coin", "draw"):
        assert word in beats.DSL_DOC
    sch = next(a for a in beats.beat_schema()["anyOf"] if a["properties"]["type"]["enum"] == ["scene"])
    assert sch["required"] == ["type", "items"]
    assert sch["properties"]["items"]["items"]["properties"]["kind"]["enum"] == list(bs.KINDS)


def test_a_sloppy_spec_is_clamped_and_filled_not_rejected():
    beat = {"style": "2.5d", "camera": "orbit", "items": [
        {"kind": "shape", "shape": "star", "at": [5, -9], "size": 40, "depth": 9, "start": 3, "color": "mint"},
        {"kind": "text", "text": "Hola"},
        {"kind": "shape", "shape": "coin", "enter": "draw", "finish": "metal"}]}
    spec = bs.normalize(beat, 4.0, 960, 960)
    a, t, c = spec["items"]
    assert spec["camera"] == "push_in"                     # orbit only in 3d
    assert a["at"] == [1.0, -1.0] and a["size"] == 1.0 and a["depth"] == 3.0
    assert a["start_frame"] == 1 + round(0.9 * spec["frames"])
    assert a["color"] == "#4FD1A5" and t["enter"] == "fade"
    assert c["enter"] == "grow" and c["finish"] == "flat"  # draw is for lines; metal is 3d only
    assert spec["frames"] == 96 and spec["fps"] == 24 and spec["w"] == spec["h"] == 960


def test_items_without_a_place_are_spread_across_the_shot():
    spec = bs.normalize(scene(items=[{"kind": "shape", "shape": s} for s in ("circle", "star", "ring")]), 3, 960, 960)
    xs = [i["at"][0] for i in spec["items"]]
    assert xs == sorted(xs) and xs[0] < 0 < xs[-1]
    starts = [i["start_frame"] for i in spec["items"]]
    assert starts == sorted(starts) and len(set(starts)) == 3      # they enter one after another


def test_missing_pictures_become_labelled_shapes_so_a_scene_renders_offline(tmp_path):
    png = tmp_path / "bank.png"
    png.write_bytes(b"png")
    beat = scene(style="3d", items=[{"kind": "icon", "name": "mdi:bank"}, {"kind": "icon", "name": "mdi:gone"},
                                    {"kind": "model", "model": "vintage car"}])
    spec = bs.normalize(beat, 4, 960, 960, {"icons": {"mdi:bank": str(png)}})
    bank, gone, car = spec["items"]
    assert bank["kind"] == "icon" and bank["file"] == str(png)
    assert gone["kind"] == "shape" and gone["shape"] == "sphere" and gone["label"] == "mdi:gone"
    assert car["kind"] == "shape" and car["label"] == "vintage car"


def test_arrows_to_missing_items_are_dropped():
    beat = scene(items=[{"kind": "shape", "shape": "coin"}, {"kind": "arrow", "from": 0, "to": 7}])
    spec = bs.normalize(beat, 4, 960, 960)
    assert [i["kind"] for i in spec["items"]] == ["shape"]


def test_lengths_are_capped_and_the_style_sets_quality():
    assert bs.normalize(scene(), 60, 960, 960)["frames"] == 15 * bs.FPS
    assert bs.normalize(scene(), 0.1, 960, 960)["frames"] == bs.FPS
    assert [bs.normalize(scene(style=s), 4, 960, 960)["samples"] for s in bs.STYLES] == [8, 12, 16]


def test_the_scene_asks_for_its_icons_photos_and_models():
    beat = scene(items=[{"kind": "icon", "name": "mdi:bank", "label": "Bank"}, {"kind": "image", "query": "Rome"},
                        {"kind": "model", "model": "vintage car"}, {"kind": "icon", "name": "mdi:bank"}])
    assert bs.wanted(beat) == {"icons": {"mdi:bank": "Bank"}, "images": ["Rome"], "models": ["vintage car"],
                              "hdri": None}                   # 2d: flat colour, never lit


def test_the_cache_key_follows_the_spec_the_files_and_the_script(tmp_path):
    png = tmp_path / "i.png"
    png.write_bytes(b"one")
    spec = bs.normalize(scene(items=[{"kind": "icon", "name": "x"}]), 4, 960, 960, {"icons": {"x": str(png)}})
    k1 = bs.key(spec)
    assert bs.key(spec) == k1
    png.write_bytes(b"two")
    assert bs.key(spec) != k1                               # a new icon file renders again
    assert bs.key(dict(spec, camera="pan_left")) != bs.key(spec)


def test_blender_runs_headless_with_our_script():
    cmd = bs.command("blender.exe", Path("s.json"), Path("out"))
    assert cmd[:5] == ["blender.exe", "-b", "--factory-startup", "--python-exit-code", "1"]
    assert cmd[cmd.index("-P") + 1].endswith("blender_scene.py")
    assert cmd[cmd.index("--") + 1:] == ["--spec", "s.json", "--out", "out"]


def test_no_blender_means_no_clip_and_the_beat_falls_back():
    cfg = {"engines": {"visuals": {"blender": {"enabled": False}}}}
    assert bs.render(cfg, scene(), 4, 960, 960, Path("."), get=lambda u: b"") is None


def test_a_cached_render_is_reused_without_running_blender(tmp_path, monkeypatch):
    spec = bs.normalize(scene(), 1, 64, 64)
    out = tmp_path / bs.key(spec)
    out.mkdir()
    (out / f"f_{spec['frames']:04d}.png").write_bytes(b"png")
    monkeypatch.setattr(bs.subprocess, "run", lambda *a, **k: pytest.fail("Blender must not run"))
    clip = bs.render_spec("blender.exe", spec, tmp_path)
    assert clip["frames"].endswith("f_%04d.png") and clip["loop"] is False
    assert clip["records"][0]["licence"] == "own-render"


def test_the_skill_documents_the_engine_and_credits_the_upstream_skills():
    skill = ROOT / ".claude" / "skills" / "blender-animation"
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: blender-animation\n") and "vc blender" in text
    up = skill / "references" / "upstream-terminalskills"
    assert "Apache License" in (up / "LICENSE").read_text(encoding="utf-8")
    assert "7e76370418c652bea0e656b351cdc1644b446fee" in (up / "README.md").read_text(encoding="utf-8")


# ---- Poly Haven lighting (HDRI): reports/3D AI assets and audio tools.md, "adopt first"
def test_metal_glass_and_models_get_a_studio_hdri_toon_and_flat_do_not():
    lit = scene(style="3d", items=[{"kind": "shape", "shape": "coin", "finish": "metal"}])
    assert bs.light_for(lit) == "studio"
    assert bs.light_for(scene(style="3d", items=[{"kind": "model", "model": "chair"}])) == "studio"
    assert bs.light_for(scene(style="3d")) == "none"                     # toon is emission: an HDRI changes nothing
    assert bs.light_for(scene(style="3d", light="sunset")) == "sunset"     # asked for: always
    assert bs.light_for({**lit, "light": "none"}) == "none"
    assert bs.light_for(scene(style="2.5d", light="sunset")) == "none"
    assert bs.wanted(lit)["hdri"] == bs.LIGHTS["studio"][0]


@pytest.mark.parametrize("beat, problem", [
    (scene(style="3d", light="disco"), "light 'disco'"),
    (scene(style="2d", light="sunset"), "light sunset needs style 3d"),
])
def test_bad_light_words_are_caught(beat, problem):
    assert any(problem in e for e in bs.check(beat)), bs.check(beat)


def test_the_hdri_reaches_the_render_spec_and_the_cache_key(tmp_path):
    hdr = tmp_path / "studio_small_09_1k.hdr"
    hdr.write_bytes(b"#?RADIANCE one")
    beat = scene(style="3d", items=[{"kind": "shape", "shape": "sphere", "finish": "glass"}])
    spec = bs.normalize(beat, 2, 480, 480, {"hdri": str(hdr)})
    assert spec["light"] == "studio" and spec["hdri"] == str(hdr) and spec["hdri_strength"] == 1.0
    k1 = bs.key(spec)
    hdr.write_bytes(b"#?RADIANCE two")
    assert bs.key(spec) != k1                                             # a new HDRI file renders again
    offline = bs.normalize(beat, 2, 480, 480, {"hdri": str(tmp_path / "missing.hdr")})
    assert offline["hdri"] is None and offline["light"] == "none"        # offline: the area lights, as before


def test_hdris_are_fetched_once_checked_by_md5_and_get_a_cc0_sidecar(tmp_path):
    import hashlib
    from engines import blender_shot
    data = b"#?RADIANCE\nfake"
    calls = []

    def get(url):
        calls.append(url)
        if url.endswith("/files/studio_small_09"):
            return json.dumps({"hdri": {"1k": {"hdr": {"url": "https://dl/x_1k.hdr",
                                                       "md5": hashlib.md5(data).hexdigest()}}}}).encode()
        return data
    got = blender_shot.find_hdri("studio_small_09", tmp_path, get)
    assert Path(got["hdr"]).read_bytes() == data and got["record"]["licence"] == "CC0-1.0"
    assert json.loads((Path(got["hdr"]).parent / "licence.json").read_text())["commercial_ok"] is True
    blender_shot.find_hdri("studio_small_09", tmp_path, get)
    assert len(calls) == 2                                                # cached: no second download
    with pytest.raises(ValueError, match="md5"):
        blender_shot.find_hdri("venice_sunset", tmp_path, lambda u: get(u.replace("venice_sunset", "studio_small_09"))
                               if "/files/" in u else b"corrupt")
    assert blender_shot.find_hdri("../etc", tmp_path, get) is None          # ids are plain words, never paths


def test_every_light_word_names_a_plain_poly_haven_id():
    import re
    for word, (pid, strength) in bs.LIGHTS.items():
        assert re.fullmatch(r"[a-z0-9_]+", pid) and 0 < strength <= 4, word
        assert word in bs.DOC


def test_turntables_are_lit_by_the_studio_hdri_and_it_is_in_their_cache_key(tmp_path):
    from engines import blender_shot
    hdr = tmp_path / "h.hdr"
    hdr.write_bytes(b"a")
    spec = blender_shot.spec_for({"shape": "coin"}, None, None, str(hdr))
    k1 = blender_shot.key(spec)
    hdr.write_bytes(b"b")
    assert spec["hdri"] == str(hdr) and blender_shot.key(spec) != k1


def test_a_label_moves_above_its_item_when_text_sits_under_it_and_a_model_keeps_its_turn():
    model = {"kind": "shape", "shape": "circle", "at": [0, 0.05], "size": 0.55, "label": "speaker cone"}
    under = {"kind": "text", "text": "push, pull, repeat", "at": [0, -0.75]}
    assert bs.normalize(scene(items=[model, under]), 4, 960, 960)["items"][0]["label_above"] is True
    assert bs.normalize(scene(items=[model, {**under, "at": [0, 0.9]}]), 4, 960, 960)["items"][0]["label_above"] is False
    assert bs.turn([65, 0, 25]) == [65, 0, 25] and bs.turn("up") == [0, 0, 0]


def test_a_sound_wave_bunches_the_air_without_carrying_it():
    np = pytest.importorskip("numpy")
    from engines import air
    d = np.linspace(0, 8, 400)
    w = air.Wave("play", 8.0, 6.0)
    path = np.array([w.shift(d, t) for t in np.arange(0, 6, 0.05)])
    assert np.abs(path).max() <= w.amp + 1e-9 < 0.05 * 8 and abs(path.mean()) < 0.1 * w.amp    # swings about its place
    assert (np.diff(d + path, axis=1) > 0).all()                                               # nobody overtakes
    p, gap = w.pressure(d, 2.0), np.diff(d + w.shift(d, 2.0))
    assert p.max() > 0.95 and gap[np.argmax(p)] < gap[np.argmin(p)]                            # high pressure = closer
    push, pull = air.Wave("push", 8.0, 6.0, 0.4), air.Wave("pull", 8.0, 6.0, 0.4)
    assert push.pressure(d, 3.0).min() > -1e-6 and pull.pressure(d, 3.0).max() < 1e-6
    assert abs(d[np.argmax(push.pressure(d, 3.0))] - push.pulse_at(3.0)) < 0.1 and push.pulse_at(0.1) is None
    assert set(bs.AIR_WAVES) == set(air.WAVES)


def test_air_is_checked_and_filled_in_and_a_speaker_is_never_a_shape():
    air = {"kind": "air", "wave": "play", "count": 99999, "box": [1, 1, 0, 0], "graph": "presión"}
    assert bs.check(scene(style="3d", items=[air])) == []
    assert any("3d" in e for e in bs.check(scene(items=[air])))
    assert any("wave" in e for e in bs.check(scene(style="3d", items=[{**air, "wave": "loud"}])))
    o = bs.normalize(scene(style="3d", items=[air]), 6, 1920, 1080)["items"][0]
    assert o["count"] == 3000 and o["box"][2] > o["box"][0] and o["graph"] == "presión" and o["mark"] == ""
    ball = {"kind": "shape", "shape": "cylinder", "label": "altavoz"}
    assert any("woofer" in e for e in bs.check(scene(style="3d", items=[ball])))


def test_a_climbing_wave_makes_a_scene_for_the_whole_vertical_frame():
    from core import build
    air = {"kind": "air", "wave": "play", "dir": "up"}
    beat = scene(style="3d", items=[air])
    assert bs.check(beat) == [] and bs.normalize(beat, 6, 1080, 1920)["items"][0]["dir"] == "up"
    assert any("dir" in e for e in bs.check(scene(style="3d", items=[{**air, "dir": "down"}])))
    tall, wide = (type("L", (), {"spec": {"visuals": {"orientation": o}}})() for o in ("vertical", "horizontal"))
    assert build.clip_px(tall, "scene", beat) == (1080, 1920) and build.clip_px(wide, "scene", beat) == build.WIDE_PX
    assert build.clip_px(tall, "scene", scene(style="3d", items=[{**air, "dir": "right"}])) == build.SCENE_PX


def test_our_own_models_are_found_by_their_words(tmp_path):
    import json

    from engines import blender_shot as shot
    d = tmp_path / "models" / "own" / "human_ear"
    d.mkdir(parents=True)
    (d / "model.glb").write_bytes(b"x")
    (d / "licence.json").write_text(json.dumps({"licence": "MIT", "commercial_ok": True}), encoding="utf-8")
    assert shot.made_model({"human", "ear"}, tmp_path)["id"] == "human_ear"
    assert shot.made_model({"grey", "ear"}, tmp_path) and not shot.made_model({"rabbit", "ear"}, tmp_path)
    assert shot.made_model({"grey"}, tmp_path) is None
    (d / "licence.json").write_text(json.dumps({"licence": "?", "commercial_ok": False}), encoding="utf-8")
    assert shot.made_model({"ear"}, tmp_path) is None
