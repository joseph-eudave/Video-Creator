"""Toolbox v2 (research/10-toolbox-v2-any-topic.md): topic guides instead of a fixed music focus, an anchor kept on
screen, pictures of real things (icons, photos, Blender objects, EffectCraft titles) and the overlay layer.
No network, GPU, Blender or EffectCraft: every fetch and command is faked or only built."""
import json
from pathlib import Path

import pytest

from brain import prompts, schemas, topic_guides, writer
from visuals import assets, beats, overlays


# ----------------------------------------------------------------------------- topic guides
@pytest.fixture
def gdir(tmp_path):
    d = tmp_path / "guides"
    d.mkdir()
    (d / "_template.md").write_text("# Guide name\n\nAudience: \n", encoding="utf-8")
    (d / "general.md").write_text("# General\n\nAudience: curious adults\n", encoding="utf-8")
    (d / "investing.md").write_text("# Investing\n\nAudience: young savers\n\n- no music analogies\n", encoding="utf-8")
    (d / "music.md").write_text("# Music\n\nAudience: music beginners\n", encoding="utf-8")
    (d / "cars.md").write_text("# Cars\n\nAudience: car fans\n", encoding="utf-8")
    return d


def test_guides_are_listed_with_name_and_audience_and_the_template_is_hidden(gdir):
    gs = {g["id"]: g for g in topic_guides.list_guides(gdir)}
    assert set(gs) == {"general", "investing", "music", "cars"}
    assert gs["investing"] == {"id": "investing", "name": "Investing", "audience": "young savers"}


def test_a_topic_picks_its_guide_from_its_words(gdir):
    assert topic_guides.pick("what is bitcoin", gdir) == "investing"
    assert topic_guides.pick("qué es una inversión compuesta", gdir) == "investing"
    assert topic_guides.pick("inversión de acordes en el piano", gdir) == "music"
    assert topic_guides.pick("how a turbo works in a car", gdir) == "cars"
    assert topic_guides.pick("la cartera de inversión", gdir) == "investing"      # "car" never matches "cartera"
    assert topic_guides.pick("why the sky is blue", gdir) == "general"


def test_unknown_guide_falls_back_to_general(gdir):
    assert topic_guides.load("nope", gdir).startswith("# General")
    assert topic_guides.load(None, gdir).startswith("# General")
    assert topic_guides.load("../secrets", gdir).startswith("# General")


def test_saving_a_guide_sets_the_old_version_aside(gdir, tmp_path):
    kept = tmp_path / "kept"
    topic_guides.save("investing", "# Investing\n\nAudience: everyone\n", gdir, kept)
    assert "everyone" in (gdir / "investing.md").read_text(encoding="utf-8")
    old = list(kept.glob("investing-*.md"))
    assert len(old) == 1 and "young savers" in old[0].read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        topic_guides.save("Bad Name!", "# X\n", gdir, kept)
    with pytest.raises(ValueError):
        topic_guides.save("ok", "no heading", gdir, kept)


def test_the_planner_no_longer_forces_music_and_carries_the_guide():
    p = prompts.plan({"topic": "what is bitcoin", "audience": "young savers"}, "RULES", 1, 1, 60, [],
                     "# Investing\n- no music analogies")
    assert "sound, music and audio for this channel" not in p
    assert "TOPIC GUIDE" in p and "no music analogies" in p
    assert "unless the topic or the guide asks" in p
    assert "music" not in prompts.SYSTEM.lower()


def test_every_writer_prompt_gets_the_topic_guide(monkeypatch, gdir):
    monkeypatch.setattr(topic_guides, "DIR", gdir)
    md = writer.with_guide("RULES", {"topic": "what is bitcoin"})
    assert md.startswith("RULES") and "# Investing" in md
    assert "# Music" in writer.with_guide("RULES", {"topic": "anything", "guide": "music"})


