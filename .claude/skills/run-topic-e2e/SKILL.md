---
name: run-topic-e2e
description: Run one topic through the whole pipeline on the Windows PC in draft quality and check every artifact. Only when the owner asks.
disable-model-invocation: true
---

# Run a topic end to end (draft)

This uses the GPU for a long time and calls Claude for the scripts. Run it only when the owner asks.

1. `vc build topics\<slug> --dry-run` and read the plan.
2. `vc build topics\<slug> --lang en` (then `--lang es`).
3. Check each lesson in `topics\<slug>\lessons\<id>\build\<lang>\`:
   - `voice-check.json`: every line's match is 0.85 or more.
   - `qa.json`: `ok` is true; loudness near the target for the format.
   - `ffprobe -v error -show_entries format=duration -of csv=p=0 master.mp4` matches `timing.json`.
   - `licences.json`: nothing denied.
4. Open `output\<slug>\READY.md`: every lesson and language has a row (the build copies each final video to
   `output\<slug>\`). A missing one: `vc output topics\<slug>`. Report rows that say "do not upload yet" or
   "look closely (flagged)". Step card: `pipeline/core/OUTPUT_STEP_CARD.md`.
5. Open `topics\<slug>\out\publish\SPOT-CHECK.md` and list what the owner should watch.
6. Never run `vc publish` or `vc inbox send` without the owner's yes; `vc publish --dry-run` is fine.

Report: per lesson and language, pass or fail, with the first error line from `logs\<stage>.log`.
