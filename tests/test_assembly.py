"""3D assembly beat (engines/assembly_spec.py): checks, timing from narration words, camera keys, the stills
check loop. Blender itself is not needed (render_spec is driven with a fake Blender run)."""
import json
from pathlib import Path

import pytest

from engines import assembly_spec as A
from visuals import beats

NARR = ("A base holds the magnet. Around it sits the voice coil, glued to a thin diaphragm. The grille goes on "
        "top. Pull it apart: sound moves the diaphragm and the coil makes a current.")
MIC = {"type": "assembly", "style": "toon", "parts": [
    {"id": "base", "shape": "cylinder", "size": [0.9, 0.9, 0.3], "at": [0, 0, -0.6], "color": "steel", "material": "metal"},
    {"id": "magnet", "shape": "cylinder", "size": [0.42, 0.42, 0.4], "at": [0, 0, -0.25], "color": "coral"},
    {"id": "coil", "shape": "ring", "size": [0.62, 0.62, 0.12], "at": [0, 0, 0.05], "color": "copper"},
    {"id": "diaphragm", "shape": "disc", "size": [0.85, 0.85, 0.06], "at": [0, 0, 0.22], "color": "amber"}],
    "moves": [{"part": "base", "do": "drop", "at": "base"}, {"part": "magnet", "do": "drop", "at": "magnet"},
              {"part": "coil", "do": "snap", "at": "coil"}, {"part": "diaphragm", "do": "slide", "at": 0.5},
              {"part": "all", "do": "explode", "at": "apart", "back": True},
              {"part": "magnet", "do": "swap", "at": "current", "material": "glow"}],
    "shots": [{"camera": "orbit", "at": 0}, {"camera": "macro", "target": "coil", "at": "coil"}],
    "effects": [{"kind": "current", "part": "coil", "to": "base", "at": "current"},
                {"kind": "spark", "part": "coil", "at": "coil"}],
    "captions": [{"text": "magnet", "at": "magnet"}, {"text": "voice coil", "at": "coil"}]}


def test_a_good_plan_has_no_problems_and_is_a_known_beat():
    assert A.check(MIC, NARR) == []
    assert "assembly" in beats.REQUIRED
    kinds = [k for b in beats.beat_schema()["anyOf"] for k in b["properties"]["type"]["enum"]]
    assert "assembly" in kinds


@pytest.mark.parametrize("change, problem", [
    ({"style": "anime"}, "style"),
    ({"parts": []}, "needs parts"),
    ({"parts": [{"id": "Base Plate", "shape": "cube"}]}, "part id"),
    ({"parts": [{"id": "a", "shape": "blob"}]}, "shape"),
    ({"parts": [{"id": "a", "shape": "cube"}, {"id": "a", "shape": "cube", "at": [1, 0, 0]}]}, "share an id"),
    ({"parts": [{"id": "a", "shape": "model"}]}, "needs \"model\""),
    ({"parts": [{"id": "a", "shape": "cube", "size": 0.6}, {"id": "b", "shape": "cube", "size": 0.6, "at": [0.1, 0, 0]}]},
     "sink"),
    ({"moves": [{"part": "lid", "do": "drop"}]}, "no part 'lid'"),
    ({"moves": [{"part": "coil", "do": "swap", "material": "wood"}]}, "material"),
    ({"shots": [{"camera": "dolly"}]}, "camera"),
    ({"effects": [{"kind": "current", "part": "coil", "to": "nowhere"}]}, "unknown part"),
    ({"captions": [{"text": "four whole bold words"}]}, "1 to 3 words"),
    ({"moves": [{"part": "coil", "do": "snap", "at": "solder"}]}, "not a word"),
])
def test_problems_name_what_to_fix(change, problem):
    assert any(problem in p for p in A.check({**MIC, **change}, NARR)), A.check({**MIC, **change}, NARR)


def test_parts_that_touch_are_fine_and_sinking_ones_are_not():
    a = {"id": "a", "shape": "cube", "size": 0.5, "at": [0, 0, 0]}
    assert A.overlap(a, {"id": "b", "shape": "cube", "size": 0.5, "at": [0.5, 0, 0]}) == 0.0
    assert A.overlap(a, {"id": "b", "shape": "cube", "size": 0.5, "at": [0.25, 0, 0]}) == pytest.approx(0.5)
    assert A.overlap(a, {"id": "b", "shape": "cube", "size": 0.2, "at": [0, 0, 0]}) == pytest.approx(1.0)