def test_shipped_guides_exist_and_say_who_watches():
    gs = {g["id"]: g for g in topic_guides.list_guides()}
    for gid in ("general", "music", "audio-engineering", "investing", "economy", "cars", "history"):
        assert gid in gs and gs[gid]["audience"], gid


def test_a_drafted_guide_reply_is_checked_by_its_schema():
    assert schemas.problems({"id": "rome", "markdown": "# Roman history\n\nAudience: anyone curious"}, schemas.TOPIC_GUIDE) == []
    assert schemas.problems({"id": "rome"}, schemas.TOPIC_GUIDE)


# ----------------------------------------------------------------------------- beats and anchor
SEGS = [{"id": "s01", "narration": "a", "visual": {"type": "icon", "name": "simple-icons:bitcoin", "label": "Bitcoin"}},
        {"id": "s02", "narration": "b", "visual": {"type": "icons", "names": ["fluent-emoji-flat:bank", "mdi:arrow-right",
                                                                            "fluent-emoji-flat:mobile-phone"]}},
        {"id": "s03", "narration": "c", "visual": {"type": "image", "query": "Hal Finney"}},
        {"id": "s04", "narration": "d", "visual": {"type": "object", "shape": "coin", "icon": "simple-icons:bitcoin"}},
        {"id": "s05", "narration": "e", "visual": {"type": "title", "text": "Money without a bank"}}]


def test_new_picture_beats_pass_the_checker():
    assert beats.check(SEGS) == []


@pytest.mark.parametrize("visual, problem", [
    ({"type": "icons", "names": ["a:b"]}, "2 to 4"),
    ({"type": "icons", "names": ["a:b", "c:d"], "labels": ["x", "y", "z"]}, "more labels"),
    ({"type": "object"}, "needs shape"),
    ({"type": "object", "shape": "pyramid"}, "needs shape"),
    ({"type": "title", "text": "one two three four five six seven eight nine ten eleven"}, "over 10 words"),
])
def test_bad_picture_beats_are_rejected(visual, problem):
    errs = beats.check([{"id": "s01", "narration": "x", "visual": visual}])
    assert any(problem in e for e in errs), errs


def test_the_reply_schema_knows_the_new_beats():
    seg = {"id": "s01", "narration": "x", "visual": {"type": "icon"}}
    assert any("name" in p for p in schemas.problems({"title": "t", "segments": [seg]}, schemas.SCRIPT))
    seg["visual"]["name"] = "mdi:bank"
    assert schemas.problems({"title": "t", "segments": [seg]}, schemas.SCRIPT) == []


def test_model_names_for_pictures_are_repaired():
    segs = [{"id": "s01", "narration": "x", "visual": {"type": "photo", "search": "Rome"}},
            {"id": "s02", "narration": "y", "visual": {"type": "logo", "icon": "simple-icons:tesla"}},
            {"id": "s03", "narration": "z", "visual": {"type": "title_card", "text": "Hook"}}]
    beats.repair(segs)
    assert segs[0]["visual"]["type"] == "image" and segs[0]["visual"]["query"] == "Rome"
    assert segs[1]["visual"]["type"] == "icon" and segs[1]["visual"]["name"] == "simple-icons:tesla"
    assert segs[2]["visual"]["type"] == "title"


def _script(anchor):
    return {"segments": [{"id": f"s0{i}", "narration": "x", "visual": {"type": "statement", "text": "x"}} for i in range(1, 6)],
            "anchor": anchor}


def test_a_keyboard_anchor_covers_its_range():
    sc = _script({"type": "keyboard", "notes": ["C4", "E4", "G4"], "from": "s02", "to": "s04", "place": "top"})
    assert beats.check_anchor(sc) == []
    a, ids = beats.anchor_range(sc)
    assert a["type"] == "keyboard" and ids == {"s02", "s03", "s04"}


