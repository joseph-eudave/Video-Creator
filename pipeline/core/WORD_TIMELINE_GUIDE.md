# Word timeline guide

Why: until now a sound effect or visual started with its segment, so a "pop" for helium could land three
words early. Word-level timing is what makes the reference videos we studied (December 2026) feel tight.

## How it works
1. `core/wordline.py` reads each paced take (`build/<lang>/voice/<segment>.wav`).
2. faster-whisper (already used by QA) gives word times; they are matched to the script's words in order
   (difflib), so a misheard word does not shift the rest.
3. Script words it did not hear are placed between their neighbours; with no speech model, all words are
   spread by length over the take (`estimate`).
4. Times are moved to video time with `timing.json` and written to `words.json`. The file is remade only when
   a take or the timing changed.

## Where cues are used
- Sound effects: `core/build.py` Sfx stage (`_word_time`), before beat snapping. A word cue is never moved
  to a beat.
- Visual beats: the visuals stage can read the same times (`wordline.find`).
- The script writer's prompt carries `CUE_DOC`, so models know the format.

## Install
faster-whisper is optional. Without it everything runs with estimated times. On Firebat it is already in the
QA environment; nothing new to install.

## Troubleshooting
- All `estimate`: faster-whisper is not importable from the pipeline's Python.
- Cue a little late: the 0.03 s lead is in `core/build.py`; raise it only if every cue is late.
- Spanish accents: matching ignores accents and case.
