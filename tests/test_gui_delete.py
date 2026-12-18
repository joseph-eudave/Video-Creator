"""Delete a video from the GUI list: off the list only, or also its generated files on disk (gui/server.py).
Everything here runs in a temporary folder; no real topic is touched."""
import json
import os
import sys
from pathlib import Path

import pytest

from gui import server

TOPIC = {"topic": "Filters", "languages": ["en", "es"], "creator_note": "keep me"}
PLAN = {"lessons": [{"id": "01-cutoff", "title": "Cutoff"}, {"id": "02-slope", "title": "Slope"}]}


def put(p: Path, data: bytes = b"x") -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


@pytest.fixture
def root(tmp_path, monkeypatch):
    r = tmp_path / "video creator"
    t = r / "topics" / "filters"
    put(t / "topic.json", json.dumps(TOPIC).encode())
    put(t / "plan.json", json.dumps(PLAN).encode())
    for lesson in ("01-cutoff", "02-slope"):
        for lang in ("en", "es"):
            put(t / "lessons" / lesson / f"script.{lang}.json", b"{}")
            put(t / "lessons" / lesson / "build" / lang / "render.mp4", b"r" * 100)
            put(t / "lessons" / lesson / "build" / lang / "edit" / "lesson.fcproj", b"owner edits")
            put(t / "lessons" / lesson / "voice" / lang / "s01.wav", b"w" * 50)
            put(t / "out" / f"{lesson}-{lang}.mp4", b"v" * 200)
            put(t / "out" / "publish" / f"{lesson}-{lang}" / "package.json", json.dumps({"status": "approved"}).encode())
    put(t / "out" / "01-cutoff-en-h.mp4", b"h")
    put(t / "out" / "filters-en.mp4", b"long-form")                 # compiled long-form video: not this video's
    put(t / "out" / "report.json", b"{}")
    monkeypatch.setattr(server, "ROOT", r)
    jobs = []
    monkeypatch.setattr(server, "store", lambda: type("S", (), {"recent": lambda self, n=20: jobs})())
    return r, jobs


def files(r: Path) -> set[str]:
    return {p.relative_to(r).as_posix() for p in r.rglob("*") if p.is_file()}


def key(**kw):
    return {"slug": "filters", "lesson": "01-cutoff", "lang": "en", **kw}


def topic_json(r):
    return json.loads((r / "topics" / "filters" / "topic.json").read_text(encoding="utf-8"))


def test_remove_from_the_list_only_touches_no_file_and_can_be_undone(root, monkeypatch):
    r, _ = root
    monkeypatch.setattr(server, "live_stages", lambda *a: {})
    before = files(r) - {"topics/filters/topic.json"}
    out = server.delete_video(key(mode="hide"))
    assert out == {"ok": True, "hidden": "01-cutoff|en", "removed": []}
    assert files(r) - {"topics/filters/topic.json"} == before
    t = topic_json(r)
    assert t["hidden_videos"] == ["01-cutoff|en"] and t["creator_note"] == "keep me"      # other keys kept
    state = server.topics_state()[0]["lessons"]
    assert state[0]["langs"]["en"]["hidden"] and not state[0]["langs"]["es"]["hidden"]
    server.delete_video(key(mode="show"))
    assert "hidden_videos" not in topic_json(r) and topic_json(r)["creator_note"] == "keep me"


def test_the_dialog_is_told_exactly_what_would_go(root):
    r, _ = root
    f = server.video_files("filters", "01-cutoff", "en")
    assert f["paths"] == ["topics/filters/lessons/01-cutoff/build/en/", "topics/filters/lessons/01-cutoff/voice/en/",
                          "topics/filters/out/01-cutoff-en.mp4", "topics/filters/out/01-cutoff-en-h.mp4",
                          "topics/filters/out/publish/01-cutoff-en/"]
    assert f["files"] == 6 and f["bytes"] == 100 + 11 + 50 + 200 + 1 + len(json.dumps({"status": "approved"}))
    assert f["hand_edited"] == ["topics/filters/lessons/01-cutoff/build/en/edit/lesson.fcproj"]
    assert f["package_status"] == "approved" and not f["busy"]
    assert "topics/filters/lessons/01-cutoff/script.en.json" in f["keeps"]


def test_deleting_from_disk_removes_only_this_videos_output(root):
    r, _ = root
    before = files(r)
    gone = {"topics/filters/lessons/01-cutoff/build/en/render.mp4",
            "topics/filters/lessons/01-cutoff/build/en/edit/lesson.fcproj",
            "topics/filters/lessons/01-cutoff/voice/en/s01.wav", "topics/filters/out/01-cutoff-en.mp4",
            "topics/filters/out/01-cutoff-en-h.mp4", "topics/filters/out/publish/01-cutoff-en/package.json"}
    out = server.delete_video(key(mode="disk", confirm="delete 01-cutoff-en"))
    assert len(out["removed"]) == 5 and out["hidden"] == "01-cutoff|en"
    assert files(r) == (before - gone)                                     # topic.json changes, but still exists
    for kept in ("topics/filters/lessons/01-cutoff/script.en.json", "topics/filters/lessons/01-cutoff/build/es/render.mp4",
                 "topics/filters/lessons/02-slope/build/en/render.mp4", "topics/filters/out/filters-en.mp4",
                 "topics/filters/out/report.json", "topics/filters/plan.json"):
        assert kept in files(r)
    assert (r / "topics" / "filters" / "lessons" / "01-cutoff" / "build").is_dir()      # only the en folder went
    assert topic_json(r)["hidden_videos"] == ["01-cutoff|en"]