@pytest.mark.parametrize("anchor, problem", [
    ({"type": "car", "from": "s01", "to": "s02"}, "not one of"),
    ({"type": "keyboard", "from": "s01", "to": "s02"}, "needs notes"),
    ({"type": "keyboard", "notes": ["H9"], "from": "s01", "to": "s02"}, "must look like"),
    ({"type": "icon", "name": "mdi:car", "from": "s03", "to": "s03"}, "at least 2 segments"),
    ({"type": "icon", "name": "mdi:car", "from": "s04", "to": "s02"}, "at least 2 segments"),
    ({"type": "icon", "name": "mdi:car", "from": "s01", "to": "s09"}, "not a segment id"),
    ({"type": "icon", "name": "mdi:car", "from": "s01", "to": "s02", "place": "middle"}, "place"),
])
def test_broken_anchors_are_caught(anchor, problem):
    errs = beats.check_anchor(_script(anchor))
    assert any(problem in e for e in errs), errs
    assert beats.anchor_range(_script(anchor)) == (None, set())


def test_scripts_without_an_anchor_are_unchanged():
    assert beats.check_anchor({"segments": []}) == [] and beats.anchor_range({"segments": []}) == (None, set())


def test_the_anchor_takes_part_of_the_stage_and_beats_get_the_rest():
    full = (7.0, 7.6, 0.0, 0.9)                         # the phone stage in lesson_scene.py
    a, b = beats.split_stage("top", full, vertical=True)
    assert a[0] == b[0] == 7.0 and a[3] > b[3]           # anchor above, beats below
    assert a[3] + a[1] / 2 == pytest.approx(0.9 + 3.8)   # flush with the top of the stage
    assert b[3] - b[1] / 2 == pytest.approx(0.9 - 3.8)   # beats reach the bottom
    assert a[1] + b[1] < 7.6                             # with a gap between them
    a, b = beats.split_stage("top", (12.0, 5.2, 0.0, 0.3), vertical=False)
    assert a[2] < b[2] and a[1] == b[1] == 5.2           # 16:9: top turns into left
    a, b = beats.split_stage("right", full, vertical=True)
    assert a[3] < b[3]                                   # phone: right turns into bottom


def test_the_dsl_tells_the_writer_about_pictures_and_anchors():
    for word in ('"type":"icon"', '"type":"icons"', '"type":"image"', '"type":"object"', '"type":"title"', "ANCHOR",
                 "simple-icons", "fluent-emoji-flat"):
        assert word in beats.DSL_DOC, word


# ----------------------------------------------------------------------------- icons and photos
class FakeNet:
    def __init__(self, sets=None, icons=(), search=(), commons=None, files=None):
        self.sets = sets or {"mdi": "Apache-2.0", "simple-icons": "CC0-1.0", "fluent-emoji-flat": "MIT",
                             "noto": "Apache-2.0"}
        self.icons, self.search, self.commons, self.files, self.urls = set(icons), list(search), commons, files or {}, []

    def __call__(self, url):
        self.urls.append(url)
        if "/collections?prefixes=" in url:
            p = url.split("=")[-1]
            return json.dumps({p: {"name": p, "license": {"spdx": self.sets.get(p, "CC-BY-SA-4.0"), "url": "u"},
                                   "palette": p.startswith("fluent")}} if p in self.sets else {}).encode()
        if "/search?" in url:
            return json.dumps({"icons": self.search}).encode()
        if url.endswith(".svg"):
            name = url.split("iconify.design/")[1][:-4].replace("/", ":")
            if name in self.icons:
                return b'<svg viewBox="0 0 24 24"><path fill="currentColor" d="M0 0h24v24H0z"/></svg>'
            raise OSError("404")
        if "commons.wikimedia.org" in url:
            return json.dumps(self.commons).encode()
        if url in self.files:
            return self.files[url]
        raise OSError(f"no fake for {url}")


