"""Scene board (GUI): change one scene, preview it alone, remake the video (gui/server.py, core/build.py)."""
import json
from pathlib import Path

import pytest

from core import build
from gui import server

SCRIPT = {"title": "Filters", "segments": [
    {"id": "s01", "narration": "A filter removes some frequencies.", "visual": {"type": "statement", "text": "Filters"}},
    {"id": "s02", "narration": "A low-pass keeps the lows.", "visual": {"type": "plot", "expr": "sin(x)"},
     "on_screen": ["Low-pass"]}]}


def make_topic(root: Path, review=True) -> Path:
    t = root / "topics" / "filters"
    (t / "lessons" / "l1").mkdir(parents=True)
    (t / "topic.json").write_text(json.dumps({"topic": "Filters", "languages": ["en"], "script_review": review}))
    (t / "plan.json").write_text(json.dumps({"lessons": [{"id": "l1", "title": "Filters"}]}))
    (t / "lessons" / "l1" / "script.en.json").write_text(json.dumps(SCRIPT))
    return t


class Root(type(Path())):
    jobs: list


@pytest.fixture
def root(tmp_path, monkeypatch):
    r = Root(tmp_path)
    r.jobs = []
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "enqueue", lambda title, args: r.jobs.append(args) or f"job{len(r.jobs)}")
    make_topic(tmp_path)
    return r


def key(**kw):
    return {"slug": "filters", "lesson": "l1", "lang": "en", **kw}


def script(root):
    return json.loads((root / "topics" / "filters" / "lessons" / "l1" / "script.en.json").read_text(encoding="utf-8"))


def test_the_board_lists_every_scene_with_its_beat_timing_and_problems(root):
    b = root / "topics" / "filters" / "lessons" / "l1" / "build" / "en"
    b.mkdir(parents=True)
    (b / "timing.json").write_text(json.dumps({"segments": [{"id": "s01", "start_s": 0, "fit_s": 3.0},
                                                            {"id": "s02", "start_s": 3.0, "fit_s": 2.5}]}))
    (b / "render.mp4").write_bytes(b"mp4")
    st = server.board_state("filters", "l1", "en")
    assert [s["id"] for s in st["segments"]] == ["s01", "s02"]
    s2 = st["segments"][1]
    assert s2["visual"] == {"type": "plot", "expr": "sin(x)"} and s2["on_screen"] == ["Low-pass"]
    assert (s2["start_s"], s2["fit_s"]) == (3.0, 2.5) and s2["problems"] == [] and s2["preview"] is None
    assert st["render"].startswith("/files/topics/filters/lessons/l1/build/en/render.mp4?v=")
    assert "illustration" in st["types"] and "statement" in st["doc"]


def test_saving_one_scene_changes_only_that_scene_and_keeps_the_old_script(root):
    st = server.save_scene(key(segment="s02", narration="  A low-pass   keeps the bass. ", on_screen=["Low-pass", ""],
                               visual={"type": "statement", "text": "Keeps the lows"}))
    sc = script(root)
    assert sc["segments"][0] == SCRIPT["segments"][0]
    assert sc["segments"][1]["narration"] == "A low-pass keeps the bass."
    assert sc["segments"][1]["visual"] == {"type": "statement", "text": "Keeps the lows"}
    assert sc["segments"][1]["on_screen"] == ["Low-pass"]
    hist = list((root / "topics" / "filters" / "lessons" / "l1" / "history").glob("script.en.*.json"))
    assert len(hist) == 1 and json.loads(hist[0].read_text(encoding="utf-8")) == SCRIPT
    assert "job" not in st and root.jobs == []


def test_a_beat_that_cannot_be_drawn_needs_a_yes(root):
    r = server.save_scene(key(segment="s01", visual={"type": "illustration"}))
    assert r["needs_confirm"] and any("illustration needs prompt" in p for p in r["visual_problems"])
    assert script(root) == SCRIPT                                        # nothing saved
    server.save_scene(key(segment="s01", visual={"type": "illustration"}, anyway=True))
    assert script(root)["segments"][0]["visual"] == {"type": "illustration"}


def test_beat_aliases_are_repaired_and_reported(root):
    r = server.save_scene(key(segment="s01", visual='{"type": "drawing", "prompt": "a sieve"}'))
    assert script(root)["segments"][0]["visual"]["type"] == "illustration" and r["notes"]