def test_words_find_their_place_in_the_narration():
    assert A.word_index(NARR, "Magnet") == 4
    assert A.word_index(NARR, "voice coil") == 9
    assert A.word_index("El diafragma se mueve", "DIAFRAGMA") == 1
    assert A.word_index("la corriente fluye", "corriente") == 1 and A.word_index("x", "solder") is None
    assert A.word_index("it clicks into place", "click") == 1             # same stem
    # with the take's own word times the word starts exactly then; the clip may start later (offset)
    starts = [0.1 * i for i in range(len(A.words_of(NARR)))]
    assert A.when("magnet", NARR, 10, starts) == pytest.approx(0.4)
    assert A.when("magnet", NARR, 10, starts, offset=0.3) == pytest.approx(0.1)
    assert A.when(0.5, NARR, 10) == 5.0 and A.when(2.0, NARR, 10) == 9.0          # fractions clamp at 0.9
    est = A.when("current", NARR, 10)                                             # no word times: by characters
    assert 8.5 < est <= 9.5


def test_normalize_puts_everything_on_frames():
    spec = A.normalize(MIC, 10, 720, 960, NARR)
    assert spec["frames"] == 240 and spec["w"] == 720 and spec["style"] == "toon"
    parts = {p["id"]: p for p in spec["parts"]}
    assert parts["base"]["appear"] == spec["moves"][0]["frame"] > 1                 # hidden until it drops in
    assert [m["do"] for m in spec["moves"]] == ["drop", "drop", "snap", "slide", "explode", "swap"]
    assert spec["moves"][3]["frame"] == 1 + 120                                      # "at": 0.5
    assert spec["moves"][4]["back"] is True and spec["moves"][5]["material"] == "glow"
    assert [c["text"] for c in spec["captions"]] == ["MAGNET", "VOICE COIL"]
    assert spec["captions"][0]["until"] == spec["captions"][1]["frame"] - 1 and spec["captions"][1]["until"] == 240
    assert spec["shots"][0]["frame"] == 1 and spec["shots"][1]["target"] == "coil"
    cam = spec["camera"]
    assert len(cam) == 4 and cam[2]["cut"] and not cam[0]["cut"]
    assert all(k["lens"] == 50.0 for k in cam)
    assert {"coil", "magnet", "diaphragm"} <= set(cam[2]["only"])     # what changes during the close shot is framed
    assert cam[3]["dist"] == pytest.approx(cam[2]["dist"] / 1.15, rel=1e-3)   # the creep ends at the fit, not inside
    assert cam[1]["yaw"] - cam[0]["yaw"] == 70                                       # orbit turns


def test_normalize_survives_rubbish_and_falls_back():
    spec = A.normalize({"parts": [{"id": "a", "shape": "cube", "size": 99, "at": [9, -9, "x"]},
                                  {"id": "BAD", "shape": "cube"}, {"id": "m", "shape": "model", "model": "old radio"}],
                        "moves": [{"part": "zzz", "do": "drop"}, {"part": "a", "do": "fly"}],
                        "shots": [{"camera": "static", "target": "nope"}], "style": "weird"},
                       1000, 960, 960, style="flat")
    assert spec["style"] == "flat" and spec["frames"] == 720                          # topic default; 30 s cap
    assert [p["id"] for p in spec["parts"]] == ["a", "m"] and spec["parts"][1]["shape"] == "block"   # no model file
    assert spec["parts"][0]["dims"] == [2.0, 2.0, 2.0] and spec["parts"][0]["at"] == [2.0, -2.0, 0.0]
    assert spec["moves"] == [] and spec["shots"] == [{"camera": "static", "target": "all", "frame": 1}]


def test_zoom_pulls_every_shot_back():
    near, far = A.normalize(MIC, 10, 720, 960, NARR), A.normalize(MIC, 10, 720, 960, NARR, zoom=1.25)
    assert all(b["dist"] == pytest.approx(a["dist"] * 1.25, rel=1e-3) for a, b in zip(near["camera"], far["camera"]))


def test_check_frames_cover_each_shot_and_each_landing():
    spec = A.normalize(MIC, 10, 720, 960, NARR)
    fr = A.check_frames(spec)
    assert fr == sorted(set(fr)) and fr[0] >= 1 and fr[-1] <= spec["frames"]
    assert any(spec["shots"][1]["frame"] <= f < spec["shots"][1]["frame"] + 5 for f in fr)
    m = spec["moves"][2]
    assert m["frame"] + m["frames"] + 2 in fr


