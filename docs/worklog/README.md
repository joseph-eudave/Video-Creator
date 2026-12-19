# Worklog

Shared notebook for every agent (Claude Code, Codex, Cursor, Gemini CLI, a local model) and for Joseph (the owner).
Read it before you start work in this repo, and update it before you end a session. It is how the next agent,
on either PC or in the cloud, knows what is pending, what is running, what broke and why things are the way they are.

The owner's words (2026-12-19): "Let's keep a folder with md documents where we write all the pending work, new
features, the scheduled tasks, the bugs and problem solving, the process and thought process we are working so
other agents can understand and keep up with the pending work. Leave a note so they also do the same."

## Files

| File | What goes in it |
|---|---|
| `PENDING.md` | Work not finished: what is running, what waits on the owner, what waits on a merge or a decision. |
| `FEATURES.md` | Features: built (with branch/PR and merge state), in progress, and planned. |
| `SCHEDULED.md` | Recurring scheduled tasks (weekly scans, lesson plans) and timed jobs (overnight runs, post slots). |
| `BUGS.md` | Bugs and problems: symptom, cause, fix, where the fix lives. Keep solved ones; they are the memory. |
| `PROCESS.md` | How we work and why: decisions, the reasons behind them, what was tried and rejected. |

`HANDOFF.md` (repo root) stays the detailed per-session log and `plan/roadmap-v3.md` the plan of record. The
worklog is the short, current index over them: one entry per item, with a pointer to the detail.

## Entry format

Every entry has a date, a status and an owner. Newest entries at the top of their section.

```
### Short title
- Date: 2026-12-19 (opened) / 2026-12-20 (last update)
- Status: open | in progress | blocked | waiting on owner | waiting on review | done | dropped
- Owner: Joseph | Claude (Claude Code) | <agent name> | unassigned
- Detail: what, where (paths, branch, PR), what is needed next.
```

Statuses mean:
- `waiting on owner`: only Joseph can do it (sign-ins, keys, spending, a decision, a listen/watch check).
- `waiting on review`: code is on a branch or PR; the owner merges, agents never merge to main.
- `done` / `dropped`: keep the entry, add the date and one line on the outcome. Move it to the bottom of the
  file's "Done" section after about two weeks instead of deleting it.

## How to update (every agent, every session)

1. At the start: read this folder. Pick up `PENDING.md` items assigned to you or unassigned.
2. During the work: add a `BUGS.md` entry when you find and fix a problem (symptom, cause, fix, test).
   Add a `PROCESS.md` entry when a decision is made, with the reason and the options that were rejected.
3. At the end: update the status and date of every entry you touched; add new pending items with an owner;
   move finished items to Done. Update `HANDOFF.md` too (skill `.claude/skills/update-handoff`).
4. Write plain prose, no secrets (no tokens, keys, passwords or personal data). Dates as YYYY-MM-DD.
5. Commit the worklog with the work it describes, on the same branch.
