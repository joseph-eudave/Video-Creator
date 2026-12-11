"""Phase 5: OpenTimelineIO export for Kdenlive, FilmCraft command map."""
import json
from pathlib import Path

import pytest

from core import build, otio_export
from engines import filmcraft

ROOT = Path(__file__).resolve().parents[1]


def timeline(fps=30):
    return {"version": 1, "name": "01-octave", "language": "en", "width": 1080, "height": 1920, "fps": fps,
            "duration_s": 10.0, "video": [{"track": "V1", "path": "render.mp4", "at_s": 0.0, "dur_s": 10.0}],
            "audio": [
                {"track": "A1-voice", "path": "voice/s01.wav", "at_s": 0.15, "dur_s": 3.0, "gain_db": -1.5, "segment": "s01"},
                {"track": "A1-voice", "path": "voice/s02.wav", "at_s": 5.0, "dur_s": 4.0, "gain_db": -1.5, "segment": "s02"},
                {"track": "A3-sfx", "path": "sfx/whoosh.wav", "at_s": 4.75, "tag": "whoosh", "rel_db": -14},
                {"track": "A3-sfx", "path": "sfx/pop.wav", "at_s": 5.0, "tag": "pop", "rel_db": -11},
                {"track": "A4-music", "path": "music.wav", "at_s": 0.0, "dur_s": 10.0}],
            "stems": {"voice": "stems/voice.wav", "demos": "stems/demos.wav", "sfx": "stems/sfx.wav",
                      "music": "stems/music.wav"},
            "markers": [{"at_s": 0.0, "label": "s01"}, {"at_s": 4.85, "label": "s02"}]}


def test_lanes_split_only_what_overlaps():
    items = [{"at_s": 0, "dur_s": 1}, {"at_s": 1, "dur_s": 1}, {"at_s": 0.5, "dur_s": 1}]
    got = otio_export.lanes(items)
    assert [[i["at_s"] for i in lane] for lane in got] == [[0, 1], [0.5]]


def test_unknown_mode_is_refused(tmp_path):
    with pytest.raises(ValueError):
        otio_export.build(timeline(), tmp_path, "everything")


def test_file_urls_are_absolute_and_encoded(tmp_path):
    url = otio_export.file_url(tmp_path / "video creator" / "a.wav")
    assert url.startswith("file:///") and "video%20creator" in url


def test_stems_layout_opens_in_opentimelineio(tmp_path):
    otio = pytest.importorskip("opentimelineio")
    b = tmp_path / "video creator" / "build" / "en"
    out = otio_export.write(timeline(), b, b / "edit" / "lesson.otio")
    tl = otio.adapters.read_from_file(str(out))
    assert [t.name for t in tl.tracks] == ["V1", "A voice", "A demos", "A sfx", "A music"]
    assert tl.tracks[0].kind == "Video" and all(t.kind == "Audio" for t in tl.tracks[1:])
    assert tl.duration().to_seconds() == pytest.approx(10.0)
    assert [m.name for m in tl.tracks.markers] == ["s01", "s02"]
    assert tl.tracks.markers[1].marked_range.start_time.to_seconds() == pytest.approx(4.85, abs=1 / 30)
    ref = tl.tracks[0][0].media_reference
    assert ref.target_url.startswith("file:///") and ref.target_url.endswith("build/en/render.mp4")


def test_clips_layout_keeps_every_clip_at_its_time(tmp_path):
    otio = pytest.importorskip("opentimelineio")
    b = tmp_path / "build" / "en"
    tl = otio_export.build(timeline(), b, "clips", seconds_of=lambda p: 0.5)
    t = otio.adapters.read_from_string(json.dumps(tl))
    names = [tr.name for tr in t.tracks]
    assert names == ["V1", "A1-voice", "A3-sfx", "A3-sfx 2", "A4-music"]     # whoosh and pop overlap
    voice = t.tracks[1]
    clips = [c for c in voice if isinstance(c, otio.schema.Clip)]
    starts = [voice.range_of_child(c).start_time.to_seconds() for c in clips]
    assert starts == pytest.approx([0.15, 5.0], abs=1 / 30)
    assert clips[0].metadata["sinwave"]["gain_db"] == -1.5
    sfx2 = [c for c in t.tracks[3] if isinstance(c, otio.schema.Clip)][0]
    assert sfx2.name == "pop" and t.tracks[3].range_of_child(sfx2).start_time.to_seconds() == pytest.approx(5.0)


