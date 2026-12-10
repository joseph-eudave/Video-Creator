"""YouTube Analytics (optional M9 source): average % viewed, view duration, subscribers gained per video.

Needs (once): an OAuth client of type "Desktop app" in the same Google Cloud project as the YouTube upload app,
saved as config/google/client_secret.json, then `vc analytics auth` (opens the browser; you sign in, nothing is
typed here). Token: data/secrets/youtube-token.json (local only). Libraries: google-api-python-client,
google-auth-oauthlib (Apache-2.0), installed by FINISH INSTALL.bat.
Videos are matched to our posts by title (the package title), since Postiz ids are not YouTube ids.
"""

from __future__ import annotations

import json
import time
from datetime import date, timedelta
from pathlib import Path

from core import config

SECRET = config.ROOT / "config" / "google" / "client_secret.json"
TOKEN = config.ROOT / "data" / "secrets" / "youtube-token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly",
          "https://www.googleapis.com/auth/youtube.force-ssl"]          # force-ssl: comment replies (M8 inbox)


def creds(interactive: bool = False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    if (not c or not c.valid) and interactive:
        from google_auth_oauthlib.flow import InstalledAppFlow
        if not SECRET.exists():
            raise RuntimeError(f"save the OAuth client (Desktop app) as {SECRET} first")
        c = InstalledAppFlow.from_client_secrets_file(str(SECRET), SCOPES).run_local_server(port=0)
    if not c or not c.valid:
        raise RuntimeError("not signed in: run `vc analytics auth` once")
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(c.to_json(), encoding="utf-8")
    return c


def services():
    from googleapiclient.discovery import build
    c = creds()
    return build("youtube", "v3", credentials=c, cache_discovery=False), \
        build("youtubeAnalytics", "v2", credentials=c, cache_discovery=False)


def uploads(yt) -> dict[str, str]:
    """title (lower) -> video id for the channel's recent uploads."""
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    out, tok = {}, None
    for _ in range(4):                                       # last ~200 uploads
        r = yt.playlistItems().list(part="snippet", playlistId=pl, maxResults=50, pageToken=tok).execute()
        for it in r.get("items", []):
            out[it["snippet"]["title"].strip().lower()] = it["snippet"]["resourceId"]["videoId"]
        tok = r.get("nextPageToken")
        if not tok:
            break
    return out


def pull(c, posts: list[dict], log=print) -> int:
    if not TOKEN.exists():
        return 0
    yt, ya = services()
    titles = uploads(yt)
    mine = {}
    for p in posts:
        if not str(p["platform"]).startswith("youtube"):          # youtube (Short) and youtube_h (regular)
            continue
        vid = p.get("video_id") or titles.get((p.get("title") or "").strip().lower())
        if vid:
            mine[vid] = p["post_id"]
            c.execute("UPDATE posts SET video_id=? WHERE post_id=?", (vid, p["post_id"]))
    if not mine:
        return 0
    metrics = "views,averageViewPercentage,averageViewDuration,likes,shares,comments,subscribersGained,estimatedMinutesWatched"
    names = {"views": "views", "averageViewPercentage": "avg_pct_viewed", "averageViewDuration": "avg_view_s",
             "likes": "likes", "shares": "shares", "comments": "comments", "subscribersGained": "subs_gained",
             "estimatedMinutesWatched": "watch_minutes"}
    today, n = date.today().isoformat(), 0
    ids = list(mine)
    for i in range(0, len(ids), 40):
        r = ya.reports().query(ids="channel==MINE", startDate=(date.today() - timedelta(days=365)).isoformat(),
                               endDate=today, metrics=metrics, dimensions="video",
                               filters="video==" + ",".join(ids[i:i + 40])).execute()
        cols = [h["name"] for h in r.get("columnHeaders", [])]
        for row in r.get("rows", []):
            d = dict(zip(cols, row))
            for k, m in names.items():
                if k in d:
                    c.execute("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)",
                              (mine[d["video"]], m, today, float(d[k]), "youtube", time.strftime("%Y-%m-%dT%H:%M:%S")))
                    n += 1
    c.commit()
    return n
