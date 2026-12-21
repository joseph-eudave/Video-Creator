"""Analytics loop (M9): collect stats, weekly report, feed the planner.

    vc analytics pull        daily: Postiz post analytics for every published post (+ YouTube Analytics if signed in)
    vc analytics report      weekly report -> data/reports/week-YYYY-Www.md/.json, and data/analytics-weights.json
    vc analytics auth        once: sign in to YouTube Analytics (optional, adds retention / % viewed)
    vc analytics show        last report as text
    vc analytics snapshot    hourly once posting starts: views at hour 6 and hour 24 of each post (needs
                             analytics.enabled; set up as a scheduled task then, see docs/worklog/SCHEDULED.md)

Hits (research 2026-12-20, suggestion 6, from a study of 3,098 Shorts): a post's "normal" is the median views of
the last 20 posts on the same platform before it; a hit is 3x normal or more. Most of a Short's life is decided in
its first 6 hours, so views are kept at hour 6 and hour 24. The weekly report lists the hits and writes
data/analytics-plan-hints.json for the weekly lesson-plan task: after a hit, plan the next 5 lessons in that
series' format with a new twist; don't judge an idea before 10 posts; 20-30 posts with no hit: change the idea,
not the posting time (time of day and day of week made no difference in the study).

Sources
  Postiz public API (self-hosted works the same): GET /analytics/post/{postId}?date=N for each post the pipeline
  scheduled (ids are in each package.json -> postiz). Labels differ by platform; they are normalised below.
  YouTube Analytics API (optional, engines/yt_analytics.py): views, average % viewed, average view duration,
  subscribers gained, per video.
Storage: data/analytics.sqlite (posts, metrics: one row per post x metric x day).
Feedback: the weekly report writes data/analytics-weights.json:
  pillars  multiplier per series (0.7-1.3) used by the backlog score
  axes     weights per variation value (hook style, pacing, layout...) used by the variation picker
Weights move slowly (half way toward the evidence each week, needs >= 3 videos per group) and never reach 0,
so the channel keeps exploring.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

DB = config.ROOT / "data" / "analytics.sqlite"
WEIGHTS = config.ROOT / "data" / "analytics-weights.json"
REPORTS = config.ROOT / "data" / "reports"
NORMAL = {"views": "views", "view": "views", "video views": "views", "plays": "views", "impressions": "impressions",
          "reach": "reach", "likes": "likes", "like": "likes", "reactions": "likes", "comments": "comments",
          "shares": "shares", "share": "shares", "saves": "saves", "saved": "saves", "favorites": "saves",
          "followers": "followers", "subscribers": "followers", "subscribers gained": "subs_gained",
          "average view percentage": "avg_pct_viewed", "average view duration": "avg_view_s",
          "watch time": "watch_minutes", "estimated minutes watched": "watch_minutes", "engagement": "engagement"}


def db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript("""
      CREATE TABLE IF NOT EXISTS posts (post_id TEXT PRIMARY KEY, platform TEXT, topic TEXT, lesson TEXT, lang TEXT,
        pillar TEXT, variation TEXT, title TEXT, scheduled_at TEXT, video_id TEXT);
      CREATE TABLE IF NOT EXISTS metrics (post_id TEXT, metric TEXT, day TEXT, value REAL, source TEXT,
        fetched_at TEXT, PRIMARY KEY (post_id, metric, day, source));
      CREATE TABLE IF NOT EXISTS aggregation (post_id TEXT, metric TEXT, agg TEXT, PRIMARY KEY (post_id, metric));
      CREATE TABLE IF NOT EXISTS checkpoints (post_id TEXT, hour INTEGER, views REAL, taken_at TEXT, late INTEGER,
        PRIMARY KEY (post_id, hour));""")
    return c


def published(scheduled_at: str | None, now: datetime | None = None) -> bool:
    """True once the post's scheduled time has passed. Compares real instants, so the channel's UTC offset in
    scheduled_at and this PC's own time zone can differ."""
    if not scheduled_at:
        return True
    try:
        when = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
    except ValueError:
        return True
    now = now or datetime.now(timezone.utc)
    if when.tzinfo is None:
        when = when.astimezone()                                # naive: this PC's local time
    return when <= now


