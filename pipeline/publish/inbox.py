"""Comment inbox (M8): new YouTube comments -> drafted replies -> the owner approves each one -> posted.

    vc inbox fetch       new comment threads on the channel since the last fetch (+ drafts for each)
    vc inbox list        what is waiting
    vc inbox send        post every reply the owner approved in the GUI (never anything else)

Uses the same YouTube sign-in as analytics (`vc analytics auth`; scope youtube.force-ssl lets it reply).
Drafts come from the brain with the lesson's script as context: short, correct, in the commenter's language,
in the channel's voice. Spam and abuse are marked "skip"; questions about business, collaborations or
anything personal are marked "needs you" with no draft. Nothing is ever posted without approval.
TikTok and Instagram comments are not reachable through their APIs for this kind of account yet.
Store: data/inbox.json.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from core import config

STORE = config.ROOT / "data" / "inbox.json"
SYSTEM = ("You reply to YouTube comments for Sinwave, an educational channel about sound, music and audio. "
          "Reply with one JSON object and nothing else.")


def load() -> dict:
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {"since": None, "items": []}


def save(d: dict) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def _lesson_context(title: str) -> str:
    """The script of the lesson a video came from (matched by its packaged title), for grounded replies."""
    t = (title or "").strip().lower()
    for pk in (config.ROOT / "topics").glob("*/out/publish/*/package.json"):
        p = json.loads(pk.read_text(encoding="utf-8"))
        if (p.get("title") or "").strip().lower() == t:
            lesson = pk.parents[3] / "lessons" / p["lesson"] / f"script.{p.get('language', 'en')}.json"
            if lesson.exists():
                s = json.loads(lesson.read_text(encoding="utf-8"))
                return " ".join(x.get("narration", "") for x in s.get("segments", []))[:3000] + \
                    "\nSources: " + ", ".join(s.get("sources", [])[:3])
    return ""


def draft(item: dict) -> dict:
    from brain import schemas
    from brain.llm import Brain
    prompt = f"""A viewer commented on the video "{item['video_title']}".

WHAT THE VIDEO SAYS: {_lesson_context(item['video_title']) or '(script not found)'}

COMMENT by {item['author']}: {item['text']}

Decide:
- "reply": a question, correction, thanks or idea about the topic. Write the reply: at most 2 short sentences, in the
  commenter's language, friendly and plain, factually correct (stay within what the video says or well-established
  facts; if unsure, say you'll look into it). If they point out a real mistake, thank them and acknowledge it.
  No emojis spam, no links, no promises about future videos unless asked, never argue.
- "needs_owner": business, sponsorship, collaboration, personal questions about the creator, legal or medical topics.
- "skip": spam, abuse, bots, self-promotion, or nothing to answer.
Return JSON: {{"action": "reply|needs_owner|skip", "reply": "...", "why": "few words"}}"""
    r = Brain(config.load(), "writer", log=lambda *_: None).ask_json(prompt, SYSTEM, schemas.INBOX_REPLY)
    act = r.get("action") if r.get("action") in ("reply", "needs_owner", "skip") else "needs_owner"
    return {"status": {"reply": "drafted", "needs_owner": "needs you", "skip": "skipped"}[act],
            "draft": (r.get("reply") or "").strip()[:500] if act == "reply" else "", "why": r.get("why", "")}


def fetch(log=print, max_new: int = 50) -> int:
    from engines import yt_analytics
    yt, _ = yt_analytics.services()
    me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    d = load()
    seen = {i["comment_id"] for i in d["items"]}
    new, tok = [], None
    for _ in range(5):
        r = yt.commentThreads().list(part="snippet", allThreadsRelatedToChannelId=me, maxResults=50, order="time",
                                     textFormat="plainText", pageToken=tok).execute()
        for th in r.get("items", []):
            top = th["snippet"]["topLevelComment"]
            sn = top["snippet"]
            if top["id"] in seen or sn.get("authorChannelId", {}).get("value") == me:
                continue
            if th["snippet"].get("totalReplyCount", 0):
                continue                                          # already answered (by you or someone)
            new.append({"comment_id": top["id"], "video_id": sn.get("videoId"), "author": sn.get("authorDisplayName"),
                        "text": sn.get("textOriginal") or sn.get("textDisplay"), "published": sn.get("publishedAt"),
                        "likes": sn.get("likeCount", 0)})
        tok = r.get("nextPageToken")
        if not tok or len(new) >= max_new:
            break
    titles = {}
    ids = list({n["video_id"] for n in new if n["video_id"]})
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute().get("items", []):
            titles[v["id"]] = v["snippet"]["title"]
    for n in new[:max_new]:
        n["video_title"] = titles.get(n["video_id"], "")
        try:
            n.update(draft(n))
        except Exception as e:                                    # noqa: BLE001 - keep the comment, draft later
            n.update(status="needs you", draft="", why=f"draft failed: {str(e)[:80]}")
        d["items"].append(n)
    d["since"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save(d)
    log(f"inbox: {len(new)} new comment(s)")
    return len(new)


def set_status(comment_id: str, status: str, text: str | None = None) -> dict:
    d = load()
    for it in d["items"]:
        if it["comment_id"] == comment_id:
            if status not in ("approved", "skipped", "drafted", "needs you"):
                raise ValueError("bad status")
            if text is not None:
                it["draft"] = text.strip()[:500]
            it["status"] = status
            save(d)
            return it
    raise ValueError("no such comment")


def send(log=print) -> int:
    """Posts only replies the owner approved; each becomes 'sent' with the reply id."""
    d = load()
    todo = [i for i in d["items"] if i["status"] == "approved" and i.get("draft")]
    if not todo:
        return 0
    from engines import yt_analytics
    yt, _ = yt_analytics.services()
    n = 0
    for it in todo:
        try:
            r = yt.comments().insert(part="snippet", body={"snippet": {"parentId": it["comment_id"],
                                                                         "textOriginal": it["draft"]}}).execute()
            it.update(status="sent", reply_id=r.get("id"), sent_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
            n += 1
        except Exception as e:                                    # noqa: BLE001
            it.update(status="approved", error=str(e)[:200])
            log(f"inbox: reply to {it['author']} failed: {str(e)[:120]}")
    save(d)
    log(f"inbox: {n} repl{'y' if n == 1 else 'ies'} posted")
    return n
