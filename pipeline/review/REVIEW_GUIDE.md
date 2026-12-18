# Review guide: look at the video the way a viewer will

Why: a script can pass every rule and the video can still be dull, hard to read on a phone or flickery.
The stacks we studied (December 2026: Depth Diorama, PDoomVideo, Charlie Hills' motion-graphics-skills,
earshot) all do the same thing: render, look at pictures of the result, score it, fix the worst parts,
repeat until it is good. This is our version. It uses FFmpeg only, so it runs on any PC, and any reviewer
can do the scoring: Joseph, Claude, or a local vision model in LM Studio (Bionic).

## What runs when

| When | What | Where |
|---|---|---|
| After the QA stage of every build (`review.prepare_after_qa`) | sheets, strips, automatic checks, TASK.md | `build/<lang>/review/round-01/` |
| `vc review prepare <video>` | the same for any video, as the next round | `<video folder>/review/round-NN/` |
| `vc review score <review dir> <scores.json>` | records a round, makes the fix list | `<review dir>/review.json` |

## The pictures

- **contact.png**: 24 frames spread over the whole video, 6 across. Tile 1 is 0.2 s in (the hook).
  Read it as a comic: does each tile show something new? Do neighbours differ? `contact.json` gives each tile's time.
- **phone.png**: 6 frames 240 px wide, about the size of a vertical video in a phone feed.
  If a word is hard to read here, it is too small, too thin or too low in contrast.
- **strip-NN.png**: 8 frames 0.1 s apart around the biggest changes (FFmpeg scene score) and around every flicker.
  Shows jumps, a frame of the wrong colour, text popping in before its line, a cut too early.

## Automatic checks (auto.json)

| Check | Severity | Meaning | Usual fix |
|---|---|---|---|
| flicker | error | a frame much brighter or darker than both neighbours | a stray frame between scenes, or a strobing effect; look at its strip |
| black | error | black picture for 0.6 s or more | a scene failed to render or a cut is misplaced |
| hook | error | nothing changes in the first 3 s | open on the key picture already moving |
| still | warning | nothing changes for more than 6 s | add a change every 2-4 s (label, highlight, next step) |
| layout | error | text cut off or overlapping (from logs/visuals.log) | shorter text, move the label |

Settings: `config/pipeline.json` → `review` (`max_still_s`, `hook_s`, `flicker_jump`, `contact_frames`, `strips`,
`pass_score`, `max_rounds`).

## The criteria

| Criterion | An 8 looks like |
|---|---|
| hook | the first tile already shows the subject and something is changing; no title card, no empty screen |
| readability | every label readable on the phone sheet; nothing touches an edge or hides under captions |
| motion | each move eases in and out and means something; no flicker; nothing pops in for no reason |
| variety | neighbouring tiles differ; no two stretches look the same; no still stretch over 6 s |
| sound_sync | every cue within 0.1 s of its word (words.json) or beat; no effect hiding a word |
| accuracy | the fact list check passes; every on-screen number matches the narration |
| house_style | no banned look (visuals/HOUSE_RULES.md); one display font, one accent colour |

The rubric lives in `pipeline/review/rubric.py` (`CRITERIA`). Change it there, not in prompts.

## Score card format

```json
{"hook": {"score": 6, "why": "tile 1 is the title on a plain background until 1.8 s"},
 "readability": {"score": 9, "why": ""}, "motion": {"score": 8, "why": ""}, "variety": {"score": 7,
 "why": "tiles 9-14 are the same bar chart"}, "sound_sync": {"score": 8, "why": ""},
 "accuracy": {"score": 9, "why": ""}, "house_style": {"score": 9, "why": ""}}
```

## Using a local model (Bionic / LM Studio) as the reviewer

1. Give it `TASK.md` and the pictures (a vision model such as Qwen3-VL or Gemma 3 in LM Studio).
2. Ask for the JSON only. Save it as `scores.json` and run `vc review score`.
3. If its scores look too kind next to Claude's on the same video, trust the stricter reviewer and note the
   model in `--reviewer` so the parity evals can compare.

## Optional: listening check with earshot

earshot (MIT, CPU, uses CLAP and AST models, about 1.1 GB) can describe what the mix sounds like and when.
It is not installed by this change. If Joseph wants it, install it in its own venv on Firebat and add its
summary to the `sound_sync` reason. Licence check of the model weights first (CLAP Apache-2.0, AST BSD-3 at the
time of writing; re-check before use).

## Troubleshooting
- "no frames could be read": the video is broken or the path is wrong; play it first.
- Strips around 0.0 s only: the video has no big changes at all, which is itself a variety problem.
- A flicker on a hard cut between two very different scenes can be a false alarm when the cut lasts one
  frame; look at the strip, and if the cut is meant, score motion normally and say so in the reason.