def test_an_icon_is_cached_with_its_licence(tmp_path):
    net = FakeNet(icons={"simple-icons:bitcoin"})
    got = assets.resolve_icon("simple-icons:bitcoin", tmp_path, net)
    svg = Path(got["svg"])
    assert svg.exists() and b"currentColor" not in svg.read_bytes()        # recolourable in the scene
    rec = json.loads(Path(str(svg) + ".licence.json").read_text())
    assert rec["licence"] == "CC0-1.0" and rec["commercial_ok"] and "mark belongs to its owner" in rec["note"]
    n = len(net.urls)
    assert assets.resolve_icon("simple-icons:bitcoin", tmp_path, net)["svg"] == got["svg"]
    assert len(net.urls) == n                                               # second time: no network


def test_a_missing_icon_gets_the_closest_whole_word_match(tmp_path):
    net = FakeNet(icons={"mdi:wallet", "simple-icons:adminer"}, search=["simple-icons:adminer", "mdi:wallet-outline",
                                                                         "mdi:wallet"])
    got = assets.resolve_icon("mdi:bitcoin-wallet", tmp_path, net)
    assert got["name"] == "mdi:wallet"                                      # not "adminer", fewest extra words first


def test_icons_from_sets_that_need_credit_or_share_alike_are_refused(tmp_path):
    net = FakeNet(sets={"mdi": "CC-BY-SA-4.0"}, icons={"mdi:bank"})
    assert assets.resolve_icon("mdi:bank", tmp_path, net) is None
    net = FakeNet(icons={"openmoji:bank"})
    assert assets.resolve_icon("openmoji:bank", tmp_path, net) is None      # not an allowed set at all


@pytest.mark.parametrize("code, short, ok, credit", [
    ("cc0", "CC0", True, False), ("pd", "Public domain", True, False), ("cc-by-4.0", "CC BY 4.0", True, True),
    ("cc-by-2.0", "CC BY 2.0", True, True), ("cc-by-sa-4.0", "CC BY-SA 4.0", False, False),
    ("cc-by-nc-2.0", "CC BY-NC 2.0", False, False), ("", "", False, False), ("gfdl", "GFDL", False, False)])
def test_commons_licences(code, short, ok, credit):
    assert assets.commons_licence_ok(code, short) == (ok, credit)


def _page(i, title, lic, short, artist="<a href='x'>Ann Author</a>", width=2000, mime="image/jpeg"):
    return {"index": i, "title": title, "imageinfo": [{
        "width": width, "mime": mime, "url": f"https://upload/{i}.jpg", "thumburl": f"https://thumb/{i}.jpg",
        "descriptionurl": f"https://commons/{i}", "extmetadata": {"License": {"value": lic},
                                                                "LicenseShortName": {"value": short},
                                                                "Artist": {"value": artist}}}]}


def test_a_photo_skips_share_alike_and_keeps_a_credit_line(tmp_path):
    commons = {"query": {"pages": {"1": _page(1, "File:A.jpg", "cc-by-sa-4.0", "CC BY-SA 4.0"),
                                   "2": _page(2, "File:B.jpg", "cc-by-2.0", "CC BY 2.0"),
                                   "3": _page(3, "File:C.jpg", "cc0", "CC0")}}}
    net = FakeNet(commons=commons, files={"https://thumb/2.jpg": b"jpegdata"})
    got = assets.resolve_image("bitcoin mining", tmp_path, net)
    assert Path(got["path"]).read_bytes() == b"jpegdata"
    assert got["credit"] == "Ann Author, CC BY 2.0, Wikimedia Commons"
    rec = got["record"]
    assert rec["attribution_required"] and rec["credit_line"] == got["credit"] and rec["commercial_ok"]


def test_offline_pictures_are_left_out_not_fatal(tmp_path):
    def offline(url):
        raise OSError("offline")
    sc = {"segments": SEGS, "anchor": {"type": "image", "query": "Satoshi", "from": "s01", "to": "s02"}}
    man = assets.prepare(sc, tmp_path, offline, log=lambda *_: None)
    assert man["icons"] == {} and man["images"] == {}
    assert "image 'Satoshi'" in " ".join(man["missing"]) and "icon simple-icons:bitcoin" in man["missing"]


