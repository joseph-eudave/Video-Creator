# Topics scheduler guide

The topics scheduler turns "write me some scripts about this topic, this way" into one job in the GUI queue.
Step card: `TOPIC_SCHEDULER_STEP_CARD.md`. Code: `core/topic_schedule.py`, routes in `gui/server.py`
(`/api/topic_catalog`, `/api/topic_batch`, `/api/job_after`), Topics tab in `gui/static/index.html`, MCP tools in
`review/mcp_server.py`.

## What a batch is

One job: `vc new "<topic>" --slug <base>-batch-N --lessons N [--note "<instructions>"] [--from <briefs.md>]
[--lang ..] [--guide ..] [--series ..] [--style ..] [--preset ..] --scripts-only`.

`vc new` plans the topic into N lessons (`brain/writer.plan_topic`), then writes every script
(`writer.write_topic`: rule checks, reviewer fact-check, native Spanish script and its own fact-check). With
`--scripts-only` it stops there and prints `scripts only: N of N lesson(s) written in topics/<slug>`. A lesson
that failed is printed as `FAIL`, and the job ends with code 1 so the queue shows it as failed.

The custom instructions go in as `--note`: the topic's `creator_note`, which the planner sees as OWNER NOTE and
every lesson brief carries as `owner_note`. That is the same place "Your angle" in New topic goes, so the two
behave the same. The limit is 1500 characters (it was 500 for "Your angle"; both are 1500 now).

A topic with briefs (`briefs` in the catalog, e.g. `config/topic-briefs/sinwave-topic-2.md`) is planned from that
file through `--from`, the same path as "From an article": the planner teaches from the text and keeps the
sources it names.

## How it fits the queue

The GUI already had two queues:

| | GUI job queue (`core/jobs.py`) | Overnight queue (`core/batch.py`, `data/queue.json`) |
|---|---|---|
| Runs | any vc command, one at a time, inside the GUI | `vc batch run`: plan + write + build each topic |
| Order | movable, editable, cancellable | first in, first out |
| Survives a closed GUI | yes (carries on first next time) | runs as its own process (OVERNIGHT.bat / Task Scheduler) |
| Claude limit | pauses and re-queues the job | stops the run |
| Start time | **new:** `after` per job | 00:30 daily (SCHEDULE OVERNIGHT.bat) |

The scheduler uses the **GUI job queue** and extends it with one thing, a start time per job (`after` column;
`claim_next` skips a job until its time and takes the next one in line meanwhile). It does not use the overnight
queue: that one always builds videos and has no editing, cancelling or limit pause.

What carries over from the queue, unchanged: Queue & progress shows batches with "waiting #n · starts <time>";
Edit on a waiting batch re-checks it like a new topic and keeps `--scripts-only`; Cancel; Move. The Claude plan
limit re-queues a batch first and the queue waits for the reset. A batch cut off by closing the GUI carries on as
`vc write topics/<slug>` (only the missing scripts; never a build). A plain `vc write` job now carries on the
same way (before, it carried on as `vc resume`, which also builds).

## The list of topics

`topic_schedule.catalog()` reads three places, so the list stays current without a copy to keep in step:

1. `config/topic-catalog.json`: hand-kept topics with defaults (scripts per batch, languages, guide, series,
   briefs, default instructions, where they came from) and the owner's own ("My topics", added in the GUI).
   Pre-filled 2026-12-22 with Sinwave Topic 1 (5 briefs) and Topic 2 (6 briefs), what a sine wave is, Fourier
   and the high-pass filter (the last three were topics whose folders were deleted on 2026-12-21).
2. Every `topics/*/topic.json` on this PC ("Made before"; `test-*`/`bl1-*` under "Tests made before", hidden
   unless "show test topics" is ticked). The entry says which folders already hold the topic.
3. The backlog seeds in `config/series.json`, per pillar and language.

The same topic text appears once (the first of the three wins). A topic that `publish/disclosure.sensitive()`
flags (finance, health, legal, political advice) is listed as "not allowed" and refused, because the planner
refuses it anyway; refusing it at once saves a queue slot.

## Folder names

`<base>-batch-N`, base = the catalog id for hand-kept topics (`sinwave-topic-2-batch-1`), else the topic's slug.
N is the first number with no folder in `topics/` and no waiting job that will make it, so two batches queued
one after the other never share a folder.

## Start times

"HH:MM" means the next time this PC's clock shows it (today, else tomorrow). A date and time from the GUI picker
is taken as local time. Past times run when their turn comes; more than 14 days ahead is refused. "Run when its
turn comes" on a waiting batch clears the time (`/api/job_after`). A job with a start time keeps its place in
line, but the worker runs the jobs behind it until the time comes.

## Troubleshooting

- "topic folder ... is taken": a batch with that folder is already waiting, or the folder exists. Leave the
  folder empty; the next number is picked.
- "no narrator voice yet for xx": make the voice first (`vc narrator --lang xx`), as for New topic.
- The batch waits and nothing runs: the GUI must be open; check Queue & progress for "Queue paused" (Claude
  limit) or a start time.
- A brief's number is wrong in a script: the fact-check reads the briefs as the source. Fix the brief in
  `config/topic-briefs/` and queue the batch again (a new folder); do not edit the source text inside the topic.
