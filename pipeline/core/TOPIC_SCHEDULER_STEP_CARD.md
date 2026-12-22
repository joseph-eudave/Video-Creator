# Step card: queue a batch of scripts for a topic

**Goal:** a new topic folder `topics/<topic>-batch-N/` with a plan and one checked, fact-checked script per
lesson in every language asked for. Nothing voiced or rendered.

**Input:** a topic (from the list or typed), how many scripts, the languages, and the owner's custom instructions.
**Output:** a job in the GUI queue; when it has run, `topics/<slug>/plan.json` and
`topics/<slug>/lessons/<id>/script.<lang>.json` for every lesson.

Where: GUI tab **Topics**, MCP `vc-review` tools `topic_list`, `topic_batch`, `topic_batches_waiting`, or the
command `vc new "<topic>" --lessons N --note "<instructions>" --lang en es --scripts-only --slug <slug>`.
Code: `pipeline/core/topic_schedule.py`. List: `config/topic-catalog.json`. Guide: `TOPIC_SCHEDULER_GUIDE.md`.

## Steps (in order)

1. **Find the topic.** GUI: type in "Find a topic". MCP: `topic_list(find="decibel")`. Use the topic's `id`.
   - A topic marked "not allowed" (`blocked`) reads as finance, health, legal or political advice. Do not queue it.
     Tell the owner and suggest a wording about how the thing works.
   - Not in the list? Type it (GUI Topic field; MCP `topic="..."`). Keep it if the owner wants it again: GUI
     "Save topic to the list".
2. **Set the batch.**
   - Scripts: 1 to 12 (default: the topic's number; Sinwave Topic 1 has 5 briefs, Topic 2 has 6).
   - Languages: only languages with a narrator voice can be picked.
   - Custom instructions: the owner's words, at most 1500 characters. The topic's default instructions fill the
     box first; whatever is in the box replaces them. A topic with **briefs** plans from its briefs file: keep
     "Plan from this topic's briefs" on unless the owner says otherwise.
   - Start: "when its turn comes", or a time (HH:MM or a date and time, this PC's clock, at most 14 days ahead).
3. **Preview.** GUI "Preview the command" / MCP `topic_batch(..., preview=True)`. Check the folder name, the
   language list, `--scripts-only` and the start time.
4. **Queue it.** GUI "Queue this batch" / MCP `topic_batch(..., preview=False)`. Note the place in the queue.
5. **Check after it ran.** The job log ends with `scripts only: N of N lesson(s) written in topics/<slug>`.
   - `FAIL <lesson>`: run `vc write topics\<slug> --lesson <lesson>` (or queue it in the GUI) to try it again.
   - `note ... script still breaks N rule(s)`: the script is kept and flagged for the owner's spot-check.
   - The Claude limit stopped it: the queue re-queues it by itself after the reset; nothing to do.
6. **Hand over.** Tell the owner the folder and the lesson titles. Building a video is a separate step
   (`vc build topics\<slug>` or the Create tab), only when the owner asks.

## Rules

- A batch never builds. If a command you are about to queue lacks `--scripts-only`, stop.
- One batch = one topic folder. Never write a batch into a folder that already has a plan.
- Never queue a topic marked "not allowed", and never reword a blocked topic yourself to get it through.
- Do not change `config/topic-catalog.json` by hand except to fix a typo; add topics through the GUI or ask the owner.
- Queue only what the owner asked for. Many batches at once fill the Claude plan; ask before queueing more than three.