# ----------------------------------------------------------------------------- the stills check loop (fake Blender)
class FakeBlender:
    """Answers --mode check with a report (parts out of frame until the camera is far enough) and --mode render
    with the last frame."""

    def __init__(self, monkeypatch, out_until_zoom=1.0, fail_render=False):
        self.calls, self.need, self.fail = [], out_until_zoom, fail_render
        monkeypatch.setattr(A.subprocess, "run", self.run)

    def run(self, cmd, **kw):
        spec = json.loads(Path(cmd[cmd.index("--spec") + 1]).read_text(encoding="utf-8"))
        out, mode = Path(cmd[cmd.index("--out") + 1]), cmd[cmd.index("--mode") + 1]
        self.calls.append((mode, spec["camera"][0]["dist"]))
        if mode == "check":
            far = spec["camera"][0]["dist"] >= self.base * self.need * 0.999
            (out / "report.json").write_text(json.dumps({"frames": [
                {"frame": 3, "out_of_frame": [] if far else ["base"], "overlaps": [["coil", "magnet"]]}]}))
            (out / "still_0003.png").write_bytes(b"png")
        elif not self.fail:
            (out / f"f_{spec['frames']:04d}.png").write_bytes(b"png")
        return A.subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")


def test_a_part_out_of_frame_pulls_the_camera_back_before_the_full_render(monkeypatch, tmp_path):
    fake = FakeBlender(monkeypatch, out_until_zoom=1.25)
    make = lambda z: A.normalize(MIC, 4, 480, 640, NARR, zoom=z)          # noqa: E731
    fake.base = make(1.0)["camera"][0]["dist"]
    notes = []
    clip = A.render_spec("blender.exe", make, tmp_path / "cache dir", log=notes.append)
    assert [m for m, _ in fake.calls] == ["check", "check", "render"]
    assert fake.calls[1][1] == pytest.approx(fake.base * 1.25, rel=1e-3)
    assert clip["checks"] == ["frame 3: coil and magnet overlap"] and any("out of frame" in n for n in notes)
    out = Path(clip["frames"]).parent
    assert (out / "report.json").exists() and (out / "still_0003.png").exists()   # stills kept for review
    again = A.render_spec("blender.exe", make, tmp_path / "cache dir", log=notes.append)
    assert again["frames"] == clip["frames"] and len(fake.calls) == 4               # cached: one check, no render


def test_a_failed_render_gives_no_clip(monkeypatch, tmp_path):
    fake = FakeBlender(monkeypatch, fail_render=True)
    fake.base = 0
    assert A.render_spec("blender.exe", lambda z: A.normalize(MIC, 4, 480, 640, NARR, zoom=z), tmp_path) is None


def test_the_blender_command_and_script_exist():
    cmd = A.command("C:/Program Files/Blender Foundation/Blender 5.3/blender.exe", Path("a b/spec.json"), Path("o"))
    assert cmd[1:5] == ["-b", "--factory-startup", "--python-exit-code", "1"] and cmd[-2:] == ["--mode", "render"]
    assert A.SCRIPT.exists() and "world_to_camera_view" in A.SCRIPT.read_text(encoding="utf-8")
    src = Path(A.__file__).read_text(encoding="utf-8")
    assert "brief2mp4" in src and "blender-film-making" in src                    # borrowed code is credited


# ----------------------------------------------------------------------------- hooked into the build
def test_the_topic_guide_picks_the_look(tmp_path):
    from brain import topic_guides
    assert topic_guides.assembly_style("# Cars\n\nAudience: x\n3D style: Flat\n") == "flat"
    assert topic_guides.assembly_style("# Cars\n") is None
    assert A.normalize({**MIC, "style": None}, 4, 480, 640, style="flat")["style"] == "flat"     # guide default
    assert A.normalize(MIC, 4, 480, 640, style="flat")["style"] == "toon"                       # the beat's own wins