def test_the_manifest_collects_beats_anchor_and_object_faces():
    sc = {"segments": SEGS, "anchor": {"type": "icon", "name": "fluent-emoji-flat:coin", "from": "s01", "to": "s02"}}
    need = assets.wanted(sc)
    assert set(need["icons"]) == {"simple-icons:bitcoin", "fluent-emoji-flat:bank", "mdi:arrow-right",
                                  "fluent-emoji-flat:mobile-phone", "fluent-emoji-flat:coin"}
    assert need["images"] == ["Hal Finney"]


# ----------------------------------------------------------------------------- overlay clips
def test_overlays_are_placed_only_where_a_clip_exists():
    placements = [{"sid": "s04", "kind": "object", "t0": 10.0, "t1": 14.5, "x": 100, "y": 400, "w": 880, "h": 880},
                  {"sid": "s05", "kind": "title", "t0": 2.0, "t1": 5.0, "x": 40, "y": 300, "w": 1000, "h": 640},
                  {"sid": "s09", "kind": "title", "t0": 20.0, "t1": 22.0, "x": 0, "y": 0, "w": 500, "h": 300}]
    clips = {"s04": {"frames": "c/f_%04d.png", "fps": 24, "loop": True, "start_number": 1},
             "s05": {"frames": "t/f_%05d.png", "fps": 30, "loop": False}}
    js = overlays.jobs(placements, clips)
    assert [j["sid"] for j in js] == ["s05", "s04"]                       # time order, s09 has no clip
    cmd = overlays.command("ffmpeg", Path("render.mp4"), js, Path("out.mp4"), ["-c:v", "libx264"])
    i = cmd.index("c/f_%04d.png")
    assert cmd[i - 7:i] == ["-stream_loop", "-1", "-framerate", "24", "-start_number", "1", "-i"]   # turntable loops
    j = cmd.index("t/f_%05d.png")
    assert "-stream_loop" not in cmd[j - 4:j]                                 # the title plays once
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert "enable='between(t,2.000,5.000)'" in graph and "enable='between(t,10.000,14.500)'" in graph
    assert "setpts=PTS-STARTPTS+10.000/TB" in graph and "[vout]" in graph and "alpha=1" in graph


def test_no_placements_leave_the_render_alone(tmp_path):
    base = tmp_path / "render.mp4"
    assert overlays.composite("ffmpeg", base, tmp_path / "missing.json", {"s01": {}}, tmp_path / "o.mp4", []) == base
    (tmp_path / "p.json").write_text("[]")
    assert overlays.composite("ffmpeg", base, tmp_path / "p.json", {"s01": {}}, tmp_path / "o.mp4", []) == base


def test_effectcraft_title_recipe():
    from engines import effectcraft_title as ec
    st = ec.steps("Money without a bank", "nope", 4.2)
    assert [s["command"] for s in st] == ["comp.new", "layer.newText", "layer.applyTextPreset"]
    assert st[0]["params"]["duration"] == 4.2 and st[2]["params"]["preset"] == "bounceInWords"   # unknown preset
    assert ec.key("A", "blurIn", 3) != ec.key("B", "blurIn", 3)
    assert ec.render({"engines": {"visuals": {"effectcraft": {"enabled": False}}}}, "x", 3, Path(".")) is None