@pytest.mark.parametrize("confirm", [None, "", "yes", "delete 01-cutoff-es", "delete 02-slope-en"])
def test_disk_delete_needs_the_dialogs_exact_confirmation(root, confirm):
    r, _ = root
    before = files(r)
    with pytest.raises(ValueError, match="confirmation"):
        server.delete_video(key(mode="disk", confirm=confirm))
    assert files(r) == before


def test_nothing_is_deleted_while_a_job_works_on_the_topic(root):
    r, jobs = root
    jobs.append({"status": "running", "args": ["build", "topics/filters", "--lesson", "02-slope"]})
    before = files(r)
    assert server.video_files("filters", "01-cutoff", "en")["busy"]
    with pytest.raises(ValueError, match="queued or running"):
        server.delete_video(key(mode="disk", confirm="delete 01-cutoff-en"))
    assert files(r) == before
    jobs[0]["status"] = "done"
    server.delete_video(key(mode="disk", confirm="delete 01-cutoff-en"))


@pytest.mark.parametrize("bad", [{"slug": "../filters"}, {"lesson": "../01-cutoff"}, {"lesson": "09-missing"},
                                 {"lang": "e/n"}, {"slug": "other"}, {"mode": "wipe"}, {"mode": None}])
def test_unknown_or_unsafe_videos_are_refused(root, bad):
    r, _ = root
    before = files(r)
    with pytest.raises(ValueError):
        server.delete_video(key(**{"mode": "hide", **bad}))
    assert files(r) == before


def _junction(link: Path, target: Path) -> None:
    if sys.platform != "win32":
        os.symlink(target, link, target_is_directory=True)
        return
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


def test_a_link_inside_the_build_folder_is_never_followed(root, tmp_path):
    r, _ = root
    outside = put(tmp_path / "owner files" / "precious.txt", b"keep")
    _junction(r / "topics" / "filters" / "lessons" / "01-cutoff" / "build" / "en" / "linked", outside.parent)
    with pytest.raises(ValueError, match="link"):
        server.delete_video(key(mode="disk", confirm="delete 01-cutoff-en"))
    assert outside.read_bytes() == b"keep"
    assert (r / "topics" / "filters" / "out" / "01-cutoff-en.mp4").exists()     # refused before anything went


def test_an_output_folder_that_points_elsewhere_is_refused(root, tmp_path):
    r, _ = root
    vdir = r / "topics" / "filters" / "lessons" / "01-cutoff" / "voice"
    import shutil
    shutil.rmtree(vdir)
    elsewhere = put(tmp_path / "shared voices" / "en" / "take.wav", b"take").parent.parent
    _junction(vdir, elsewhere)
    with pytest.raises(ValueError, match="refused"):
        server.delete_video(key(mode="disk", confirm="delete 01-cutoff-en"))
    assert (elsewhere / "en" / "take.wav").read_bytes() == b"take"


def test_a_video_never_built_can_still_be_removed_from_the_list(root):
    r, _ = root
    import shutil
    t = r / "topics" / "filters"
    for p in (t / "lessons" / "02-slope" / "build" / "es", t / "lessons" / "02-slope" / "voice" / "es",
              t / "out" / "publish" / "02-slope-es"):
        shutil.rmtree(p)
    (t / "out" / "02-slope-es.mp4").unlink()
    assert server.video_files("filters", "02-slope", "es")["paths"] == []
    assert server.delete_video(key(lesson="02-slope", lang="es", mode="disk", confirm="delete 02-slope-es"))["removed"] == []


def test_routes_go_through_the_guard():
    src = Path(server.__file__).read_text(encoding="utf-8")
    post = src[src.index("    def do_POST(self):"):src.index("_INSTANCE")]
    get = src[src.index("    def do_GET(self):"):src.index("    def do_POST(self):")]
    assert 'if u.path == "/api/delete_video":' in post and "delete_video(b)" in post
    assert 'if u.path == "/api/video_files":' in get


def test_the_dialog_makes_the_disk_delete_deliberate():
    page = (Path(server.__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    body = page[page.index("async function askDelete("):page.index("function renderTopics() {")]
    assert "Remove from the list" in body and "cannot be undone" in body and 'class="danger"' in body
    assert 'id="delDisk" type="button" style="margin-top:8px" disabled' in body      # off until the box is ticked
    assert "$('#delCancel').focus()" in body and "confirmWord = `delete ${lesson}-${lang}`" in body
    assert "data-delete=" in page and "data-show=" in page
