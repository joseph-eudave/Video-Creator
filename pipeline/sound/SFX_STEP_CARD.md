# Step card: sound effects for a lesson

**Goal:** a lesson whose sound effects fit the moment and never repeat the same file.

**Input:** a lesson folder with `script.<lang>.json` and a built `build/<lang>/timing.json`.
**Output:** `build/<lang>/sfx.json`, every path different, every non-built-in sound with a `.licence.json`.

Tools: `vc build <topic> --stage sfx`, `vc sfx <tag>`, `vc library find <tag>`. Guide: `SFX_GUIDE.md`.

## Steps (in order)

1. **Check the generator.** Run `vc sfx whoosh --takes 2`. The last line must say `"ok": true`.
   If it says `python not found` or `gated`, stop and tell the owner (setup is his: terms and token).
   The build still works without it (library and built-in sounds), but sounds are plainer.
2. **Pick cues in the script.** Add `"sfx"` only where a sound helps the viewer: a reveal (`impact`),
   a build-up (`rise` with `"at": "end"`), a small step (`pop`, `click`), a right answer (`chime`).
   At most one cue per segment. Leave the transitions to `audio.sfx.transitions`.
3. **Build the stage.** `vc build <topic> --stage sfx --lang <lang>`.
4. **Read the log line.** `sfx: N (...), M different files`. N must equal M.
5. **Listen.** Play 4 to 6 of the files in `sfx.json` (one per tag at least). Each must be clean,
   short, with no voice or music, and no click or distortion.
6. **Fix a bad sound.** Change or add a prompt with `vc sfx <tag> --prompt "..."` until it sounds right,
   then ask the owner to put the prompt in the config. Delete the bad take and its `.licence.json`, rebuild.
7. **Check the licence.** `vc build <topic> --stage licence`. It must pass.

## Rules
- Never write `config/pipeline.json` from code; the owner edits it.
- Never accept terms, log in or type a token for the owner.
- Never delete files in `library/` that you did not make in this task.
- A generated file without its `.licence.json` is not used in a video.
- Do not turn `audio.sfx.variety` off to make a test pass.

## Done when
- `sfx.json` has no repeated path, the licence stage passes, and the sounds you listened to are clean.