def test_blender_turntable_command_and_cc0_model_search(tmp_path):
    from engines import blender_shot as bs
    cmd = bs.command("blender.exe", tmp_path / "spec.json", tmp_path / "out")
    assert cmd[:5] == ["blender.exe", "-b", "--factory-startup", "--python-exit-code", "1"]
    assert cmd[cmd.index("--") + 1:] == ["--spec", str(tmp_path / "spec.json"), "--out", str(tmp_path / "out")]
    assert bs.spec_for({"shape": "block"}, "i.svg", None)["shape"] == "block"
    assert bs.spec_for({"model": "car"}, None, "m.gltf")["shape"] is None
    idx = {"car_01": {"name": "Vintage Car", "tags": ["vehicle"], "categories": ["transport"]},
           "chair": {"name": "Wooden Chair", "tags": ["furniture"], "categories": []}}
    files = {"car_01": {"gltf": {"1k": {"gltf": {"url": "https://dl/car.gltf",
                                                 "include": {"textures/a.jpg": {"url": "https://dl/a.jpg"}}}}}}}

    def get(url):
        if url.endswith("/assets?t=models"):
            return json.dumps(idx).encode()
        if "/files/" in url:
            return json.dumps(files[url.rsplit("/", 1)[1]]).encode()
        return b"data"
    m = bs.find_model("an old vintage car", tmp_path, get)
    assert m["id"] == "car_01" and Path(m["gltf"]).exists()
    assert (Path(m["gltf"]).parent / "textures" / "a.jpg").exists() and m["record"]["licence"] == "CC0-1.0"
    assert bs.find_model("rocket", tmp_path, get) is None                  # no name word matches: no model
    assert bs.find_model("vintage microphone diaphragm close up", tmp_path, get) is None   # "vintage" alone: no
    assert bs.find_model("wooden stool", tmp_path, get) is None                          # "wooden" alone: no


def test_no_blender_means_no_clip():
    from engines import blender_shot as bs
    assert bs.render({"engines": {"visuals": {"blender": {"enabled": False}}}}, {"shape": "coin"}, Path("."), None,
                     lambda u: b"") is None


# ----------------------------------------------------------------------------- GUI
@pytest.fixture
def gui(tmp_path, monkeypatch, gdir):
    from gui import server
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(topic_guides, "DIR", gdir)
    monkeypatch.setattr(topic_guides, "KEPT", tmp_path / "kept")
    return server


def test_new_topic_passes_the_chosen_guide(gui):
    cfg = {"formats": {"gui_duration_presets": [], "platform_profiles": {}}}
    args = gui.check_new_topic(cfg, {"topic": "What is bitcoin", "guide": "investing"})
    assert args[args.index("--guide") + 1] == "investing"
    assert "--guide" not in gui.check_new_topic(cfg, {"topic": "What is bitcoin"})
    for bad in ("../x", "nope"):
        with pytest.raises(ValueError):
            gui.check_new_topic(cfg, {"topic": "What is bitcoin", "guide": bad})


def test_guides_can_be_read_and_saved_from_the_gui(gui, gdir, tmp_path):
    st = gui.guides_state()
    assert {g["id"] for g in st["guides"]} >= {"investing", "music"} and st["template"].startswith("# Guide")
    assert gui.guide_text("music")["markdown"].startswith("# Music")
    with pytest.raises(ValueError):
        gui.guide_text("../../etc")
    gui.save_guide({"id": "Roman-History", "markdown": "# Roman history\n\nAudience: anyone\n"})
    assert (gdir / "roman-history.md").exists()


def test_the_gui_has_a_topic_guides_tab_and_sends_the_guide():
    from gui import server
    html = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    assert 'data-tab="guides"' in html and 'id="tab-guides"' in html and 'id="guide"' in html
    assert "guide: $('#guide').value" in html
    for route in ("/api/guides", "/api/guide_pick", "/api/guide_draft"):
        assert route in html


def test_a_cold_open_clip_does_not_fade_in():
    job = {"t0": 0, "t1": 3, "x": 0, "y": 0, "w": 100, "h": 100}
    assert "t=in" in overlays.filter_graph([job]) and "t=in" not in overlays.filter_graph([{**job, "cold": True}])
    assert "tpad" in overlays.filter_graph([job]) and "tpad" not in overlays.filter_graph([{**job, "loop": True}])
