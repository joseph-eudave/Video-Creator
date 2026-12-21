"""output/<topic>/: finished videos that passed their checks are copied there (core/outbox.py)."""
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


def test_failed_or_waiting_builds_are_not_copied(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    rep = report({("01-a", "es"): False})
    rep["lessons"]["02-b"]["en"] = {"ok": False, "waiting": "script not approved yet"}
    r = outbox.export_topic(cfg, t, rep)
    dest = tmp_path / "output" / "my topic"
    assert not (dest / "01-a-es.mp4").exists() and not (dest / "02-b-en.mp4").exists()
    assert (dest / "01-a-en.mp4").exists() and (dest / "02-b-es.mp4").exists()
    assert r["skipped"] == {"01-a-es": "the build did not finish", "02-b-en": "script not approved yet"}


def test_platform_check_failures_are_not_copied(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path, profiles_ok=False)
    r = outbox.export_topic(cfg, t, report())
    assert r["exported"] == [] and "under the 60s minimum" in r["skipped"]["01-a-en"]
    assert not (tmp_path / "output" / "my topic").exists()


def test_build_without_the_package_stage_copies_nothing(tmp_path, monkeypatch):
    cfg = cfg_at(tmp_path, monkeypatch)
    t = make_topic(tmp_path)
    r = outbox.export_topic(cfg, t, report(stages=("visuals",)))
    assert r["exported"] == [] and not (tmp_path / "output").exists()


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


def test_refresh_never_adds_a_video_that_was_not_ready(tmp_path, monkeypatch):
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
