# Guide: 3D models built from real references (vc3d)

Why: a lesson that shows a microphone or a speaker should show one with the right
proportions and the right parts. This module makes every size traceable: each number
in the model is a cited fact (datasheet, maker), a width measured on a licensed photo,
a fact derived from others, or an estimate that is listed as one.

## The four files of an object (`examples/<name>/`)
| file | what it is |
|---|---|
| `refsheet.json` | the truth: sources, pictures (with licence), facts, estimates, parts |
| `refsheet.md` | the same, readable; written by `validate` |
| `model.py` | Sand3D program; reads sizes only through `D.fact()` / `D.est()` |
| `out/verify/report.md` | did the model match the facts and the photo? PASS/FAIL |

## Commands (from this folder)
```
python -I run.py new       <name>                 start from the template
python -I run.py validate  examples/<name>        check the sheet
python -I run.py measure-image <png> --height <mm> --z 30 60 90
python -I run.py build     examples/<name>        parts, size, values used
python -I run.py verify    examples/<name>        size checks + photo outline + pictures
python -I run.py render    examples/<name> <view> --label
python -I run.py export    examples/<name>        GLB with explode joints, USDA, exploded GLB
python -I run.py all       examples/<name>        everything above
python -I -m vc3d.mcp_server                      the same, as MCP tools for any agent
```
Every command prints one JSON line last, so scripts and agents can read it.

## The reference sheet in short
- `facts[].kind`: `stated` (needs `source` + `quote`), `measured_from_image` (needs the
  image id + `method`), `derived` (needs `method`).
- `facts[].check`: `extent` (along an axis), `width` (widest), `width_at` (between two
  heights), with `of` = a part, a list of parts, or `*`; `compare` `eq`/`le`/`ge`;
  `tolerance` (default 3 % for stated, 5 % otherwise).
- `images[].use`: `modelling_only` (never shown) or `kept` (only PD / CC0 / CC BY / CC BY-SA).
- `estimates[]`: value + `why`. The report lists every estimate the model used, so a
  script never states one as fact.

## Views in `model.py`
`dir` (camera direction), `ortho`, `fill`, `res`, `frame` [z0, z1], `explode` (0-1),
`cutaway`, `cutaway_keep`, `rotate_deg`, `background`, `floor`, plus
`match_image` (measured photo: outline compared in mm) or `compare_image` (side by side,
matched by eye, with `compare_note`).

## How it fits a video
- Hero, exploded and cutaway stills come out labelled (`out/<view>_labelled.png`).
- The GLB keeps one prismatic `explode_<part>` joint per part, so an animation can pull
  parts out one at a time, or hide and highlight them by part name.
- `LABELS` gives the on-screen name of each part; the refsheet gives the sentence a
  narrator can say ("the magnet is 100 mm across", source: maker datasheet).

## Animated teardown with a part that moves with sound (`teardown`)
`python -I run.py teardown examples/<name> --test` renders 6 spread-out frames and
`out/teardown/sheet.png`; look at it first. Then drop `--test` for the full clip:
`out/teardown/<name>_teardown.mp4` (720x1280, 24 fps, 12 s, sound included; about
3.5 s a frame at 24 samples on 4 CPU cores, so about 17 minutes).

What happens: the model turns slowly; the parts slide apart one after the other from the
top (each part's `EXPLODE` travel); the camera follows them, then closes in on the
`focus` parts; at `--sound-start` (7 s) a test sound plays (three drum hits, then a sung
note) and the `moving` parts move with its loudness. The `glow` parts glow with the
loudness. A sound wave with a playhead and the `note` line sit under the model.

Set it up in `model.py` with a `TEARDOWN` dict: `moving`, `focus`, `glow`, `travel_mm`,
`wiggle_hz`, `pointers` (part -> on-screen name), `titles` (`start`, `teardown`, `sound`),
`note`. Rules:
- Real movement is tiny and fast (a mic diaphragm moves a few micrometres, thousands of
  times a second). The clip enlarges and slows it, so keep a `note` that says so on screen.
- `moving` parts must be ones that really move together (a mic's diaphragm and the voice
  coil glued to it; a speaker's cone, dust cap and coil).
- The inner parts must come from a reference, like every other size. Prefer real photos of
  the object taken apart over drawings: a maker's drawing is not the object. Photos you may
  not show stay `use: modelling_only`. Read ratios on photos taken at an angle along the long
  axis of each tilted circle, and say in the fact's method which pixels you used.

## 3D explainer clips for any explanation (`explain`, plans)
The teardown is now one case of a general tool: a **plan** (small JSON) says what the clip
shows, beat by beat, and `explain` renders it. Any object built here can be used for any
explanation: what's inside, how a part moves, naming parts, what a part does. See
`STEP_CARD_EXPLAINER.md` (the loop) and `kb/explainer-plans.md` (patterns).
```
python -I run.py parts         examples/<name>                 exact part names, labels, what moves
python -I run.py plan-prompt   examples/<name> --brief "..."   prompt + JSON Schema for a local model
python -I run.py plan-check    examples/<name> plan.json       safe fixes + what to fix
python -I run.py explain       examples/<name> plan.json --test  6 frames + sheet.png
python -I run.py explain       examples/<name> plan.json       the MP4
python -I tools/local_plans.py --base-url http://localhost:1234/v1 --model <local model>
```
Made for small models: a short menu of choices, a JSON Schema with the object's part names
fixed (structured output), a checker that fixes case, synonyms, near-miss part names and
numbers written as text, and lists the rest with where and how to fix it, plus warnings when
a plan moves a part that does not really move with sound. Models list those parts in
`MOVES_WITH_SOUND` (or `TEARDOWN["moving"]`). `teardown` still works and makes the same clip
from a `TEARDOWN` setting.

## Examples
- `dynamic_mic`: handheld cardioid dynamic vocal mic (sizes: Shure SM58 spec sheet;
  outline: CC BY 2.5 Commons photo; inner parts: real photos of an SM58 taken apart, plus an opened WWII moving-coil capsule
  for how the coil, dome and magnet sit, modelling only). 13 size checks pass, outline within
  0.71 mm on average. Has a `TEARDOWN` setup.
- `woofer_6in5`: 6.5-inch woofer (frame: Ciare NDI6.50W-8 datasheet; motor and coil:
  MCM 55-5665 datasheet; look: public-domain photo of a 12-inch driver). 8 size checks pass.

See `STEP_CARD.md` for the step-by-step loop and `kb/` for the details.