def _norm(label: str) -> str:
    k = re.sub(r"\s+", " ", str(label).strip().lower())
    return NORMAL.get(k, re.sub(r"[^a-z0-9]+", "_", k).strip("_"))


def known_posts() -> list[dict]:
    """Every post the pipeline scheduled through Postiz, with its lesson context."""
    rows = []
    for pk in (config.ROOT / "topics").glob("*/out/publish/*/package.json"):
        p = json.loads(pk.read_text(encoding="utf-8"))
        tdir = pk.parents[3]
        topic = json.loads((tdir / "topic.json").read_text(encoding="utf-8-sig")) if (tdir / "topic.json").exists() else {}
        plan = json.loads((tdir / "plan.json").read_text(encoding="utf-8-sig")) if (tdir / "plan.json").exists() else {}
        var = next((l.get("variation", {}) for l in plan.get("lessons", []) if l["id"] == p.get("lesson")), {})
        for platform, info in (p.get("postiz") or {}).items():
            if info.get("post"):
                rows.append({"post_id": str(info["post"]), "platform": platform, "topic": tdir.name,
                             "lesson": p.get("lesson"), "lang": p.get("language"), "pillar": topic.get("series"),
                             "variation": json.dumps(var), "title": p.get("title"), "scheduled_at": info.get("scheduled_at"),
                             "video_id": info.get("video_id")})
    return rows


def pull(days: int = 30, log=print) -> dict:
    cfg = config.load()
    c = db()
    posts = known_posts()
    for p in posts:
        c.execute("INSERT OR REPLACE INTO posts VALUES (:post_id,:platform,:topic,:lesson,:lang,:pillar,:variation,"
                  ":title,:scheduled_at,:video_id)", p)
    c.commit()
    got, now = 0, time.strftime("%Y-%m-%dT%H:%M:%S")
    import sys
    sys.path.insert(0, str(config.ROOT / "pipeline"))
    from publish import postiz
    pz = cfg.get("publishing", {}).get("postiz", {})
    for p in posts:
        if not published(p["scheduled_at"]):
            continue                                          # not published yet
        try:
            data = postiz._req(pz, "GET", f"/analytics/post/{p['post_id']}?date={days}", log=lambda *_: None)
        except Exception as e:                                # noqa: BLE001 - one post never stops the pull
            log(f"analytics: {p['platform']} {p['lesson']}: {str(e)[:160]}")
            continue
        for series in data if isinstance(data, list) else []:
            m = _norm(series.get("label", ""))
            c.execute("INSERT OR REPLACE INTO aggregation VALUES (?,?,?)",      # how Postiz says to total the points
                      (p["post_id"], m, str(series.get("aggregation") or "sum")))
            for pt in series.get("data", []):
                try:
                    c.execute("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)",
                              (p["post_id"], m, str(pt.get("date"))[:10], float(pt.get("total") or 0), "postiz", now))
                    got += 1
                except (TypeError, ValueError):
                    continue
    c.commit()
    yt = 0
    try:
        from engines import yt_analytics
        yt = yt_analytics.pull(c, posts, log=log)
    except Exception as e:                                    # noqa: BLE001 - optional source
        log(f"analytics: YouTube Analytics skipped ({str(e)[:160]})")
    log(f"analytics: {len(posts)} posts, {got} Postiz data points, {yt} YouTube data points")
    return {"posts": len(posts), "postiz_points": got, "youtube_points": yt}


