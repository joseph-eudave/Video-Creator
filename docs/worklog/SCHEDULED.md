# Scheduled tasks

Format and rules: `README.md`. List every recurring or timed task here, where it is set up, and what it produces.
If you create, change or delete a scheduled task, update this file in the same session.

## Recurring

Both tasks below were set up from the main Claude chat. On 2026-12-19 the Claude desktop app on Firebat listed
no local scheduled tasks, so they are cloud tasks or live in that chat. Check there before creating a duplicate.

### Weekly tech scan
- Date: 2026-12-19 (recorded)
- Status: active
- Owner: Claude (runs it), Joseph (reads the result)
- When: Mondays 11:13 AM (owner's local time)
- What: scan for new open-source tools and models useful to the pipeline (voice, music, SFX, video, 3D, image,
  local LLMs). Sources include ai-search.io and model leaderboards. Apply the rules in `PROCESS.md`: open source
  first, licence check for a monetised channel. Report findings; install nothing without Joseph's yes.

### Weekly Sinwave lesson plan
- Date: 2026-12-19 (recorded)
- Status: active
- Owner: Claude (drafts), Joseph (approves)
- When: Sundays 6 PM (owner's local time)
- What: plan the coming week's Sinwave lessons (topics, briefs, languages, platforms).

## Timed jobs in the repo

### Analytics checkpoints (planned)
- Date: 2026-12-21
- Status: planned (not created; needs Joseph's yes once posting starts and `analytics.enabled` is on)
- Owner: Joseph to approve, Claude to set up
- When: hourly. What: `vc analytics snapshot` records views at hour 6 and 24 of each new post
  (`core/analytics.py`). The weekly lesson plan should then read `data/analytics-plan-hints.json` (hits at 3x
  the channel median) when it picks the next topics.

### Postiz post slots
- Date: 2026-12-07
- Status: not live (Postiz sign-ins pending, see `PENDING.md`)
- Owner: Joseph
- When: 18:30 / 19:15 / 20:00; posts only go out while the PC is on. `plan/postiz-cloudflare-setup.md`.

### Overnight builds
- Date: 2026-12-10
- Status: available, run on demand
- Owner: Joseph
- What: `OVERNIGHT.bat` / `SCHEDULE OVERNIGHT.bat` (Windows Task Scheduler). The GUI queue pauses on the Claude
  plan limit and resumes at the reset time (`core/quota.py`).
