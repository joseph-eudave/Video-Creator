# Step card: word timeline and word cues

**Goal:** a sound effect or a visual change lands on the word it is about, not on the start of the line.

**Input:** script segments with `on_word` cues; after voicing, the paced takes and `timing.json`.
**Output:** `build/<lang>/words.json` (every script word with its time in the video) and cue times.

Tools: MCP `words`, or `vc words <lesson> [--lang en] [--no-asr]`; cues are checked by `vc check` and at QA.

## Steps (in order)

1. **Write the cue.** In a segment, put `"on_word": "<word>"` on the sound effect or the visual beat:
   `"sfx": {"tag": "pop", "on_word": "helium"}`. Use it for the one word the moment is about, at most two
   per segment. Add `"nth": 2` for the second time the word is said.
2. **Check before voicing.** `vc check <topic>`: every cue word must be in that segment's narration
   (accents and case don't matter; several words like "low pass" are fine).
3. **Build.** The build voices the lesson, hears the words (faster-whisper), writes `words.json`, and
   places each cue 0.03 s before its word.
4. **Check after.** `vc words <lesson>` lists every cue with its time and where the time came from:
   `asr` (heard), `between` (placed between heard words), `estimate` (no speech model, line length only).
5. **Fix.** "word not heard" → the voice said something else (check the take), or rewrite the line.

## Rules
- Never move a cue by hand-editing times in the build folder; change the script.
- Without faster-whisper, cues still work with estimated times; the error check is skipped for those lines.