def _latest(c, metric: str) -> dict[str, float]:
    """Lifetime value per post. Postiz labels each series with how to total it ("aggregation": sum by default,
    average or latest); guessing from the shape counted growing daily views as a running total."""
    out, series = {}, defaultdict(list)
    for pid, day, v in c.execute("SELECT post_id, day, value FROM metrics WHERE metric=? AND source='postiz' "
                                 "ORDER BY day", (metric,)):
        series[pid].append(v)
    agg = dict(c.execute("SELECT post_id, agg FROM aggregation WHERE metric=?", (metric,)).fetchall())
    for pid, vals in series.items():
        how = agg.get(pid, "sum")
        out[pid] = vals[-1] if how == "latest" else (sum(vals) / len(vals) if how == "average" else sum(vals))
    for pid, v in c.execute("SELECT post_id, value FROM metrics WHERE metric=? AND source='youtube' "
                            "AND day=(SELECT MAX(day) FROM metrics m2 WHERE m2.post_id=metrics.post_id "
                            "AND m2.metric=metrics.metric AND m2.source='youtube')", (metric,)):
        out[pid] = v                                          # YouTube lifetime values win
    return out


def report(log=print) -> dict:
    c = db()
    posts = {r[0]: dict(zip(["post_id", "platform", "topic", "lesson", "lang", "pillar", "variation", "title",
                             "scheduled_at", "video_id"], r)) for r in c.execute("SELECT * FROM posts")}
    views, likes, shares = _latest(c, "views"), _latest(c, "likes"), _latest(c, "shares")
    saves, comments, pct = _latest(c, "saves"), _latest(c, "comments"), _latest(c, "avg_pct_viewed")
    rows = []
    for pid, p in posts.items():
        v = views.get(pid)
        if v is None:
            continue
        eng = (likes.get(pid, 0) + 2 * shares.get(pid, 0) + 2 * saves.get(pid, 0) + comments.get(pid, 0)) / max(v, 1)
        rows.append({**p, "views": v, "engagement": round(eng, 4), "pct_viewed": pct.get(pid)})
    # score per video: views relative to its platform median x (1 + engagement x 10) x retention when known
    by_plat = defaultdict(list)
    for r in rows:
        by_plat[r["platform"]].append(r["views"])
    med = {k: sorted(v)[len(v) // 2] or 1 for k, v in by_plat.items()}
    for r in rows:
        r["score"] = round(r["views"] / med[r["platform"]] * (1 + 10 * r["engagement"])
                           * ((r["pct_viewed"] or 60) / 60), 3)
    groups = {"pillar": defaultdict(list)}
    axes = defaultdict(lambda: defaultdict(list))
    for r in rows:
        groups["pillar"][r["pillar"] or "none"].append(r["score"])
        for k, v in json.loads(r["variation"] or "{}").items():
            axes[k][str(v)].append(r["score"])
    mean = lambda xs: sum(xs) / len(xs)                       # noqa: E731
    overall = mean([r["score"] for r in rows]) if rows else 1.0
    wk = datetime.now().strftime("%G-W%V")
    old = json.loads(WEIGHTS.read_text(encoding="utf-8")) if WEIGHTS.exists() else {"pillars": {}, "axes": {}}
    if old.get("week") == wk and "base" in old:              # re-run in the same week: step from last week's weights
        old = old["base"]

    def step(prev: float, evidence: list[float]) -> float:
        if len(evidence) < 3:
            return prev
        target = max(0.7, min(1.3, mean(evidence) / overall))
        return round(prev + (target - prev) / 2, 3)
    new = {"updated": time.strftime("%Y-%m-%d"), "week": wk, "videos": len(rows),
           "base": {"pillars": old.get("pillars", {}), "axes": old.get("axes", {})},
           "pillars": {k: step(old.get("pillars", {}).get(k, 1.0), v) for k, v in groups["pillar"].items()},
           "axes": {ax: {val: step(old.get("axes", {}).get(ax, {}).get(val, 1.0), v) for val, v in vals.items()}
                    for ax, vals in axes.items()}}
    WEIGHTS.parent.mkdir(parents=True, exist_ok=True)
    WEIGHTS.write_text(json.dumps(new, indent=1), encoding="utf-8")
    top = sorted(rows, key=lambda r: -r["score"])
    scored = hits(rows)
    cps = checkpoints(c)
    hint = plan_hints(scored)
    (WEIGHTS.parent / "analytics-plan-hints.json").write_text(json.dumps({"week": wk, **hint}, indent=1,
                                                                         ensure_ascii=False), encoding="utf-8")
    out = {"week": wk, "videos": len(rows), "top": top[:5], "bottom": top[-3:] if len(top) > 5 else [],
           "pillars": {k: {"videos": len(v), "avg_score": round(mean(v), 2)} for k, v in groups["pillar"].items()},
           "axes": {ax: {val: {"videos": len(v), "avg_score": round(mean(v), 2)} for val, v in vals.items()}
                    for ax, vals in axes.items()},
           "weights": {k: v for k, v in new.items() if k != "base"},
           "hits": [{k: r.get(k) for k in ("platform", "lang", "title", "views", "normal", "ratio", "pillar")}
                    for r in scored if r["hit"]],
           "checkpoints": {pid: cps[pid] for pid in posts if pid in cps}, "plan_hints": hint}
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f"week-{wk}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# Sinwave weekly report {wk}", "", f"{len(rows)} videos with data.", "", "## Best videos"]
    md += [f"- {r['score']:.2f} · {r['platform']} {r['lang']} · {r['title']} ({int(r['views'])} views)" for r in top[:5]]
    md += ["", "## Hits (3x the median of the 20 posts before, same platform)"]
    md += [f"- {r['ratio']}x · {r['platform']} {r['lang']} · {r['title']} ({int(r['views'])} views, normal "
           f"{int(r['normal'])})" for r in scored if r["hit"]] or ["- none yet"]
    md += ["", "## Hour 6 and hour 24 (views)"]
    md += [f"- {posts[pid]['platform']} {posts[pid]['lang']} · {posts[pid]['title']}: "
           + ", ".join(f"h{h} {int(v)}" for h, v in sorted(cps[pid].items())) for pid in posts if pid in cps] \
        or ["- none yet (vc analytics snapshot runs hourly once posting starts)"]
    md += ["", "## For the weekly lesson plan (data/analytics-plan-hints.json)"]
    md += [f"- after a hit on {h['platform']} ({h['series'] or 'no series'}: {h['title']}): {h['next']} more lesson(s) "
           "in that format with a new twist" for h in hint["after_hit"]]
    md += [f"- {h['platform']}: only {h['posts']} posts, too early to judge the idea" for h in hint["too_early"]]
    md += [f"- {h['platform']}: {h['posts']} posts and no hit: change the idea, not the posting time"
           for h in hint["change_idea"]]
    md += ["", "## Series (score: views vs platform median, x engagement, x retention)"]
    md += [f"- {k}: {v['avg_score']} over {v['videos']} videos -> weight {new['pillars'].get(k)}" for k, v in out["pillars"].items()]
    md += ["", "## What the planner changes next week",
           "Series weights above feed the topic backlog; variation weights feed the hook/layout/pacing picker.",
           "Groups with fewer than 3 videos keep their weight until there is enough evidence."]
    (REPORTS / f"week-{wk}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log(f"analytics: report {wk}, {len(rows)} videos -> {REPORTS / f'week-{wk}.md'}")
    return out


# ----------------------------------------------------------------------------- hour 6 / hour 24, hits
CHECKPOINTS = (6, 24)
GRACE_H = {6: 6, 24: 12}          # a reading up to this many hours after the checkpoint still counts (marked late)
HIT_FACTOR = 3.0
NORMAL_WINDOW = 20


def _when(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        w = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    return w if w.tzinfo else w.astimezone()


def due_checkpoints(scheduled_at: str | None, now: datetime, done: set[int]) -> list[tuple[int, bool]]:
    """[(hour, late)] checkpoints to read now: the post is at least `hour` old, not read yet, and not past the grace
    window. late = read more than one hour after the checkpoint."""
    w = _when(scheduled_at)
    if w is None:
        return []
    age = (now - w).total_seconds() / 3600
    return [(h, age > h + 1) for h in CHECKPOINTS if h not in done and h <= age <= h + GRACE_H[h]]


def snapshot(now: datetime | None = None, views: dict | None = None, log=print) -> list[dict]:
    """Record views at hour 6 and hour 24 for every post that reached one. views: {post_id: lifetime views}
    (default: a fresh pull, then the stored totals). Returns the readings written."""
    cfg = config.load()
    if views is None and not cfg.get("analytics", {}).get("enabled"):
        log("analytics is off (analytics.enabled): turn it on when posting starts")
        return []
    now = now or datetime.now(timezone.utc)
    c = db()
    if views is None:
        pull(days=2, log=log)
        views = _latest(c, "views")
    rows = c.execute("SELECT post_id, scheduled_at FROM posts").fetchall()
    out = []
    for pid, sched in rows:
        done = {h for (h,) in c.execute("SELECT hour FROM checkpoints WHERE post_id=?", (pid,))}
        for h, late in due_checkpoints(sched, now, done):
            if pid not in views:
                continue
            c.execute("INSERT OR REPLACE INTO checkpoints VALUES (?,?,?,?,?)",
                      (pid, h, float(views[pid]), now.isoformat(timespec="seconds"), int(late)))
            out.append({"post_id": pid, "hour": h, "views": views[pid], "late": late})
    c.commit()
    log(f"analytics: {len(out)} checkpoint reading(s)")
    return out


def checkpoints(c) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for pid, h, v in c.execute("SELECT post_id, hour, views FROM checkpoints"):
        out[pid][int(h)] = v
    return out


def _median(xs: list[float]) -> float:
    xs = sorted(xs)
    n = len(xs)
    return 0.0 if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def hits(rows: list[dict], window: int = NORMAL_WINDOW, factor: float = HIT_FACTOR) -> list[dict]:
    """Each post with its normal (median views of the `window` posts on its platform before it; the first post
    has none) and whether it is a hit (>= factor x normal). rows: {post_id, platform, scheduled_at, views, ...}."""
    out = []
    by_plat = defaultdict(list)
    for r in rows:
        by_plat[r["platform"]].append(r)
    for plat, rs in by_plat.items():
        rs = sorted(rs, key=lambda r: _when(r.get("scheduled_at")) or datetime.min.replace(tzinfo=timezone.utc))
        for i, r in enumerate(rs):
            before = [x["views"] for x in rs[max(0, i - window):i]]
            normal = _median(before) if before else None
            out.append({**r, "n_before": len(before), "normal": normal,
                        "ratio": round(r["views"] / normal, 2) if normal else None,
                        "hit": bool(normal) and r["views"] >= factor * normal})
    return out


def plan_hints(scored: list[dict]) -> dict:
    """What the weekly lesson-plan task should do, per platform and series."""
    hints = {"after_hit": [], "too_early": [], "change_idea": [], "rules": [
        "after a hit (3x normal), plan the next 5 lessons in that series' format with a new twist",
        "do not judge an idea before 10 posts",
        "20-30 posts with no hit: change the idea, not the posting time"]}
    by_plat = defaultdict(list)
    for r in scored:
        by_plat[r["platform"]].append(r)
    for plat, rs in by_plat.items():
        n = len(rs)
        last_hit = max((i for i, r in enumerate(rs) if r["hit"]), default=None)
        if last_hit is not None and n - 1 - last_hit < 5:
            h = rs[last_hit]
            hints["after_hit"].append({"platform": plat, "series": h.get("pillar"), "title": h.get("title"),
                                       "ratio": h.get("ratio"), "next": 5 - (n - 1 - last_hit)})
        if n < 10:
            hints["too_early"].append({"platform": plat, "posts": n})
        elif n >= 20 and last_hit is None:
            hints["change_idea"].append({"platform": plat, "posts": n})
    return hints


def weights() -> dict:
    try:
        return json.loads(WEIGHTS.read_text(encoding="utf-8")) if WEIGHTS.exists() else {}
    except ValueError:
        return {}


def latest_report() -> dict | None:
    rs = sorted(REPORTS.glob("week-*.json")) if REPORTS.exists() else []
    return json.loads(rs[-1].read_text(encoding="utf-8")) if rs else None
