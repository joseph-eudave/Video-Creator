import json

from core import publish_state

FRESH = {"lesson": "l1", "video": "l1-en.mp4", "title": "New title", "needs_attention": False,
         "status": "awaiting spot-check"}


def test_first_build_writes_the_fresh_package():
    assert publish_state.merge(None, FRESH) == FRESH


def test_rebuild_keeps_postiz_ids_and_stays_scheduled():
    old = {**FRESH, "title": "Old", "status": "scheduled", "thumbnails": ["thumb_2.png", "thumb_1.png"],
           "postiz": {"youtube": {"post": "abc", "scheduled_at": "2026-12-12T10:00:00"}},
           "review_note": "ok", "reviewed_at": "2026-12-10T10:00:00"}
    out = publish_state.merge(old, dict(FRESH), now="2026-12-11T09:00:00")
    assert out["postiz"] == old["postiz"]
    assert out["status"] == "scheduled"
    assert out["thumbnails"] == ["thumb_2.png", "thumb_1.png"]
    assert out["title"] == "New title"                       # the build's own fields are fresh
    assert out["needs_attention"] is True
    assert out["rebuilt_after_scheduling"] == "2026-12-11T09:00:00"


def test_rebuild_after_review_asks_for_a_new_review_and_keeps_history():
    old = {**FRESH, "status": "approved", "review_note": "looks good", "reviewed_at": "2026-12-10T10:00:00"}
    out = publish_state.merge(old, dict(FRESH), now="2026-12-11T09:00:00")
    assert out["status"] == "awaiting spot-check"
    assert out["review_history"][-1]["status"] == "approved"
    assert out["review_history"][-1]["note"] == "looks good"


def test_partly_scheduled_package_keeps_its_status_so_postiz_finishes_the_rest():
    old = {**FRESH, "status": "approved", "postiz": {"tiktok": {"post": "t1"}}}
    out = publish_state.merge(old, dict(FRESH))
    assert out["status"] == "approved" and out["postiz"] == {"tiktok": {"post": "t1"}}


def test_write_merges_with_the_file_on_disk(tmp_path):
    f = tmp_path / "package.json"
    f.write_text(json.dumps({**FRESH, "status": "scheduled", "postiz": {"youtube": {"post": "x"}}}), encoding="utf-8")
    publish_state.write(f, dict(FRESH))
    on_disk = json.loads(f.read_text(encoding="utf-8"))
    assert on_disk["postiz"] == {"youtube": {"post": "x"}} and on_disk["status"] == "scheduled"
