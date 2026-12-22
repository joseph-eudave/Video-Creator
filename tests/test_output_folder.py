"""output/<topic>/: every final video lands there, whatever made it (core/outbox.py)."""
import json
import os
import time

from core import build, config, outbox

LESSONS = ["01-a", "02-b"]


def make_topic(root, name="my topic", horizontal=True, profiles_ok=True, thumbs=True):
    """A built topic: deliver.json per lesson/language and a publish package with its files."""
    t = root / "topics" / name
    (t / "lessons").mkdir(parents=True)
    (t / "topic.json").write_text(json.dumps({"topic": name, "languages": ["en", "es"]}), encoding="utf-8")
    (t / "plan.json").write_text(json.dumps({"lessons": [{"id": i} for i in LESSONS]}), encoding="utf-8")
    for lid in LESSONS:
        for lang in ("en", "es"):
            b = t / "lessons" / lid / "build" / lang
            b.mkdir(parents=True)
            prof = {"ok": profiles_ok, "problems": [] if profiles_ok else ["40s is under the 60s minimum"]}
            (b / "deliver.json").write_text(json.dumps({"file": str(t / "out" / f"{lid}-{lang}.mp4"),
                                                       "profiles": {"tiktok": prof}}), encoding="utf-8")
            d = t / "out" / "publish" / f"{lid}-{lang}"
            d.mkdir(parents=True)
            (d / f"{lid}-{lang}.mp4").write_bytes(b"vertical " + lid.encode() + lang.encode())
            (d / "cover.jpg").write_bytes(b"cover")
            pkg = {"lesson": lid, "language": lang, "title": f"Title {lid}", "video": f"{lid}-{lang}.mp4",
                   "cover": "cover.jpg", "status": "awaiting spot-check", "needs_attention": lid == "02-b"}
            if horizontal:
                (d / f"{lid}-{lang}-h.mp4").write_bytes(b"horizontal")
                pkg["video_horizontal"] = f"{lid}-{lang}-h.mp4"
            if thumbs:
                (d / "thumb_1.png").write_bytes(b"thumb")
                pkg["thumbnails"] = ["thumb_1.png"]
            (d / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
    return t


def cfg_at(root, monkeypatch, **output):
    monkeypatch.setattr(config, "ROOT", root)
    return {"output": output} if output else {}


def report(oks=None, stages=("voice", "deliver", "package")):
    oks = oks or {}
    return {"stages": list(stages), "languages": ["en", "es"],
            "lessons": {lid: {lang: {"ok": oks.get((lid, lang), True)} for lang in ("en", "es")} for lid in LESSONS}}


def test_default_folder_is_output_at_the_project_root(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    assert outbox.settings(cfg) == {"enabled": True, "folder": "output"}
    assert outbox.folder(cfg) == tmp_path / "output"


def test_shared_config_ships_the_output_setting():
    from pathlib import Path
    cfg = json.loads((Path(__file__).resolve().parents[1] / "config" / "pipeline.json").read_text(encoding="utf-8"))
    assert cfg["output"]["folder"] == "output" and cfg["output"]["enabled"] is True


def test_ready_videos_are_copied_with_16_9_copy_and_thumbnail(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    r = outbox.export_topic(cfg, t, report())
    dest = tmp_path / "output" / "my topic"
    assert len(r["exported"]) == 4 and not r["skipped"]
    for lid in LESSONS:
        for lang in ("en", "es"):
            assert (dest / f"{lid}-{lang}.mp4").read_bytes() == b"vertical " + lid.encode() + lang.encode()
            assert (dest / f"{lid}-{lang}-h.mp4").read_bytes() == b"horizontal"
            assert (dest / f"{lid}-{lang}-thumb.png").read_bytes() == b"thumb"
    # working files stay where they were
    assert (t / "out" / "publish" / "01-a-en" / "01-a-en.mp4").exists()
    index = (dest / "READY.md").read_text(encoding="utf-8")
    assert "`01-a-en.mp4`" in index and "Title 01-a" in index
    assert "look closely (flagged)" in index                         # 02-b needs attention
    assert not list(dest.glob("*.part"))


def test_failed_or_waiting_builds_are_copied_and_marked_do_not_upload(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    rep = report({("01-a", "es"): False})
    rep["lessons"]["02-b"]["en"] = {"ok": False, "waiting": "script not approved yet"}
    r = outbox.export_topic(cfg, t, rep)
    dest = tmp_path / "output" / "my topic"
    assert all((dest / f"{k}.mp4").exists() for k in ("01-a-en", "01-a-es", "02-b-en", "02-b-es"))
    assert r["flagged"] == {"01-a-es": "the build did not finish", "02-b-en": "script not approved yet"}
    index = (dest / "READY.md").read_text(encoding="utf-8")
    assert "do not upload yet: script not approved yet" in index and "| passed |" in index


def test_platform_check_failures_are_copied_with_the_reason(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, profiles_ok=False)
    r = outbox.export_topic(cfg, t, report())
    assert len(r["exported"]) == 4 and "under the 60s minimum" in r["flagged"]["01-a-en"]
    assert "do not upload yet: platform checks" in (tmp_path / "output" / "my topic" / "READY.md").read_text("utf-8")


def test_build_without_the_package_stage_still_copies_the_delivered_video(tmp_path, monkeypatch):
    """vc build --stage deliver (and Editor re-exports) land in output/ too; no package yet is said in READY.md."""
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    for lid in LESSONS:                                              # delivered, packaged later
        for lang in ("en", "es"):
            (t / "out" / f"{lid}-{lang}.mp4").write_bytes(b"delivered")
    import shutil
    shutil.rmtree(t / "out" / "publish" / "01-a-en")
    r = outbox.export_topic(cfg, t, report(stages=("deliver",)))
    assert len(r["exported"]) == 4 and r["flagged"] == {"01-a-en": "no publish package yet"}
    assert (tmp_path / "output" / "my topic" / "01-a-en.mp4").read_bytes() == b"delivered"


def test_no_final_video_is_skipped(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    for f in (t / "out" / "publish" / "01-a-en").glob("*.mp4"):
        f.unlink()
    r = outbox.export_topic(cfg, t, report())
    assert r["skipped"] == {"01-a-en": "no final video yet"}
    assert not (tmp_path / "output" / "my topic" / "01-a-en.mp4").exists()


def test_lessons_outside_this_build_are_left_alone(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    rep = report()
    del rep["lessons"]["02-b"]
    outbox.export_topic(cfg, t, rep)
    assert not (tmp_path / "output" / "my topic" / "02-b-en.mp4").exists()


def test_no_report_backfill_uses_the_build_outputs(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    assert len(outbox.export_topic(cfg, t)["exported"]) == 4             # no out/report.json at all


def test_setting_moves_or_turns_off_the_copy(tmp_path, monkeypatch):
    t = make_topic(tmp_path)
    cfg = cfg_at(tmp_path, monkeypatch, folder="ready videos")
    outbox.export_topic(cfg, t, report())
    assert (tmp_path / "ready videos" / "my topic" / "01-a-en.mp4").exists()
    off = cfg_at(tmp_path, monkeypatch, enabled=False)
    assert outbox.export_topic(off, t, report())["exported"] == []
    assert not (tmp_path / "output").exists()


def test_without_horizontal_or_thumbnails_cover_frame_is_used(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, horizontal=False, thumbs=False)
    outbox.export_topic(cfg, t, report())
    dest = tmp_path / "output" / "my topic"
    assert not (dest / "01-a-en-h.mp4").exists()
    assert (dest / "01-a-en-thumb.jpg").read_bytes() == b"cover"
    # thumbnails made later replace the cover frame in output/
    d = t / "out" / "publish" / "01-a-en"
    (d / "thumb_1.png").write_bytes(b"thumb")
    pkg = json.loads((d / "package.json").read_text())
    pkg["thumbnails"] = ["thumb_1.png"]
    (d / "package.json").write_text(json.dumps(pkg))
    assert outbox.refresh_package(cfg, d / "package.json", log=lambda *_: None)
    assert (dest / "01-a-en-thumb.png").exists() and not (dest / "01-a-en-thumb.jpg").exists()


def test_refresh_never_adds_a_video_that_is_not_there_yet(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    assert not outbox.refresh_package(cfg, t / "out" / "publish" / "01-a-en" / "package.json")
    assert not (tmp_path / "output").exists()


def test_branded_delivered_file_wins_over_the_plain_package_copy(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    dj = t / "lessons" / "01-a" / "build" / "en" / "deliver.json"
    d = json.loads(dj.read_text())
    (t / "out" / "01-a-en.mp4").write_bytes(b"with watermark")
    (t / "out" / "01-a-en-h.mp4").write_bytes(b"16:9 with watermark")
    d["file_horizontal"] = str(t / "out" / "01-a-en-h.mp4")
    dj.write_text(json.dumps(d))
    outbox.export_topic(cfg, t, report())
    dest = tmp_path / "output" / "my topic"
    assert (dest / "01-a-en.mp4").read_bytes() == b"with watermark"
    assert (dest / "01-a-en-h.mp4").read_bytes() == b"16:9 with watermark"
    assert (dest / "01-a-es.mp4").read_bytes() == b"vertical 01-aes"            # no delivered file: package copy


def test_rebuilt_video_replaces_the_old_copy(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    outbox.export_topic(cfg, t, report())
    src = t / "out" / "publish" / "01-a-en" / "01-a-en.mp4"
    src.write_bytes(b"new render, longer")
    later = time.time() + 5
    os.utime(src, (later, later))
    outbox.export_topic(cfg, t, report())
    assert (tmp_path / "output" / "my topic" / "01-a-en.mp4").read_bytes() == b"new render, longer"


def test_build_copies_ready_videos_and_records_them(tmp_path, monkeypatch):
    """build() hands its report to the outbox after the stages; the report says where each ready video is."""
    t = make_topic(tmp_path)
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "load", lambda path=None: {"languages": ["en", "es"]})
    class Package:                                                    # stands in for the real package stage
        name, gpu = "package", False

        def plan(self, ctx, L, lang):
            return {}, [], []

        def run(self, ctx, L, lang, log):
            return {}
    monkeypatch.setattr(build, "STAGES", ["package"])
    monkeypatch.setitem(build.STAGE_OBJS, "package", Package())
    monkeypatch.setattr(build, "_spot_check", lambda ctx, lessons: None)
    rep = build.build(t)
    assert rep["output"]["exported"] == 4
    assert rep["lessons"]["01-a"]["en"]["ready"].endswith("01-a-en.mp4")
    assert json.loads((t / "out" / "report.json").read_text(encoding="utf-8"))["output"]["exported"] == 4


def test_gui_settings_write_the_output_folder_to_the_local_file(tmp_path, monkeypatch):
    from gui import server
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "pipeline.json").write_text(json.dumps({"languages": ["en"]}), encoding="utf-8")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    st = server.save_settings({"output_folder": "D:/uploads", "output_enabled": True})
    assert st["output"]["folder"] == "D:/uploads"
    local = json.loads((tmp_path / "config" / "pipeline.local.json").read_text())
    assert local == {"output": {"enabled": True, "folder": "D:/uploads"}}
    import pytest
    with pytest.raises(ValueError):
        server.save_settings({"output_folder": "bad|name"})


# ----------------------------------------------------------------------------- every writer goes through outbox
def test_test_topics_are_marked_as_tests(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, name="test-room-acoustics-phase9")
    r = outbox.export_topic(cfg, t, report())
    assert r["test"] is True
    index = (tmp_path / "output" / t.name / "READY.md").read_text(encoding="utf-8")
    assert "TEST topic" in index and "TEST render, not for upload" in index
    assert "look closely (flagged)" in index                         # QA flags stay visible for tests too
    led = json.loads((tmp_path / "output" / t.name / "ready.json").read_text(encoding="utf-8"))
    assert led["files"]["01-a-en.mp4"]["test"] is True


def test_topic_json_test_flag_wins_over_the_name(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, name="room-acoustics")
    assert not outbox.is_test(cfg, t)
    tj = json.loads((t / "topic.json").read_text())
    (t / "topic.json").write_text(json.dumps({**tj, "test": True}))
    assert outbox.is_test(cfg, t)
    t2 = make_topic(tmp_path, name="test-but-real")
    (t2 / "topic.json").write_text(json.dumps({**tj, "test": False}))
    assert not outbox.is_test(cfg, t2)
    assert outbox.is_test({"output": {"test_prefixes": ["exp-"]}}, tmp_path / "topics" / "exp-1")


def test_hand_run_render_is_placed_with_vc_output_file(tmp_path, monkeypatch):
    """A one-off script render: vc output <topic> --file x.mp4 puts it in output/<topic>/ and READY.md."""
    from types import SimpleNamespace
    import vc
    t = make_topic(tmp_path)
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "load", lambda path=None: {})
    one_off = tmp_path / "scratch" / "room render v3.mp4"
    one_off.parent.mkdir()
    one_off.write_bytes(b"one-off")
    a = SimpleNamespace(topic=str(t), file=str(one_off), lesson=None, lang=None, name=None, test=True, note="tried")
    assert vc.cmd_output(a) == 0
    dest = tmp_path / "output" / "my topic"
    assert (dest / "room render v3.mp4").read_bytes() == b"one-off"
    index = (dest / "READY.md").read_text(encoding="utf-8")
    assert "`room render v3.mp4`" in index and "TEST render" in index and "tried" in index
    # as a lesson's final video it takes the lesson's name and its checks
    a = SimpleNamespace(topic=str(t), file=str(one_off), lesson="01-a", lang="en", name=None, test=False, note=None)
    assert vc.cmd_output(a) == 0
    assert (dest / "01-a-en.mp4").read_bytes() == b"one-off"
    led = json.loads((dest / "ready.json").read_text(encoding="utf-8"))
    assert led["files"]["01-a-en.mp4"]["source"] == "script" and led["files"]["01-a-en.mp4"]["checks"] is None


def test_vc_output_without_topic_sweeps_every_delivered_topic(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    import vc
    make_topic(tmp_path, name="a topic")
    make_topic(tmp_path, name="test-b")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "load", lambda path=None: {})
    a = SimpleNamespace(topic=None, file=None, lesson=None, lang=None, name=None, test=False, note=None)
    assert vc.cmd_output(a) == 0
    assert (tmp_path / "output" / "a topic" / "01-a-en.mp4").exists()
    assert (tmp_path / "output" / "test-b" / "02-b-es.mp4").exists()
    assert "(test topic)" in capsys.readouterr().out


def test_deliver_stage_puts_the_video_in_output_at_once(tmp_path, monkeypatch):
    """Every path that delivers (full build, vc build --stage deliver, Editor tab re-export) goes through Deliver."""
    t = make_topic(tmp_path)
    monkeypatch.setattr(config, "ROOT", tmp_path)
    b = t / "lessons" / "01-a" / "build" / "en"
    (b / "master.mp4").write_bytes(b"master")
    (b / "landscape.json").write_text(json.dumps({"enabled": False}))
    monkeypatch.setattr(build.config, "ffmpeg", lambda cfg: "ffmpeg")     # CI has no ffmpeg; nothing runs it
    monkeypatch.setattr(build.audio, "probe_seconds", lambda ff, f: 30.0)
    monkeypatch.setattr(build.brand, "load", lambda: None)
    monkeypatch.setattr(build.brand, "finish_params", lambda kit: None)
    monkeypatch.setattr(build.encode, "video_args", lambda cfg, ff, log=None: [])
    monkeypatch.setattr(build.config, "profiles", lambda cfg, names: {"tiktok": {"min_s": 0, "max_s": 60}})
    ctx = build.Ctx(cfg={}, topic_dir=t, topic={}, langs=["en"])
    L = build.Lesson("01-a", t / "lessons" / "01-a", {"id": "01-a"})
    info = build.STAGE_OBJS["deliver"].run(ctx, L, "en", log=lambda *_: None)
    out = tmp_path / "output" / "my topic" / "01-a-en.mp4"
    assert out.read_bytes() == b"master" and info["output"] == str(out)


def test_compile_long_video_lands_in_output(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    (t / "out" / "long").mkdir()
    lv = t / "out" / "long" / "my topic-en.mp4"
    lv.write_bytes(b"long")
    (t / "out" / "long" / "my topic-en.chapters.txt").write_text("0:00 Intro\n")
    dst = outbox.export_long(cfg, t, {"file": str(lv), "problems": [], "left_out": ["02-b"]}, "en",
                             log=lambda *_: None)
    assert dst == tmp_path / "output" / "my topic" / "long-en.mp4" and dst.read_bytes() == b"long"
    assert (dst.parent / "long-en.chapters.txt").exists()
    index = (dst.parent / "READY.md").read_text(encoding="utf-8")
    assert "## Other videos" in index and "left out (not built): 02-b" in index


def test_shorts_of_a_topic_video_land_in_output_shorts(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    sd = t / "out" / "shorts" / "long" / "en"
    sd.mkdir(parents=True)
    (sd / "clip-short01-x.mp4").write_bytes(b"short")
    res = {"source": str(t / "out" / "long" / "my topic-en.mp4"),
           "clips": [{"file": str(sd / "clip-short01-x.mp4"), "title": "Why rooms ring"}]}
    made = outbox.export_shorts(cfg, res, "en", log=lambda *_: None)
    assert made == [tmp_path / "output" / "my topic" / "shorts" / "clip-short01-x.mp4"]
    assert "Why rooms ring" in (tmp_path / "output" / "my topic" / "READY.md").read_text(encoding="utf-8")
    # a video outside any topic has no topic folder: nothing is placed
    assert outbox.export_shorts(cfg, {"source": str(tmp_path / "x.mp4"), "clips": []}) == []


def test_every_final_video_writer_calls_the_outbox():
    """Guard: the code paths that write a final video all hand it to core/outbox.py."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    src = (root / "pipeline" / "core" / "build.py").read_text(encoding="utf-8")
    deliver = src[src.index("class Deliver("):src.index("class Qa(")]
    assert "outbox.export(" in deliver and "outbox.export_topic(" in src
    assert "outbox.export_long(" in (root / "pipeline" / "core" / "compile.py").read_text(encoding="utf-8")
    assert "outbox.export_shorts(" in (root / "pipeline" / "core" / "shorts.py").read_text(encoding="utf-8")
    assert "outbox.place_file(" in (root / "pipeline" / "vc.py").read_text(encoding="utf-8")


def test_output_place_rejects_folders_in_names(tmp_path, monkeypatch):
    import pytest
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    f = tmp_path / "v.mp4"
    f.write_bytes(b"v")
    with pytest.raises(ValueError):
        outbox.place(cfg, t, f, "../elsewhere.mp4")


def test_mcp_serves_the_export_card_and_places_a_video(tmp_path, monkeypatch):
    """Any agent, a small local model included, gets the export step card and a tool that places the file."""
    import pytest
    pytest.importorskip("mcp.server.mcpserver")
    from review import mcp_server as m
    card = m.get_step_card("export")
    assert "output/<topic>/" in card and "vc output" in card and "--test" in card
    assert "OUTPUT" in str(m.STEPS["export"][1]) and "One shared function" in m.get_guide("export")
    t = make_topic(tmp_path, name="test-mcp")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "load", lambda path=None: {})
    v = t / "out" / "hand.mp4"
    v.write_bytes(b"hand")
    r = m.export_video(str(t), str(v), lesson="01-a", lang="en")
    assert r["file"].endswith("01-a-en.mp4") and (tmp_path / "output" / "test-mcp" / "01-a-en.mp4").exists()
    with pytest.raises(ValueError):
        m.export_video(str(t), str(tmp_path.parent / "elsewhere.mp4"))


def test_agent_guides_tell_every_agent_to_export_to_output():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for f in ("CLAUDE.md", "AGENTS.md", ".claude/skills/make-animated-video/SKILL.md",
              ".claude/skills/run-topic-e2e/SKILL.md", "output/README.md"):
        text = (root / f).read_text(encoding="utf-8")
        assert ("output/" in text or "output\\" in text) and "vc output" in text, f


def test_gui_note_says_what_ready_md_says(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, profiles_ok=False)
    assert outbox.ready_note(cfg, t, "01-a", "en") == ""
    outbox.export_topic(cfg, t, report())
    assert outbox.ready_note(cfg, t, "01-a", "en").startswith("in output/, do not upload yet: platform checks")
    t2 = make_topic(tmp_path, name="ok topic")
    outbox.export_topic(cfg, t2, report())
    assert outbox.ready_note(cfg, t2, "01-a", "en") == "in output/, ready to upload"
    t3 = make_topic(tmp_path, name="test-x")
    outbox.export_topic(cfg, t3, report())
    assert "TEST render" in outbox.ready_note(cfg, t3, "01-a", "en")


def test_stage_that_fell_back_runs_again_next_build(tmp_path, monkeypatch):
    """Music fell back to the pad (ACE-Step out of VRAM): no stamp, so the next build tries ACE-Step again."""
    t = make_topic(tmp_path)
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "load", lambda path=None: {"languages": ["en"]})
    runs = []

    class Music:
        name, gpu = "music", False

        def plan(self, ctx, L, lang):
            return {}, [], []

        def run(self, ctx, L, lang, log):
            runs.append(L.id)
            return {"retry": len(runs) == 1}
    monkeypatch.setattr(build, "STAGES", ["music"])
    monkeypatch.setitem(build.STAGE_OBJS, "music", Music())
    monkeypatch.setattr(build, "_spot_check", lambda ctx, lessons: None)
    lesson = [LESSONS[0]]
    for _ in range(3):
        build.build(t, langs=["en"], lessons=lesson)
    assert len(runs) == 2                     # fell back, ran again and worked, then cached