def test_preview_queues_a_one_scene_render_and_remake_approves_and_rebuilds(root):
    st = server.save_scene(key(segment="s02", narration="A low-pass keeps the lows.", action="preview"))
    assert root.jobs[-1] == ["scene", "topics/filters", "--lesson", "l1", "--lang", "en", "--segment", "s02"]
    assert st["job"] == "job1" and "approved" not in script(root)           # unchanged line, nothing approved
    server.save_scene(key(segment="s01", narration="Filters remove some frequencies.", action="remake"))
    sc = script(root)
    assert root.jobs[-1] == ["build", "topics/filters", "--lesson", "l1", "--lang", "en"]
    assert sc["approved"]["hash"] == build.script_hash(sc) and "scene board" in sc["approved"]["by"]


def test_a_new_line_drops_an_old_approval(root):
    p = root / "topics" / "filters" / "lessons" / "l1" / "script.en.json"
    p.write_text(json.dumps(dict(SCRIPT, approved={"hash": build.script_hash(SCRIPT), "at": "x"})))
    server.save_scene(key(segment="s01", narration="Something new."))
    assert "approved" not in script(root)


@pytest.mark.parametrize("bad", [
    {"segment": "../s01"}, {"segment": "s09"}, {"segment": "s01", "action": "publish"},
    {"segment": "s01", "narration": ""}, {"segment": "s01", "on_screen": ["a", "b", "c", "d"]},
    {"segment": "s01", "visual": "{not json"}, {"segment": "s01", "visual": ["statement"]},
    {"segment": "s01", "slug": "../x"}])
def test_bad_input_is_refused(root, bad):
    with pytest.raises(ValueError):
        server.save_scene(key(**bad))
    assert script(root) == SCRIPT


def test_the_scene_route_goes_through_do_post():
    src = (Path(server.__file__)).read_text(encoding="utf-8")
    post = src[src.index("    def do_POST(self):"):src.index("_INSTANCE")]
    assert 'if u.path == "/api/scene":' in post and "return self._json(save_scene(b))" in post
    get = src[src.index("    def do_GET(self):"):src.index("    def do_POST(self):")]
    assert 'board_state(*_ids(' in get


def test_a_preview_renders_one_segment_at_low_quality_with_its_voice(tmp_path, monkeypatch):
    t = make_topic(tmp_path / "video creator")
    L = build.load_topic(t)[1][0]
    b = L.build_dir("en")
    (b / "voice").mkdir(parents=True)
    (b / "voice" / "s02.wav").write_bytes(b"RIFF")
    (b / "timing.json").write_text(json.dumps({"lead_in_s": 0.2, "segments": []}))
    seen = {}

    def fake_stream(cmd, log, cwd=None, env=None):
        seen.update(cmd=cmd, env=env)
        media = Path(cmd[cmd.index("--media_dir") + 1])
        out = media / "videos" / f"{cmd[cmd.index('-o') + 1]}.mp4"
        out.parent.mkdir(parents=True)
        out.write_bytes(b"mp4")
    runs = []
    monkeypatch.setattr(build, "_stream", fake_stream)
    monkeypatch.setattr(build.Ctx, "ffmpeg", lambda self: "ffmpeg")
    monkeypatch.setattr(build.subprocess, "run", lambda cmd, **k: runs.append(cmd) or Path(cmd[-1]).write_bytes(b"mux"))
    monkeypatch.setattr(build, "prepare_assets", lambda ctx, L, lang, log, only=None: {"records": [], "only": only})
    monkeypatch.setattr(build, "_fps", lambda ctx, L, lang: 30)
    monkeypatch.setattr(build, "scene_words", lambda *a, **k: None)
    out = build.preview_segment(t, "l1", "en", "s02", log=lambda m: None)
    assert out == b / "board" / "s02.mp4" and out.read_bytes() == b"mux"
    assert seen["env"]["VC_ONLY"] == "s02" and "-ql" in seen["cmd"]
    assert seen["env"]["VC_ASSETS"] == str(b / "board" / "assets-s02.json")
    assert json.loads((b / "board" / "assets-s02.json").read_text())["only"] == "s02"
    mux = runs[-1]
    assert mux[mux.index("-itsoffset") + 1] == "0.200" and str(b / "voice" / "s02.wav") in mux
    with pytest.raises(ValueError):
        build.preview_segment(t, "l1", "en", "s09", log=lambda m: None)


def test_the_scene_renders_only_the_asked_segment():
    src = (Path(__file__).resolve().parents[1] / "pipeline" / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")
    assert 'ONLY = os.environ.get("VC_ONLY") or None' in src and 'if ONLY is None or seg["id"] == ONLY:' in src