def test_prepare_assets_renders_assembly_beats_on_their_words(monkeypatch, tmp_path):
    from core import build
    seen = {}

    def fake_render(cfg, beat, seconds, w, h, lib, **kw):
        seen.update(beat=beat, seconds=seconds, w=w, h=h, **kw)
        return {"frames": "x/f_%04d.png", "fps": 24, "w": w, "h": h, "loop": False, "checks": [],
                "record": {"kind": "assembly"}}

    monkeypatch.setattr(A, "render", fake_render)
    monkeypatch.setattr(build, "assembly_style", lambda ctx: "flat")
    b = tmp_path / "build"
    b.mkdir()
    (b / "timing.json").write_text(json.dumps({"lead_in_s": 0.15, "segments": [{"id": "s01", "fit_s": 6.0}]}))
    (b / "words.json").write_text(json.dumps({"stamp": {}, "words": {"s01": [[0.2, 0.4], [0.5, 0.9]]}}))

    class L:
        spec = {}

        def script(self, lang):
            return {"segments": [{"id": "s01", "narration": NARR, "visual": MIC}]}

        def build_dir(self, lang):
            return b

    import visuals.assets as assets_mod
    monkeypatch.setattr(assets_mod, "prepare", lambda sc, lib, log: {"icons": {}, "images": {}, "records": [],
                                                                         "missing": []})
    from engines import comfy_images
    monkeypatch.setattr(comfy_images, "wanted", lambda sc: [])
    ctx = type("Ctx", (), {"cfg": {}, "topic": {}})()
    man = build.prepare_assets(ctx, L(), "en", log=lambda *_: None)
    assert man["overlays"]["s01"]["kind"] == "assembly" and (seen["w"], seen["h"]) == build.ASSEMBLY_PX
    assert seen["seconds"] == 6.0 and seen["starts"] == [0.2, 0.5] and seen["offset"] == pytest.approx(-0.15)  # cold open
    assert seen["narration"] == NARR and seen["style"] == "flat"
    assert any(p.name == "blender_assembly.py" for p in build.VISUAL_TOOLS)


