"""Claude plan limit in a job's log: tell whether a job stopped on it, and when the limit resets.

The GUI queue uses this to pause instead of failing every following job: the stopped job is queued again
first and the worker waits until the reset time the Claude CLI printed ("You've hit your 5-hour limit ·
resets 2:50am (America/Mexico_City)"), plus a small margin. Pure functions; no network, no Claude.
"""
from __future__ import annotations

import datetime as dt
import re

HIT_RE = re.compile(r"claude usage limit|hit your [\w\- ]{0,30}limit|usage limit reached", re.I)
RESET_RE = re.compile(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?(?:\s*\(([A-Za-z_]+/[A-Za-z_]+)\))?", re.I)
MARGIN_S = 180          # start a few minutes after the reset
DEFAULT_WAIT_S = 1800   # no reset time printed: look again in 30 minutes
MAX_WAIT_S = 6 * 3600


def hit(text: str) -> bool:
    """True when the text says the Claude plan's usage limit stopped the work."""
    return bool(HIT_RE.search(text or ""))


def resume_at(text: str, now: float) -> float:
    """Epoch seconds when the queue may start again: the next reset time named in the text (in its time zone
    when one is given and known, else this PC's), plus MARGIN_S; DEFAULT_WAIT_S from now when none is named."""
    m = None
    for m in RESET_RE.finditer(text or ""):
        pass                                             # the last reset time in the log is the newest
    if not m:
        return now + DEFAULT_WAIT_S
    hour, minute, ampm, zone = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower(), m.group(4)
    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return now + DEFAULT_WAIT_S
    tz = None
    if zone:
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(zone)
        except Exception:                                # noqa: BLE001 - no tz database: this PC's clock
            tz = None
    here = dt.datetime.fromtimestamp(now, tz) if tz else dt.datetime.fromtimestamp(now)
    at = here.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if at.timestamp() <= now:
        if now - at.timestamp() < 3600:                  # it just reset (the log is a little old): go soon
            return now + MARGIN_S
        at += dt.timedelta(days=1)
    return min(at.timestamp() + MARGIN_S, now + MAX_WAIT_S)
