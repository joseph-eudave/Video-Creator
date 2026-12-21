"""Views at hour 6 and hour 24, the channel's normal, hits at 3x and what the weekly plan does next (research
2026-12-20, suggestion 6). No network: views are given."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from core import analytics, config

T0 = datetime(2026, 12, 21, 18, 30, tzinfo=timezone.utc)


def post(i: int, views: float, platform: str = "youtube", pillar: str = "filters") -> dict:
    return {"post_id": f"p{i}", "platform": platform, "scheduled_at": (T0 + timedelta(days=i)).isoformat(),
            "views": views, "pillar": pillar, "title": f"lesson {i}", "lang": "en"}


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(analytics, "DB", tmp_path / "a.sqlite")
    monkeypatch.setattr(analytics, "WEIGHTS", tmp_path / "w.json")
    monkeypatch.setattr(analytics, "REPORTS", tmp_path / "reports")
    return analytics.db()


def test_checkpoints_are_due_at_hour_6_and_24_within_their_grace():
    s = T0.isoformat()
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=5), set()) == []
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=6, minutes=20), set()) == [(6, False)]
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=9), set()) == [(6, True)]       # late, still counts
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=13), set()) == []               # past the grace
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=24, minutes=5), {6}) == [(24, False)]
    assert analytics.due_checkpoints(s, T0 + timedelta(hours=24, minutes=5), {6, 24}) == []
    assert analytics.due_checkpoints(None, T0, set()) == []


def test_snapshot_stores_each_checkpoint_once(db):
    db.execute("INSERT INTO posts VALUES ('p1','youtube','t','01','en','filters','{}','x',?,NULL)", (T0.isoformat(),))
    db.commit()
    got = analytics.snapshot(now=T0 + timedelta(hours=6, minutes=10), views={"p1": 420}, log=lambda *_: None)
    assert got == [{"post_id": "p1", "hour": 6, "views": 420, "late": False}]
    assert analytics.snapshot(now=T0 + timedelta(hours=7), views={"p1": 500}, log=lambda *_: None) == []
    analytics.snapshot(now=T0 + timedelta(hours=25), views={"p1": 900}, log=lambda *_: None)
    assert analytics.checkpoints(analytics.db())["p1"] == {6: 420.0, 24: 900.0}


def test_snapshot_does_nothing_while_analytics_is_off(db):
    assert config.load()["analytics"]["enabled"] is False
    assert analytics.snapshot(log=lambda *_: None) == []


def test_normal_is_the_median_of_the_20_before_and_a_hit_is_3x():
    rows = [post(i, 100 + i) for i in range(25)] + [post(25, 400), post(26, 1000)]
    scored = {r["post_id"]: r for r in analytics.hits(rows)}
    assert scored["p0"]["normal"] is None and not scored["p0"]["hit"]
    assert scored["p25"]["n_before"] == 20 and scored["p25"]["normal"] == pytest.approx(114.5)
    assert scored["p25"]["hit"] and scored["p25"]["ratio"] == pytest.approx(3.49, abs=0.01)
    assert scored["p26"]["hit"]
    assert not scored["p24"]["hit"]
    other = analytics.hits([post(0, 10, "tiktok"), post(1, 1000)])          # platforms are judged apart
    assert all(r["normal"] is None for r in other)


def test_plan_hints_follow_the_rules():
    early = analytics.plan_hints(analytics.hits([post(i, 100) for i in range(5)]))
    assert early["too_early"] == [{"platform": "youtube", "posts": 5}] and not early["change_idea"]
    flat = analytics.plan_hints(analytics.hits([post(i, 100) for i in range(22)]))
    assert flat["change_idea"] == [{"platform": "youtube", "posts": 22}]
    rows = [post(i, 100) for i in range(12)] + [post(12, 500, pillar="space"), post(13, 100)]
    hit = analytics.plan_hints(analytics.hits(rows))
    assert hit["after_hit"] == [{"platform": "youtube", "series": "space", "title": "lesson 12", "ratio": 5.0, "next": 4}]
    assert any("next 5" in r for r in hit["rules"])


def test_weekly_report_lists_hits_and_writes_plan_hints(db, tmp_path):
    for i in range(14):
        db.execute("INSERT INTO posts VALUES (?,?,?,?,?,?,?,?,?,NULL)",
                   (f"p{i}", "youtube", "t", f"{i:02d}", "en", "filters", "{}", f"lesson {i}",
                    (T0 + timedelta(days=i)).isoformat()))
        db.execute("INSERT INTO metrics VALUES (?,?,?,?,?,?)",
                   (f"p{i}", "views", "2026-12-30", 1000.0 if i == 13 else 100.0, "postiz", "now"))
    db.execute("INSERT INTO checkpoints VALUES ('p13', 6, 300, 'x', 0)")
    db.commit()
    r = analytics.report(log=lambda *_: None)
    assert [h["title"] for h in r["hits"]] == ["lesson 13"] and r["checkpoints"]["p13"] == {6: 300.0}
    hints = json.loads((tmp_path / "analytics-plan-hints.json").read_text(encoding="utf-8"))
    assert hints["after_hit"][0]["series"] == "filters"
    md = next((tmp_path / "reports").glob("week-*.md")).read_text(encoding="utf-8")
    assert "## Hits" in md and "10.0x" in md and "h6 300" in md and "weekly lesson plan" in md