def test_edit_stage_writes_otio_even_without_filmcraft(tmp_path, monkeypatch):
    d = tmp_path / "01-x"
    b = d / "build" / "en"
    b.mkdir(parents=True)
    (b / "timeline.json").write_text(json.dumps(timeline()), encoding="utf-8")
    monkeypatch.setattr(filmcraft, "find_cli", lambda cfg: None)
    L = build.Lesson("01-x", d, {})
    ctx = build.Ctx({"engines": {"editor": {"default": "filmcraft", "otio": {"enabled": True, "mode": "stems"}}}},
                    Path("."), {}, ["en"])
    res = build.STAGE_OBJS["edit"].run(ctx, L, "en", print)
    assert not res["ok"] and "filmcraft-cli not found" in res["status"]
    assert Path(res["otio"]).name == "lesson.otio" and Path(res["otio"]).exists()
    assert json.loads((b / "edit" / "status.json").read_text(encoding="utf-8"))["otio"] == res["otio"]
    params, _, _ = build.STAGE_OBJS["edit"].plan(ctx, L, "en")
    assert params["otio"] == "stems" and len(params["map"]) == 12          # map by content, not file time


# ----------------------------------------------------------------------------- FilmCraft command map
def test_shipped_command_map_matches_the_adapter():
    data = json.loads((ROOT / "config" / "filmcraft-commands.json").read_text(encoding="utf-8"))["commands"]
    assert {k: v["id"] for k, v in data.items()} == filmcraft.COMMANDS
    assert all(isinstance(v.get("params"), list) for v in data.values())


def test_command_map_overrides_and_survives_typos(tmp_path):
    f = tmp_path / "m.json"
    f.write_text(json.dumps({"commands": {"place": {"id": "timeline.placeClip"}, "marker": {"id": ""},
                                          "unknown": {"id": "x.y"}}}), encoding="utf-8")
    got = filmcraft.load_commands(f)
    assert got["place"] == "timeline.placeClip" and got["marker"] == "markers.add" and "unknown" not in got
    f.write_text("{not json", encoding="utf-8")
    assert filmcraft.load_commands(f) == filmcraft.COMMANDS
    assert filmcraft.load_commands(tmp_path / "missing.json") == filmcraft.COMMANDS


def test_project_is_built_with_the_mapped_ids(tmp_path, monkeypatch):
    b = tmp_path / "build" / "en"
    b.mkdir(parents=True)
    tl = timeline()
    tl["caption_lines"] = [{"start_s": 0.15, "end_s": 3.0, "text": "Hi."}]
    calls = []

    def call(self, args, label, timeout=600):
        calls.append(args)
        if "--save-as" in args:
            Path(args[args.index("--save-as") + 1]).write_text("{}")
        result = None
        if "file.import" in args:
            names = ["render.mp4", "voice.wav", "demos.wav", "sfx.wav", "music.wav"]
            result = {"items": [{"id": f"it{i}", "path": n} for i, n in enumerate(names)]}
        rec = {"step": label, "args": args, "exit": 0, "result": result, "stderr": ""}
        self.steps.append(rec)
        return rec
    monkeypatch.setattr(filmcraft.Cli, "call", call)
    cmds = {**filmcraft.COMMANDS, "place": "timeline.placeClip"}
    res = filmcraft.build_project("filmcraft-cli", tl, b, b / "edit" / "lesson.fcproj", "01-octave", cmds)
    ids = [a[a.index("exec") + 1] for a in calls if "exec" in a]
    assert ids[:3] == ["file.newProject", "file.newSequence", "file.import"]
    assert ids.count("timeline.placeClip") == 5 and "timeline.place" not in ids
    assert ids.count("markers.add") == 2 and ids[-1] == "captions.setTrack"
    assert res["ok"] and res["placed"] == ["V1", "A1", "A2", "A3", "A4"]


def test_a_clip_never_starts_before_its_time():
    rate = 30.0
    items = [{"at_s": 0.15 + k * 0.0131, "dur_s": 0.2, "name": f"c{k}", "path": Path("x.wav")} for k in range(40)]
    for it in items:
        kids = otio_export._sequence([it], rate)
        start = sum(c["source_range"]["duration"]["value"] for c in kids[:-1]) / rate
        assert it["at_s"] - 1e-9 <= start < it["at_s"] + 1 / rate
    exact = otio_export._sequence([{"at_s": 5.0, "dur_s": 1, "name": "a", "path": Path("x.wav")}], rate)
    assert exact[0]["source_range"]["duration"]["value"] == 150          # an exact frame stays where it is
