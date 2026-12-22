import json

import pytest

from core import publish_state


@pytest.fixture(autouse=True)
def _owner_input_given(monkeypatch):
    """These tests are about scheduling, not the owner-input hold (tests/test_owner_input.py covers that)."""
    from publish import postiz
    monkeypatch.setattr(postiz, "held_for_owner_input", lambda *a, **k: False)


FRESH = {"lesson": "l1", "video": "l1-en.mp4", "title": "New title", "needs_attention": False,
         "status": "awaiting spot-check"}


def test_first_build_writes_the_fresh_package():
    assert publish_state.merge(None, FRESH) == FRESH


def test_rebuild_keeps_postiz_ids_and_waits_for_a_new_review():
    old = {**FRESH, "title": "Old", "status": "scheduled", "thumbnails": ["thumb_2.png", "thumb_1.png"],
           "postiz": {"youtube": {"post": "abc", "scheduled_at": "2026-12-12T10:00:00"}},
           "review_note": "ok", "reviewed_at": "2026-12-10T10:00:00"}
    out = publish_state.merge(old, dict(FRESH), now="2026-12-11T09:00:00")
    assert out["postiz"] == old["postiz"]
    assert out["status"] == "awaiting spot-check"            # the new video needs a new review
    assert "thumbnails" not in out                           # made again from the new script
    assert out["previous_thumbnails"]["thumbnails"] == ["thumb_2.png", "thumb_1.png"]
    assert out["title"] == "New title"                       # the build's own fields are fresh
    assert out["needs_attention"] is True
    assert out["rebuilt_after_scheduling"] == "2026-12-11T09:00:00"


def test_rebuild_after_review_asks_for_a_new_review_and_keeps_history():
    old = {**FRESH, "status": "approved", "review_note": "looks good", "reviewed_at": "2026-12-10T10:00:00"}
    out = publish_state.merge(old, dict(FRESH), now="2026-12-11T09:00:00")
    assert out["status"] == "awaiting spot-check"
    assert out["review_history"][-1]["status"] == "approved"
    assert out["review_history"][-1]["note"] == "looks good"


def test_partly_scheduled_package_waits_for_approval_before_the_other_platforms():
    old = {**FRESH, "status": "scheduled", "reviewed_at": "2026-12-10T10:00:00",
           "postiz": {"youtube": {"post": "y1"}}}
    out = publish_state.merge(old, dict(FRESH), now="2026-12-11T09:00:00")
    assert out["status"] == "awaiting spot-check" and out["postiz"] == {"youtube": {"post": "y1"}}
    assert out["review_history"][-1]["status"] == "scheduled"


def _plan_with(tmp_path, monkeypatch, pkg):
    from publish import postiz
    d = tmp_path / "topics" / "t" / "out" / "publish" / "l1-en"
    d.mkdir(parents=True)
    (d / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
    monkeypatch.setattr(postiz, "ROOT", tmp_path)
    cfg = {"publishing": {"postiz": {"accounts": {"youtube": {"en": "yt"}, "tiktok": {"en": "tt"}}}}}
    return sorted(i["platform"] for i in postiz.plan(cfg))


def test_rebuilt_video_is_not_sent_to_the_missing_platform_until_approved_again(tmp_path, monkeypatch):
    rebuilt = {**FRESH, "language": "en", "status": "scheduled", "reviewed_at": "2026-12-10T10:00:00",
               "rebuilt_after_scheduling": "2026-12-11T09:00:00", "postiz": {"youtube": {"post": "y1"}}}
    assert _plan_with(tmp_path, monkeypatch, rebuilt) == []
    approved = {**rebuilt, "status": "approved", "reviewed_at": "2026-12-11T10:00:00"}
    assert _plan_with(tmp_path / "again", monkeypatch, approved) == ["tiktok"]


def test_write_merges_with_the_file_on_disk(tmp_path):
    f = tmp_path / "package.json"
    f.write_text(json.dumps({**FRESH, "status": "scheduled", "postiz": {"youtube": {"post": "x"}}}), encoding="utf-8")
    publish_state.write(f, dict(FRESH))
    on_disk = json.loads(f.read_text(encoding="utf-8"))
    assert on_disk["postiz"] == {"youtube": {"post": "x"}} and on_disk["status"] == "awaiting spot-check"


def test_a_touched_up_video_keeps_the_chosen_thumbnail_until_its_words_change():
    old = {**FRESH, "thumbnail_text": "El aire no vuela", "thumbnails": ["thumb_2.png", "thumb_1.png"],
           "thumbnail_source": "ideogram-4.6-local"}
    new = {**FRESH, "thumbnail_text": "El aire no vuela"}
    assert publish_state.merge(old, new)["thumbnails"] == ["thumb_2.png", "thumb_1.png"]
    assert "thumbnails" not in publish_state.merge(old, {**new, "thumbnail_text": "Otra cosa"})
    assert "thumbnails" not in publish_state.merge({**old, "thumbnail_source": "cover-frame"}, new)


def test_the_owner_picks_a_thumbnail(tmp_path):
    from publish import thumbs
    f = tmp_path / "package.json"
    f.write_text(json.dumps({"licences": [{"path": "thumb_*.png", "engine": "ideogram-4.6-local"}], "postiz": {"a": 1}}))
    for i in (1, 2, 3):
        (tmp_path / f"thumb_{i}.png").write_bytes(b"x")
    assert thumbs.pick(f, 2) and not thumbs.pick(f, 7)
    got = json.loads(f.read_text(encoding="utf-8"))
    assert got["thumbnails"] == ["thumb_2.png", "thumb_1.png", "thumb_3.png"] and got["postiz"] == {"a": 1}
    assert got["thumbnail_source"] == "ideogram-4.6-local"