def test_the_scene_has_a_box_for_it():
    src = (Path(A.__file__).parents[1] / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")  # needs Manim
    body = src[src.index("def b_assembly"):src.index("def b_score")]
    assert 'overlay_slot("assembly"' in body and "b_statement" in body


def _parts():
    return A.normalize(MIC, 10, 720, 960, NARR)["parts"]


def test_a_close_shot_on_one_part_is_closer_than_the_wide_shot():
    parts = _parts()
    shots = [{"camera": "static", "target": "all", "frame": 1}, {"camera": "macro", "target": "coil", "frame": 50}]
    cam = A.camera_keys(shots, parts, 100, 720, 960)
    assert cam[2]["only"] == ["coil"] and cam[3]["dist"] < cam[0]["dist"]


def test_a_part_that_changes_during_a_close_shot_is_framed_with_it():
    parts = _parts()
    shots = [{"camera": "macro", "target": "coil", "frame": 1}]
    alone = A.camera_keys(shots, parts, 100, 720, 960)
    glow = A.camera_keys(shots, parts, 100, 720, 960, moves=[{"part": "magnet", "do": "swap", "frame": 40}])
    later = A.camera_keys(shots + [{"camera": "static", "target": "all", "frame": 60}], parts, 100, 720, 960,
                          moves=[{"part": "magnet", "do": "swap", "frame": 80}])
    assert glow[0]["only"] == ["coil", "magnet"] and glow[0]["dist"] > alone[0]["dist"]
    assert later[0]["only"] == ["coil"]                                  # a change after the shot doesn't count


def test_exploded_parts_fill_more_of_the_frame_than_the_old_ball_fit():
    parts = _parts()
    lo, hi = A._bounds(parts + A.spread(parts))
    old = A.fit_distance(A.math.dist(lo, hi) / 2, 1080, 1920)
    assert A.fit_box(lo, hi, 1080, 1920) < old * 0.85
    shots = [{"camera": "pull_out", "target": "all", "frame": 1}]
    cam = A.camera_keys(shots, parts, 100, 1080, 1920, moves=[{"part": "all", "do": "explode", "frame": 10}])
    assert cam[1]["dist"] == pytest.approx(A.fit_box(lo, hi, 1080, 1920, margin=1.0, yaws=[-30]), rel=1e-3)   # pull-out ends at the fit


def test_box_fit_follows_the_frame_shape():
    tall = ([-0.2, -0.2, -1.0], [0.2, 0.2, 1.0])                         # a tall stack: height decides
    assert A.fit_box(*tall, 1920, 1080) == pytest.approx(A.fit_box(*tall, 1080, 1920), rel=1e-6)
    flat = A.fit_box([-1.0, -1.0, -0.05], [1.0, 1.0, 0.05], 1080, 1920)
    assert flat > A.fit_box([-1.0, -1.0, -0.05], [1.0, 1.0, 0.05], 1920, 1080)   # a wide disc needs more room in a tall frame


def test_a_row_of_parts_fills_a_wide_frame():
    row = ([-1.5, -0.3, -0.3], [1.5, 0.3, 0.3])
    assert A.fit_box(*row, 1536, 864, yaws=[-30]) < A.fit_box(*row, 1536, 864) * 0.8


def test_a_nudged_part_is_there_from_the_start_and_a_model_can_be_turned(tmp_path):
    glb = tmp_path / "w.glb"
    glb.write_bytes(b"x")
    beat = {"type": "assembly", "parts": [
        {"id": "spk", "shape": "model", "model": "woofer", "turn": [0, 90, 0]},
        {"id": "air", "shape": "sphere", "at": [1, 0, 0]}, {"id": "far", "shape": "sphere", "at": [0, 0, 1]}],
        "moves": [{"part": "air", "do": "slide", "at": 0.5, "from": [0.8, 0, 0]},
                  {"part": "far", "do": "slide", "at": 0.5, "from": [-2, 0, 1]}]}
    spk, air, far = A.normalize(beat, 4, 1536, 864, "", assets={"models": {"woofer": str(glb)}})["parts"]
    assert spk["turn"] == [0, 90, 0] and air["appear"] == 1 and far["appear"] > 1


@pytest.mark.parametrize("orientation, sid, size, seconds", [
    ("horizontal", "s01", "WIDE_PX", 6.0), ("vertical", "s02", "ASSEMBLY_PX", 6.0)])
def test_clips_take_the_shape_of_the_video_and_last_the_whole_segment(monkeypatch, tmp_path, orientation, sid,
                                                                            size, seconds):
    import visuals.assets as assets_mod
    from core import build
    from engines import comfy_images
    seen = []
    monkeypatch.setattr(A, "render", lambda cfg, beat, s, w, h, lib, **kw: seen.append((s, (w, h))))
    monkeypatch.setattr(build, "assembly_style", lambda ctx: "toon")
    monkeypatch.setattr(assets_mod, "prepare", lambda sc, lib, log: {"icons": {}, "images": {}, "records": []})
    monkeypatch.setattr(comfy_images, "wanted", lambda sc: [])
    (tmp_path / "timing.json").write_text(json.dumps({"segments": [{"id": s, "fit_s": 6.0} for s in ("s01", "s02")]}))

    class L:
        spec = {"visuals": {"orientation": orientation}}
        dir = tmp_path

        def script(self, lang):
            return {"segments": [{"id": s, "narration": NARR, "visual": MIC} for s in ("s01", "s02")]}

        def build_dir(self, lang):
            return tmp_path

    ctx = type("Ctx", (), {"cfg": {}, "topic": {}})()
    build.prepare_assets(ctx, L(), "en", log=lambda *_: None, only=sid)       # one scene alone, as a redo renders it
    assert seen == [(seconds, getattr(build, size))]


def test_the_cold_open_does_not_swallow_the_scenes_wait():
    """Manim's wait() is a play: with the flag still set, the pilot's first scene lasted one frame."""
    src = (Path(A.__file__).parents[1] / "visuals" / "lesson_scene.py").read_text(encoding="utf-8")  # needs Manim
    assert src.index("self.instant = 0   ", src.index("self.beat(beat, budget)")) < src.index("self.wait(left)")


def test_a_one_part_assembly_goes_back_to_the_writer():
    from engines import assembly_spec
    one = {"type": "assembly", "parts": [{"id": "disc", "shape": "disc"}]}
    assert any("at least two" in e for e in assembly_spec.check(one))
    two = {"type": "assembly", "parts": [{"id": "disc", "shape": "disc", "at": [0, 0, 0]},
                                         {"id": "coil", "shape": "ring", "at": [0, 0, 2]}]}
    assert not any("at least two" in e for e in assembly_spec.check(two))


def test_a_speaker_part_must_be_the_realistic_model():
    parts = [{"id": "speaker", "shape": "disc"}, {"id": "air", "shape": "sphere", "at": [1, 0, 0]}]
    assert any("woofer" in e for e in A.check({"type": "assembly", "parts": parts}))
    parts[0].update(shape="model", model="woofer")
    assert not any("realistic" in e for e in A.check({"type": "assembly", "parts": parts}))
