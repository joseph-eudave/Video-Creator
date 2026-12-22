"""Video editor (core/editor.py, core/segclips.py): scene-by-scene visuals, a voice for the whole video, redo one
scene (and the other language), and FilmCraft hand edits kept with only the redone clips swapped in."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from core import build, editor, segclips, timeline
from engines import filmcraft
from gui import server

SCRIPT = {"title": "Filters", "segments": [
    {"id": "s01", "narration": "A filter removes some frequencies.", "visual": {"type": "statement", "text": "Filters"}},
    {"id": "s02", "narration": "A low-pass keeps the lows.", "visual": {"type": "plot", "expr": "sin(x)"}},
    {"id": "s03", "narration": "A high-pass keeps the highs.", "visual": {"type": "plot", "expr": "cos(x)"}}]}
TIMING = {"segments": [{"id": "s01", "start_s": 0.0, "fit_s": 3.0}, {"id": "s02", "start_s": 3.0, "fit_s": 2.5},
                       {"id": "s03", "start_s": 5.5, "fit_s": 2.0}], "total_s": 7.5}


def keys(script=SCRIPT, timing=TIMING, words=None, params=None):
    return segclips.keys(script, timing, words, params or {"fps": 30}, [])


# ----------------------------------------------------------------------------- segment keys
def test_editing_one_scene_changes_only_its_own_key():
    base = keys()
    sc = copy.deepcopy(SCRIPT)
    sc["segments"][1]["narration"] = "A low-pass keeps the bass."
    assert {k for k, v in keys(sc).items() if v != base[k]} == {"s02"}
    sc = copy.deepcopy(SCRIPT)
    sc["segments"][2]["visual"] = {"type": "statement", "text": "Highs"}
    assert {k for k, v in keys(sc).items() if v != base[k]} == {"s03"}


def test_a_longer_take_changes_only_that_scene_and_stage_params_change_all():
    base = keys()
    t = copy.deepcopy(TIMING)
    t["segments"][0]["fit_s"] = 3.4
    t["segments"][1]["start_s"] = t["segments"][2]["start_s"] = 9.9     # start times are not part of a clip
    assert {k for k, v in keys(timing=t).items() if v != base[k]} == {"s01"}
    assert all(v != base[k] for k, v in keys(params={"fps": 60}).items())
    w = keys(words={"s03": [[0.1, 0.4]]})
    assert {k for k, v in w.items() if v != base[k]} == {"s03"}


def test_anchor_held_from_the_scene_before_is_part_of_the_key():
    sc = copy.deepcopy(SCRIPT)
    sc["anchor"] = {"type": "icon", "name": "speaker", "from": "s01", "to": "s02"}
    k = keys(sc)
    sc2 = copy.deepcopy(sc)
    sc2["anchor"]["to"] = "s03"                     # s03 now holds the anchor too
    k2 = keys(sc2)
    assert k2["s03"] != k["s03"]


def test_stale_record_prune_and_concat_list(tmp_path):
    clips = tmp_path / "video creator" / "clips"
    clips.mkdir(parents=True)
    want = keys()
    assert segclips.stale(clips, want) == ["s01", "s02", "s03"]
    for sid in want:
        (clips / f"{sid}.mp4").write_bytes(sid.encode())
        segclips.record(clips, sid, want[sid], [{"id": sid, "type": "plot"}] if sid == "s02" else [])
    assert segclips.stale(clips, want) == []
    (clips / "s03.mp4").write_bytes(b"changed by hand")
    assert segclips.stale(clips, want) == ["s03"]
    (clips / "s09.mp4").write_bytes(b"x")
    (clips / "s09.json").write_text("{}")
    (clips / "joined.json").write_text("{}")
    assert segclips.prune(clips, list(want)) == ["s09"] and not (clips / "s09.mp4").exists()
    assert (clips / "joined.json").exists()
    assert segclips.fallbacks(clips, list(want)) == [{"id": "s02", "type": "plot"}]
    lst = segclips.concat_list(clips, ["s01", "s02"]).splitlines()
    assert lst[0].startswith("file '") and lst[0].endswith("video creator/clips/s01.mp4'")


# ----------------------------------------------------------------------------- visuals stage, scene by scene
@pytest.fixture
def lesson(tmp_path, monkeypatch):
    ldir = tmp_path / "topics" / "t" / "lessons" / "l1"
    b = ldir / "build" / "en"
    (b / "logs").mkdir(parents=True)
    (ldir / "script.en.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    (b / "timing.json").write_text(json.dumps(TIMING), encoding="utf-8")
    (b / "assets.json").write_text("{}", encoding="utf-8")
    L = build.Lesson("l1", ldir, {})
    ctx = build.Ctx({"engines": {"visuals": {"max_fallbacks": 0, "manim": {}}}}, tmp_path / "topics" / "t", {}, ["en"])
    ctx.ffmpeg = lambda: "ffmpeg"
    rendered = []

    def fake_render(self, ctx, L, lang, log, orient, media, name, only=None, quality="h", assets=None):
        media.mkdir(parents=True, exist_ok=True)
        out = media / f"{name}.mp4"
        out.write_bytes(f"{orient[0]}{only}:{L.script(lang)['segments'][int(only[1:]) - 1]['narration']}".encode())
        if only == "s03" and "fails" in L.script(lang)["segments"][2]["narration"]:
            (L.build_dir(lang) / "logs" / f"fallbacks-{name}.json").write_text(
                json.dumps([{"id": "s03", "type": "plot", "why": "bad expr"}]))
        rendered.append(only)
        return out

    def fake_join(ffmpeg, clips, ids, out, reencode=None, log=print):
        out.write_bytes(b"".join((clips / f"{i}.mp4").read_bytes() for i in ids))
        (clips / "joined.json").write_text(json.dumps({"ids": ids, "render": build.cache.file_hash(out)}))
        return out
    monkeypatch.setattr(build.Visuals, "render", fake_render)
    monkeypatch.setattr(build.Visuals, "plan", lambda self, ctx, L, lang: ({"fps": 30}, [], []))
    monkeypatch.setattr(build, "_burn_captions", lambda ctx, o: False)
    monkeypatch.setattr(segclips, "join", fake_join)
    monkeypatch.setattr(build.audio, "probe_seconds", lambda ffmpeg, media: 60.0)      # the clips here are text files
    return ctx, L, rendered


def test_a_redo_renders_only_the_changed_scene(lesson):
    ctx, L, rendered = lesson
    v = build.Visuals()
    r = v.run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")
    assert rendered == ["s01", "s02", "s03"] and r["reused"] == 0
    rendered.clear()
    assert v.run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")["rendered"] == []
    sc = L.script("en")
    sc["segments"][1]["narration"] = "A low-pass keeps the bass."
    L.script_file("en").write_text(json.dumps(sc), encoding="utf-8")
    r = v.run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")
    assert rendered == ["s02"] and r["reused"] == 2
    assert b"keeps the bass" in (L.build_dir("en") / "render.mp4").read_bytes()
    assert not (L.build_dir("en") / "media-seg").exists()                 # Manim's files are not kept
    assert segclips.joined(L.build_dir("en"), ["s01", "s02", "s03"])


def test_the_16x9_copy_is_rendered_scene_by_scene_too(lesson, monkeypatch):
    ctx, L, rendered = lesson
    b = L.build_dir("en")
    (b / "master.mp4").write_bytes(b"mix")
    muxed = []
    monkeypatch.setattr(build, "_wants_horizontal", lambda ctx: True)
    monkeypatch.setattr(build, "mux_audio", lambda ff, v, a, out: muxed.append(v) or out.write_bytes(v.read_bytes()))
    monkeypatch.setattr(build.audio, "probe_seconds", lambda ff, f: 7.5)
    monkeypatch.setattr(build, "_fps", lambda ctx, L, lang: 30)
    land = build.Landscape()
    params = land.plan(ctx, L, "en")[0]
    assert params["enabled"] and params["per_segment"]
    r = land.run(ctx, L, "en", lambda m: None)
    assert rendered == ["s01", "s02", "s03"] and r["reused"] == 0 and muxed == [b / "render-h.mp4"]
    assert (b / "master-h.mp4").read_bytes().startswith(b"hs01:")       # horizontal clips, in order
    assert sorted(x.name for x in (b / "clips-h").glob("*.mp4")) == ["s01.mp4", "s02.mp4", "s03.mp4"]
    assert not (b / "clips").exists()                                   # the vertical clips are another set
    rendered.clear()
    sc = L.script("en")
    sc["segments"][2]["narration"] = "A high-pass keeps the treble."
    L.script_file("en").write_text(json.dumps(sc), encoding="utf-8")
    r = land.run(ctx, L, "en", lambda m: None)
    assert rendered == ["s03"] and r["reused"] == 2 and b"keeps the treble" in (b / "master-h.mp4").read_bytes()
    assert not (b / "media-seg-h").exists()


def test_16x9_copies_render_whole_when_scene_by_scene_is_off(lesson, monkeypatch):
    ctx, L, rendered = lesson
    ctx.cfg["engines"]["visuals"]["per_segment"] = False
    monkeypatch.setattr(build, "_wants_horizontal", lambda ctx: True)
    monkeypatch.setattr(build, "_fps", lambda ctx, L, lang: 30)
    assert "per_segment" not in build.Landscape().plan(ctx, L, "en")[0]       # old caches stay valid


def test_a_scene_that_fell_back_to_text_still_counts_when_its_clip_is_reused(lesson):
    ctx, L, rendered = lesson
    sc = L.script("en")
    sc["segments"][2]["narration"] = "This one fails."
    L.script_file("en").write_text(json.dumps(sc), encoding="utf-8")
    v = build.Visuals()
    from visuals import visual_report as vr
    with pytest.raises(vr.VisualsBlocked):
        v.run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")
    rendered.clear()
    with pytest.raises(vr.VisualsBlocked):                                 # reused clip, same verdict
        v.run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")
    assert rendered == []
    assert [x["id"] for x in vr.fallbacks(L.build_dir("en"))] == ["s03"]


def test_timeline_puts_one_clip_per_scene_on_v1_when_joined(lesson, monkeypatch):
    ctx, L, _ = lesson
    build.Visuals().run_by_segment(ctx, L, "en", lambda m: None, "vertical", "Lesson")
    b = L.build_dir("en")
    monkeypatch.setattr(timeline.audio, "_secs", lambda p: 1.0)
    tl = timeline.build("ffmpeg", b, {**TIMING, "segments": [dict(t, speech_s=1.0) for t in TIMING["segments"]]},
                        L.voice_dir("en"), None, [], None, {"gain_db": 0}, {}, -1.0, SCRIPT)
    assert [(v["path"], v["at_s"], v["dur_s"]) for v in tl["video"]] == \
        [("clips/s01.mp4", 0.0, 3.0), ("clips/s02.mp4", 3.0, 2.5), ("clips/s03.mp4", 5.5, 2.0)]
    (b / "render.mp4").write_bytes(b"rendered whole since")                # per_segment switched off later
    tl = timeline.build("ffmpeg", b, {**TIMING, "segments": [dict(t, speech_s=1.0) for t in TIMING["segments"]]},
                        L.voice_dir("en"), None, [], None, {"gain_db": 0}, {}, -1.0, SCRIPT)
    assert tl["video"][0]["path"] == "render.mp4"


# ----------------------------------------------------------------------------- voice for the whole video
@pytest.fixture
def voices(tmp_path, monkeypatch):
    d = tmp_path / "voices"
    (d / "es").mkdir(parents=True)
    for n in ("anchor", "maria"):
        (d / "es" / f"{n}.wav").write_bytes(b"RIFF")
        (d / "es" / f"{n}.txt").write_text("hola", encoding="utf-8")
    (d / "es" / "notext.wav").write_bytes(b"RIFF")                         # no transcript: not offered
    monkeypatch.setattr(editor, "voices_dir", lambda lang: d / lang)
    return d


def test_voices_and_a_voice_for_the_whole_video(tmp_path, voices):
    assert [(v["name"], v["default"]) for v in editor.voices("es")] == [("anchor", True), ("maria", False), ("es/anchor", False)]
    assert [v["name"] for v in editor.voices("en")] == ["es/anchor", "es/maria"]
    ldir = tmp_path / "l1"
    ldir.mkdir()
    assert editor.voice_override(ldir, "es") is None
    assert editor.set_voice(ldir, "es", "maria") == {"lang": "es", "voice": "maria", "languages": ["es", "en"]}
    assert editor.voice_override(ldir, "es") == voices / "es" / "maria.wav"
    assert editor.voice_override(ldir, "en") == voices / "es" / "maria.wav"   # the same voice in every language
    assert (editor.voice_name(ldir, "es"), editor.voice_name(ldir, "en")) == ("maria", "es/maria")
    ctx = build.Ctx({"engines": {"voice": {"drama3": {}}}}, tmp_path, {}, ["es"])
    assert build._anchor(ctx, "es", build.Lesson("l1", ldir, {})) == voices / "es" / "maria.wav"
    with pytest.raises(ValueError):
        editor.set_voice(ldir, "es", "notext")
    with pytest.raises(ValueError):
        editor.set_voice(ldir, "es", "../../secret")
    editor.set_voice(ldir, "en", "es/anchor")                              # the generated voice, for this video
    assert editor.voice_override(ldir, "es") == voices / "es" / "anchor.wav"
    editor.set_voice(ldir, "es", "anchor")                                 # back to the channel narrator
    assert editor.voice_override(ldir, "es") is None and not (ldir / "voice.json").exists()


# ----------------------------------------------------------------------------- redo the other language too
def test_redo_in_spanish_changes_only_that_scene(tmp_path, monkeypatch):
    ldir = tmp_path / "l1"
    ldir.mkdir()
    en = copy.deepcopy(SCRIPT)
    en["segments"][1]["narration"] = "A low-pass keeps the bass."
    es = {"title": "Filtros", "language": "es", "segments": [
        {"id": "s01", "narration": "Un filtro quita frecuencias.", "visual": {"type": "statement", "text": "Filtros"}},
        {"id": "s02", "narration": "Un pasa bajos deja los graves.", "visual": {"type": "plot", "expr": "sin(x)"}},
        {"id": "s03", "narration": "Un pasa altos deja los agudos.", "visual": {"type": "plot", "expr": "cos(x)"}}],
        "approved": {"hash": "old"}}
    (ldir / "script.en.json").write_text(json.dumps(en), encoding="utf-8")
    (ldir / "script.es.json").write_text(json.dumps(es), encoding="utf-8")
    seen = {}

    class FakeBrain:
        used = "fake"

        def ask_json(self, prompt, system, schema):
            from brain import schemas
            assert schema is schemas.NATIVE_SEGMENT and "keeps the bass" in prompt and "deja los graves" in prompt
            seen["prompt"] = prompt
            return {"segment": {"id": "s99", "narration": "Un pasa bajos conserva el bajo."}}
    new = editor.redo_in({}, ldir, "s02", "en", "es", brain=FakeBrain(), log=lambda m: None)
    assert new["id"] == "s02" and new["visual"] == {"type": "plot", "expr": "sin(x)"}
    got = json.loads((ldir / "script.es.json").read_text(encoding="utf-8"))
    assert got["segments"][0] == es["segments"][0] and got["segments"][2] == es["segments"][2]
    assert got["segments"][1]["narration"] == "Un pasa bajos conserva el bajo."
    assert got["approved"]["hash"] == build.script_hash(got)
    assert len(list((ldir / "history").glob("script.es.*.json"))) == 1


# ----------------------------------------------------------------------------- FilmCraft: hand edits stay
S = editor.TICKS


def media(i, path, dur_s):
    return {"id": i, "name": Path(path).name, "kind": {"Media": {"media": {"File": {"path": path}},
                                                               "info": {"duration": int(dur_s * S)}}}}


def clip(cid, item, start_s, dur_s, source_in=0):
    return {"id": cid, "item": item, "start": int(start_s * S), "duration": int(dur_s * S), "source_in": source_in}


def project():
    items = {"5": {"id": 5, "kind": {"Sequence": {
        "video_tracks": [{"id": 1, "items": [clip(10, 6, 0, 3), clip(11, 7, 3, 2.5), clip(12, 8, 5.5, 2)]},
                         {"id": 20, "items": [clip(21, 9, 6.0, 1.0)]}],        # the owner's title over s03
        "audio_tracks": [{"id": 2, "items": [clip(13, 30, 0, 7.5)]}]}}},
        "6": media(6, "media/s01-aaaaaaaa.mp4", 3), "7": media(7, "media/s02-bbbbbbbb.mp4", 2.5),
        "8": media(8, "media/s03-cccccccc.mp4", 2), "9": media(9, "../../title.png", 1),
        "30": media(30, "media/voice-dddddddd.wav", 7.5)}
    return {"format": "filmcraft.project", "project": {"items": items}}


def test_scene_project_and_what_is_stale():
    p = project()
    assert editor.is_scene_project(p) and sorted(editor.scene_clips(p)) == ["s01", "s02", "s03"]
    assert editor.stale_media(p, {"s01": "aaaaaaaa", "s02": "eeeeeeee", "voice": "ffffffff"}) == \
        {"s02": "eeeeeeee", "voice": "ffffffff"}


def test_swap_a_longer_scene_moves_the_owners_later_clips():
    p = project()
    p["project"]["items"]["40"] = media(40, "media/s02-eeeeeeee.mp4", 3.5)
    r = editor.swap(p, "s02", 40, 3.5)
    v = p["project"]["items"]["5"]["kind"]["Sequence"]["video_tracks"]
    assert r["swapped"] == 1 and v[0]["items"][1]["item"] == 40 and v[0]["items"][1]["duration"] == int(3.5 * S)
    assert v[0]["items"][2]["start"] == int(6.5 * S)                    # s03 moved by +1 s
    assert v[1]["items"][0]["start"] == int(7.0 * S)                    # the owner's title moved with it
    assert v[0]["items"][0]["start"] == 0                               # s01 untouched


def test_swap_keeps_a_trim_the_owner_made():
    p = project()
    seq = p["project"]["items"]["5"]["kind"]["Sequence"]
    seq["video_tracks"][0]["items"][1].update(duration=int(1.5 * S), source_in=int(0.5 * S))
    p["project"]["items"]["40"] = media(40, "media/s02-eeeeeeee.mp4", 3.5)
    editor.swap(p, "s02", 40, 3.5)
    c = seq["video_tracks"][0]["items"][1]
    assert c["item"] == 40 and c["duration"] == int(1.5 * S) and seq["video_tracks"][0]["items"][2]["start"] == int(5.5 * S)


def test_swap_a_stem_gives_it_the_new_length():
    p = project()
    p["project"]["items"]["41"] = media(41, "media/voice-ffffffff.wav", 8.5)
    editor.swap(p, "voice", 41, 8.5, is_stem=True)
    a = p["project"]["items"]["5"]["kind"]["Sequence"]["audio_tracks"][0]["items"][0]
    assert a["item"] == 41 and a["duration"] == int(8.5 * S)


def test_filmcraft_keeps_an_edited_scene_project_and_rebuilds_an_untouched_one(tmp_path, monkeypatch):
    b = tmp_path / "build" / "en"
    ed = b / "edit"
    ed.mkdir(parents=True)
    tl = {"video": [{"segment": "s01", "path": "clips/s01.mp4", "dur_s": 3.0}], "stems": {"voice": "stems/voice.wav"}}
    (b / "timeline.json").write_text(json.dumps(tl))
    proj = ed / "lesson.fcproj"
    proj.write_text(json.dumps(project()))
    called = []
    monkeypatch.setattr(filmcraft, "find_cli", lambda cfg: "filmcraft-cli")
    monkeypatch.setattr(filmcraft, "update_edited", lambda *a, **k: called.append("swap") or {"ok": True, "status": "kept", "steps": []})
    monkeypatch.setattr(filmcraft, "build_project", lambda *a, **k: called.append("build") or {"ok": True, "status": "new", "steps": []})
    filmcraft.build({}, b, log=lambda m: None)                          # no .sha256 record: treated as edited
    proj.with_name("lesson.fcproj.sha256").write_text(filmcraft._digest(proj))
    filmcraft.build({}, b, log=lambda m: None)                          # untouched: rebuilt from the timeline
    assert called == ["swap", "build"]


def test_update_edited_imports_only_the_redone_clip_and_keeps_a_copy(tmp_path, monkeypatch):
    b = tmp_path / "build" / "en"
    (b / "clips").mkdir(parents=True)
    (b / "stems").mkdir()
    for sid in ("s01", "s02", "s03"):
        (b / "clips" / f"{sid}.mp4").write_bytes(sid.encode())
    (b / "stems" / "voice.wav").write_bytes(b"voice")
    ed = b / "edit"
    ed.mkdir()
    proj = ed / "lesson.fcproj"
    p = project()
    for k, sid in (("6", "s01"), ("7", "s02"), ("8", "s03")):            # media named after today's clips...
        f = editor.versioned(b / "clips" / f"{sid}.mp4", ed / "media", sid)
        p["project"]["items"][k]["kind"]["Media"]["media"]["File"]["path"] = f"media/{f.name}"
    f = editor.versioned(b / "stems" / "voice.wav", ed / "media", "voice")
    p["project"]["items"]["30"]["kind"]["Media"]["media"]["File"]["path"] = f"media/{f.name}"
    proj.write_text(json.dumps(p))
    (b / "clips" / "s02.mp4").unlink()
    (b / "clips" / "s02.mp4").write_bytes(b"s02 redone")                 # ...then s02 is redone
    tl = {"video": [{"segment": s, "path": f"clips/{s}.mp4", "dur_s": d, "at_s": a}
                    for s, d, a in (("s01", 3.0, 0), ("s02", 3.5, 3), ("s03", 2.0, 6.5))],
          "stems": {"voice": "stems/voice.wav"}, "duration_s": 8.5}
    imported = []

    def fake_call(self, args, label, timeout=600):
        if "file.import" in args:
            paths = json.loads(args[-1].split("=", 1)[1])
            imported.extend(Path(x).name for x in paths)
            d = json.loads(proj.read_text())
            d["project"]["items"]["50"] = media(50, Path(paths[0]).as_posix(), 3.5)
            proj.write_text(json.dumps(d))
            return {"exit": 0, "result": {"items": [{"id": 50, "path": paths[0]}]}}
        return {"exit": 0, "result": None}
    monkeypatch.setattr(filmcraft.Cli, "call", fake_call)
    r = filmcraft.update_edited("filmcraft-cli", tl, b, proj)
    assert r["ok"] and [x["key"] for x in r["swapped"]] == ["s02"]
    assert len(imported) == 1 and imported[0].startswith("s02-")
    assert Path(r["kept_copy"]).exists()
    d = json.loads(proj.read_text())
    assert d["project"]["items"]["5"]["kind"]["Sequence"]["video_tracks"][0]["items"][1]["item"] == 50
    assert (ed / "media" / f"s01-{build.cache.file_hash(b / 'clips' / 's01.mp4')[:8]}.mp4").read_bytes() == b"s01"


# ----------------------------------------------------------------------------- GUI
@pytest.fixture
def gui(tmp_path, monkeypatch, voices):
    jobs = []
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "enqueue", lambda title, args: jobs.append(args) or f"job{len(jobs)}")
    ldir = tmp_path / "topics" / "filters" / "lessons" / "l1"
    ldir.mkdir(parents=True)
    (tmp_path / "topics" / "filters" / "topic.json").write_text(json.dumps({"topic": "Filters"}))
    for lang in ("en", "es"):
        (ldir / f"script.{lang}.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    return jobs


def test_board_offers_voices_and_the_other_language(gui):
    st = server.board_state("filters", "l1", "es")
    assert st["voices"] == ["anchor", "maria", "es/anchor"] and st["voice"] == "anchor" and st["other_langs"] == ["en"]


def test_redo_with_the_other_language_queues_vc_edit(gui):
    k = {"slug": "filters", "lesson": "l1", "lang": "en", "segment": "s02", "narration": "A low-pass keeps the bass."}
    server.save_scene({**k, "action": "remake", "also": ["es", "../x", "fr"]})
    assert gui[-1] == ["edit", "redo", "topics/filters", "--lesson", "l1", "--lang", "en", "--segment", "s02",
                       "--also", "es"]
    server.save_scene({**k, "action": "remake"})
    assert gui[-1][0] == "build"


def test_voice_route_checks_the_name(gui):
    server.set_voice({"slug": "filters", "lesson": "l1", "lang": "es", "voice": "maria"})
    assert gui[-1] == ["edit", "voice", "topics/filters", "--lesson", "l1", "--lang", "es", "--voice", "maria"]
    with pytest.raises(ValueError):
        server.set_voice({"slug": "filters", "lesson": "l1", "lang": "es", "voice": "nobody"})


# ----------------------------------------------------------------------------- FilmCraft: a real 0.21.1 project
REAL = Path(__file__).parent / "fixtures" / "filmcraft" / "scene-project-0.21.1.fcproj"


def test_swap_on_a_real_filmcraft_project_moves_later_clips_and_markers():
    """Fixture: made by filmcraft-cli 0.21.1 from three scene clips (s01 2 s, s02 3 s, s03 2 s) and two stems,
    then edited through FilmCraft (the owner's marker OWNER at 6.5 s). The redone s02 is 4 s long."""
    p = json.loads(REAL.read_text(encoding="utf-8"))
    assert editor.is_scene_project(p) and sorted(editor.scene_clips(p)) == ["s01", "s02", "s03"]
    seq = editor._seq(p)
    old = next(v for v in p["project"]["items"].values() if v.get("name", "").startswith("s02-"))
    new = copy.deepcopy(old)
    new["id"], new["name"] = 999, "s02-ffffffff.mp4"
    m = new["kind"]["Media"]
    m["media"]["File"]["path"] = "media/s02-ffffffff.mp4"
    m["info"]["duration"] = 4 * S
    p["project"]["items"]["999"] = new
    r = editor.swap(p, "s02", 999, 4.0)
    clips = editor.scene_clips(p)
    assert r["swapped"] == 1 and clips["s02"][0]["item"] == 999 and clips["s02"][0]["duration"] == 4 * S
    assert clips["s03"][0]["start"] == 6 * S                            # was 5 s, the scene grew by 1 s
    assert clips["s02"][0]["name"] == "s02-ffffffff.mp4"                # the label FilmCraft shows on the clip
    marks = {mk["name"]: mk["start"] for mk in seq["markers"]}
    assert marks["s01"] == 0 and marks["s02"] == 2 * S                 # before the change: unmoved
    assert marks["s03"] == 6 * S and marks["OWNER"] == int(7.5 * S)    # after it: moved with the clips


# ----------------------------------------------------------------------------- Editor tab: waveform + prompts
class FakeBrain:
    used = "fake"

    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def ask_json(self, prompt, system, schema):
        from brain import schemas
        assert schemas.problems(self.reply, schema) == []                  # the reply fits the edit schema
        self.prompts.append(prompt)
        return self.reply


def test_scenes_in_a_selection_and_under_a_click():
    assert editor.scenes_in(TIMING, 2.0, 4.0) == ["s01", "s02"]
    assert editor.scenes_in(TIMING, 4.0, 2.0) == ["s01", "s02"]           # dragged right to left
    assert editor.scenes_in(TIMING, 2.98, 5.52) == ["s02"]                # a hair over the edges counts as no overlap
    assert editor.scenes_in(TIMING, 6.0, 6.0) == ["s03"]                  # a click
    assert editor.scenes_in(TIMING, 9.0, 9.5) == []


def test_only_the_picked_scenes_and_allowed_fields_are_kept():
    ch = [{"id": "s02", "narration": "new", "visual": {"type": "statement", "text": "x"}, "sfx": "pop", "reread": False},
          {"id": "s03", "narration": "not picked"}, "junk"]
    assert editor.keep_only(ch, ["s02"], ["script"]) == [{"id": "s02", "narration": "new"}]
    assert editor.keep_only(ch, ["s02"], ["effects", "voice"]) == [{"id": "s02", "sfx": "pop"}]
    assert editor.keep_only(ch, ["s02"], ["voice"]) == []


@pytest.fixture
def edit_lesson(tmp_path, voices):
    ldir = tmp_path / "l1"
    (ldir / "build" / "en").mkdir(parents=True)
    for lang in ("en", "es"):
        (ldir / f"script.{lang}.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    return ldir


def test_propose_writes_nothing_to_the_script_and_apply_does(edit_lesson):
    ldir = edit_lesson
    before = (ldir / "script.en.json").read_text(encoding="utf-8")
    fb = FakeBrain({"note": "shorter, with a whoosh", "narrator": "maria", "scenes": [
        {"id": "s02", "narration": "Low-pass: lows stay.", "sfx": {"tag": "whoosh", "at": "start"}, "reread": True},
        {"id": "s03", "narration": "outside the selection"}]})
    p = editor.propose({}, ldir, "en", ["s02"], ["script", "effects"], "shorter please", brain=fb, log=lambda m: None)
    assert (ldir / "script.en.json").read_text(encoding="utf-8") == before
    assert p["narrator"] is None                                           # voice not ticked: no narrator change
    (c,) = p["changes"]
    assert c["id"] == "s02" and c["after"]["narration"] == "Low-pass: lows stay." and not c["reread"]
    assert c["after"]["sfx"] == {"tag": "whoosh", "at": "start"} and c["before"]["narration"] == SCRIPT["segments"][1]["narration"]
    assert "shorter please" in fb.prompts[0] and "outside the selection" not in json.dumps(p)
    r = editor.apply(ldir, p["id"])
    sc = json.loads((ldir / "script.en.json").read_text(encoding="utf-8"))
    assert r["changed"] == ["s02"] and r["text_changed"] == ["s02"] and r["reread"] == [] and r["narrator"] is None
    assert sc["segments"][1]["narration"] == "Low-pass: lows stay." and sc["approved"]["hash"] == build.script_hash(sc)
    assert sc["segments"][0] == SCRIPT["segments"][0] and len(list((ldir / "history").glob("*.json"))) == 1
    with pytest.raises(ValueError, match="already applied"):
        editor.apply(ldir, p["id"])


def test_voice_proposal_rereads_a_line_and_may_change_the_narrator(edit_lesson):
    ldir = edit_lesson
    fb = FakeBrain({"note": "read again", "narrator": "maria", "scenes": [{"id": "s01", "reread": True}]})
    p = editor.propose({}, ldir, "es", ["s01"], ["voice"], "léela con más energía", brain=fb, log=lambda m: None)
    assert p["narrator"] == "maria" and p["changes"][0]["reread"]
    r = editor.apply(ldir, p["id"])
    assert r == {"lang": "es", "changed": [], "reread": ["s01"], "narrator": "maria", "text_changed": []}
    assert json.loads((ldir / "voice.json").read_text())["es"] == "maria"
    fb = FakeBrain({"note": "x", "narrator": "nobody", "scenes": []})
    assert editor.propose({}, ldir, "es", ["s01"], ["voice"], "x", brain=fb, log=lambda m: None)["narrator"] is None


def test_apply_refuses_a_stale_proposal_and_an_undrawable_beat(edit_lesson):
    ldir = edit_lesson
    fb = FakeBrain({"note": "x", "scenes": [{"id": "s02", "visual": {"type": "plot", "expr": "import os"}}]})
    p = editor.propose({}, ldir, "en", ["s02"], ["animation"], "plot something", brain=fb, log=lambda m: None)
    assert p["changes"][0]["problems"]
    with pytest.raises(ValueError, match="can't be drawn"):
        editor.apply(ldir, p["id"])
    fb = FakeBrain({"note": "x", "scenes": [{"id": "s02", "narration": "Changed."}]})
    p2 = editor.propose({}, ldir, "en", ["s02"], ["script"], "change", brain=fb, log=lambda m: None)
    sc = json.loads((ldir / "script.en.json").read_text(encoding="utf-8"))
    sc["segments"][0]["narration"] = "The owner edited this meanwhile."
    (ldir / "script.en.json").write_text(json.dumps(sc), encoding="utf-8")
    with pytest.raises(ValueError, match="changed since"):
        editor.apply(ldir, p2["id"])
    with pytest.raises(ValueError, match="bad proposal id"):
        editor.load_proposal(ldir, "../../x")


def test_propose_needs_a_request_an_aspect_and_a_scene(edit_lesson):
    fb = FakeBrain({"note": "", "scenes": []})
    for sids, aspects, req, msg in ((["s01"], [], "x", "pick what"), (["s01"], ["script"], "  ", "say what"),
                                    (["s09"], ["script"], "x", "no scene")):
        with pytest.raises(ValueError, match=msg):
            editor.propose({}, edit_lesson, "en", sids, aspects, req, brain=fb, log=lambda m: None)


def test_peaks_are_cached_by_the_media_hash(tmp_path, monkeypatch):
    import array
    import subprocess as sp
    media = tmp_path / "master.mp4"
    media.write_bytes(b"one")
    pcm = array.array("h", [0, 16384, -32768, 100] * 500).tobytes()
    calls = []
    monkeypatch.setattr(sp, "run", lambda cmd, **k: calls.append(cmd) or sp.CompletedProcess(cmd, 0, pcm, b""))
    out = editor.peaks("ffmpeg", media, tmp_path / "edit" / "peaks.json", n=10)
    assert len(out["peaks"]) == 10 and max(out["peaks"]) == 1.0 and out["duration"] == 1.0
    editor.peaks("ffmpeg", media, tmp_path / "edit" / "peaks.json", n=10)
    assert len(calls) == 1                                                  # cached
    media.write_bytes(b"two")
    editor.peaks("ffmpeg", media, tmp_path / "edit" / "peaks.json", n=10)
    assert len(calls) == 2                                                  # a new master: new peaks


def test_editor_state_lists_scenes_on_the_timeline(gui, monkeypatch):
    b = server.ROOT / "topics" / "filters" / "lessons" / "l1" / "build" / "en"
    b.mkdir(parents=True)
    (b / "timing.json").write_text(json.dumps(TIMING))
    st = server.editor_state("filters", "l1", "en")
    assert [(s["id"], s["start"], s["end"]) for s in st["scenes"]] == [("s01", 0.0, 3.0), ("s02", 3.0, 5.5), ("s03", 5.5, 7.5)]
    assert st["video"] is None and st["aspects"] == ["script", "voice", "animation", "effects"]
    assert st["other_langs"] == ["es"] and st["filmcraft"]["project"] is False


def test_edit_routes_ask_then_queue_vc_edit_apply(gui, monkeypatch):
    ldir = server.ROOT / "topics" / "filters" / "lessons" / "l1"
    (ldir / "build" / "en").mkdir(parents=True)
    (ldir / "build" / "en" / "timing.json").write_text(json.dumps(TIMING))
    seen = {}
    monkeypatch.setattr(editor, "propose", lambda cfg, ld, lang, sids, aspects, req: seen.update(sids=sids, aspects=aspects)
                        or {"id": "20261219-120000-en"})
    k = {"slug": "filters", "lesson": "l1", "lang": "en"}
    server.edit_ask({**k, "start": 3.2, "end": 6.0, "prompt": "x", "aspects": ["script", "evil"]})
    assert seen == {"sids": ["s02", "s03"], "aspects": ["script"]}
    with pytest.raises(ValueError, match="no scene"):
        server.edit_ask({**k, "start": 50, "end": 60, "prompt": "x", "aspects": ["script"]})
    (ldir / "edits").mkdir()
    (ldir / "edits" / "20261219-120000-en.json").write_text(json.dumps({"id": "20261219-120000-en", "lang": "en", "request": "x"}))
    server.edit_apply({**k, "id": "20261219-120000-en", "also": ["es", "fr", "../x"]})
    assert gui[-1] == ["edit", "apply", "topics/filters", "--lesson", "l1", "--lang", "en", "--proposal",
                       "20261219-120000-en", "--also", "es"]
    with pytest.raises(ValueError, match="another language"):
        server.edit_apply({**k, "lang": "es", "id": "20261219-120000-en"})


def test_open_in_filmcraft_needs_the_project(gui, monkeypatch):
    k = {"slug": "filters", "lesson": "l1", "lang": "en"}
    with pytest.raises(ValueError, match="no FilmCraft project"):
        server.open_in_filmcraft(k)
    ed = server.ROOT / "topics" / "filters" / "lessons" / "l1" / "build" / "en" / "edit"
    ed.mkdir(parents=True)
    (ed / "lesson.fcproj").write_text("{}")
    opened = []
    monkeypatch.setattr(server, "_filmcraft_app", lambda: "C:/FilmCraft/filmcraft.exe")
    monkeypatch.setattr(server.subprocess, "Popen", lambda args, **kw: opened.append(args))
    server.open_in_filmcraft(k)
    assert opened == [["C:/FilmCraft/filmcraft.exe", str(ed / "lesson.fcproj")]]


def test_wavesurfer_is_vendored_with_its_licence():
    v = server.VENDOR
    for f in ("wavesurfer.esm.js", "regions.esm.js", "timeline.esm.js", "LICENSE-wavesurfer.txt"):
        assert (v / f).is_file()
    assert "BSD 3-Clause" in (v / "LICENSE-wavesurfer.txt").read_text(encoding="utf-8")
    html = (server.HERE / "static" / "index.html").read_text(encoding="utf-8")
    assert "from '/vendor/wavesurfer.esm.js'" in html and 'data-tab="editor"' in html


def test_vc_edit_apply_rereads_rewrites_the_other_language_and_builds_both(tmp_path, monkeypatch, voices):
    import vc
    tdir = tmp_path / "topics" / "t"
    ldir = tdir / "lessons" / "l1"
    ldir.mkdir(parents=True)
    for lang in ("en", "es"):
        (ldir / f"script.{lang}.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    fb = FakeBrain({"note": "x", "scenes": [{"id": "s02", "narration": "Low-pass: lows stay."},
                                            {"id": "s03", "reread": True}]})
    p = editor.propose({}, ldir, "en", ["s02", "s03"], ["script", "voice"], "x", brain=fb, log=lambda m: None)
    did = []
    monkeypatch.setattr(build, "retake_lines", lambda t, lesson, lang, ids, log=print: did.append(("reread", lang, ids)))
    monkeypatch.setattr(editor, "redo_in", lambda cfg, ld, sid, src, lang: did.append(("redo", lang, sid)))
    monkeypatch.setattr(vc, "cmd_build", lambda a: did.append(("build", a.lang, a.lesson)) or 0)
    monkeypatch.setattr(vc.config, "load", lambda: {})
    assert vc.main(["edit", "apply", str(tdir), "--lesson", "l1", "--lang", "en", "--proposal", p["id"], "--also", "es"]) == 0
    assert did == [("reread", "en", ["s03"]), ("redo", "es", "s02"), ("build", ["en", "es"], ["l1"])]
