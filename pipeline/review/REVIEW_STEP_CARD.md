# Step card: scored review of a finished video

**Goal:** a video that scores at least 8 out of 10 on every criterion, with no automatic error,
before it goes to the publish queue.

**Input:** a finished `master.mp4` (the build makes the first round by itself after the QA stage).
**Output:** `build/<lang>/review/round-NN/` (pictures, `auto.json`, `TASK.md`) and `review/review.json`
(every round's scores, fix list and what happens next).

Tools: the `vc-review` MCP server (`get_step_card`, `get_guide`, `review_prepare`, `review_task`,
`review_score`, `review_status`), or `vc review prepare <video>` and `vc review score <review dir> <scores.json>`.

## Steps (in order; do not skip one)

1. **Prepare.** If the build did not already make a round, run `review_prepare(video)`.
   You get a contact sheet (24 frames over the whole video), a phone sheet (6 frames at phone-feed size),
   action strips (8 frames 0.1 s apart around the biggest changes and any flicker) and automatic checks.
2. **Read the task.** `review_task(review_dir)` gives the criteria, what an 8 looks like and the answer format.
3. **Look at every picture** listed in the task. Tile times are in the `.json` file next to each picture.
4. **Score.** One whole number from 1 to 10 per criterion: hook, readability, motion, variety, sound_sync,
   accuracy, house_style. Under 8 needs a reason that names the tile or the second.
   Score what you see, not what the script meant. If you cannot see something, say so in the reason.
5. **Record.** `review_score(review_dir, scores_json)`. Read `next`:
   - `done` → the video passes. Stop.
   - `fix ...` → fix the items in `fix_list` (lowest first) and every `auto_errors` item.
     Change the script or scene, rebuild only the stages that the fix touches, then go back to step 1.
   - `stop ...` → three rounds without a pass. Do not start a fourth. Tell the owner what is still wrong.
6. **Fix well.** One cause per fix. A fix list item says what an 8 looks like; aim for that, not for a number.

## Rules
- Never raise a score to make a video pass, and never edit `review.json` by hand.
- Automatic errors (flicker, black, a still first 3 s, cut-off text) block a pass whatever the scores say.
- Fix the cause in the script or scene code, not by cutting the video by hand.
- The review never publishes and never deletes anything.
