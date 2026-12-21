# Step card: export a finished video

**Goal:** every final video you make is in `output/<topic>/`, listed in `output/<topic>/READY.md`.

**Input:** a video you rendered (a build, an Editor tab change, `vc compile`, `vc shorts`, or a script you ran).
**Output:** the file in `output/<topic>/` and a row for it in `READY.md`.

Tools: `vc output`. Code: `pipeline/core/outbox.py` (`place`, `place_file`). Guide: `OUTPUT_GUIDE.md`.

## Steps (in order)

1. **Made it with `vc build`, the Editor tab, `vc edit`, `vc compile` or `vc shorts`?** It is already in
   `output/<topic>/`. Look at the line that starts with `output:` in the log. Go to step 4.
2. **Made it with your own script or a one-off command?** Run:
   `vc output topics\<topic> --file <your-video.mp4> --lesson <lesson-id> --lang <xx>`
   (no lesson: leave out `--lesson` and `--lang`; the file keeps its name).
   It is a test? Add `--test`. A 16:9 copy? Add `--name <lesson>-<xx>-h.mp4`.
3. **Not sure?** Run `vc output topics\<topic>`. It copies every delivered video of the topic again.
4. **Check.** Open `output/<topic>/READY.md`. Your video has a row.
   - Checks says `passed`: ready for the owner to watch.
   - Checks says `do not upload yet: ...`: tell the owner the reason.
   - Checks says `TEST render, not for upload`: a test topic or `--test`. Fine for tests.
   - QA says `look closely (flagged)`: tell the owner.
5. **Hand over.** Give the owner the path in `output/<topic>/`, not the path in `topics/<topic>/out/`.

## Rules
- Never write a final video only to `topics/<topic>/out/`. It must also be in `output/<topic>/`.
- Never copy files into `output/` by hand (Explorer, `cp`, `Copy-Item`): use `vc output`, so `READY.md` is right.
- 720p review copies for phones (`out/phone/`) are not final videos; they stay where they are.
- Never schedule or post anything. The owner watches first.
