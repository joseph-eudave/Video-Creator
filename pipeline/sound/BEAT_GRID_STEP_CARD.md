# Step card: beat grid

**Goal:** sound effects and transition whooshes sit on the music's beat, so the mix feels deliberate.

**Input:** the music bed of the lesson. **Output:** `<music>.beats.json` next to it (beats and downbeats,
cached) and effect times moved by at most 0.12 s.

Tools: MCP `beat_grid`; the build applies it in the Sfx stage.

## Steps
1. Nothing to do by default: `audio.sfx.beat_snap.enabled` is true.
2. After a build, the log says how many effects moved. To look at the grid, call `beat_grid(<music wav>)`.
3. If a moved effect sounds wrong, give it an `on_word` cue (word cues are never moved), or set
   `transitions` to `"beat"` or `"off"`.

## Rules
- An effect never moves more than `window_s` and never before its segment starts.
- Without Beat This! or librosa there is no grid and nothing moves; that is fine.
