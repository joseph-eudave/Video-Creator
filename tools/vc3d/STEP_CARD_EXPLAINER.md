# Step card: 3D explainer clip from a plan

**Goal:** a short clip that explains something about a real object with its 3D model: it
comes apart, the camera closes in on the parts that matter, labels name them, and parts
move the way they really move (with the sound, or steadily). Works for any object built
with the reference step (`STEP_CARD.md`), and is made so a small local model can do it:
the only thing you write is a small JSON plan, picked from a short menu.

**Input:** an object that passed `verify`, and a brief in plain words
("show why a woofer's cone moves when bass plays").
**Output:** `examples/<object>/plans/<plan>.json` (checked) and
`examples/<object>/out/explain/<plan>/<object>_<plan>.mp4` (+ `sheet.png` from the test).

Tools: MCP `get_explainer_card`, `list_parts`, `plan_prompt`, `plan_template`, `check_plan`,
`render_explainer`; or `python -I run.py parts | plan-menu | plan-prompt | plan-template |
plan-schema | plan-check | explain`.

## Steps (in order)
1. **Parts.** `list_parts(object)`: the exact part names, their labels, which come apart,
   which move with sound in real life, and every choice a plan can make.
2. **Write the plan.** 3 to 5 beats, 8 to 20 seconds. Start from `plan_template(object)`
   or `plan_prompt(object, brief)` (a full prompt with examples). A local model gets the
   plan's JSON Schema (`plan-schema`) as structured output, so it can only pick real part
   names and real choices.
3. **Check.** `check_plan(object, plan_name, plan_json)`. Safe fixes are made for you and
   listed in `changes` (case, synonyms like "zoom" -> "close", "coil" -> "voice_coil",
   "2s" -> 2). Each item in `problems` says `where`, the `problem` and the `fix`. Fix those
   and check again until `ok` is true. Read every `warnings` line: it means a part may be
   moving in a way the real object does not.
4. **Test render.** `render_explainer(object, plan_name, test=True)` -> 6 frames and
   `sheet.png`. Look: titles readable, each label on its part, nothing important cut off,
   the moving parts visible in the close-up. If not, change the plan (fewer labels, other
   close-up parts, longer beat) and check again.
5. **Render.** `render_explainer(object, plan_name, test=False)` -> the MP4
   (about 3.5 s a frame on CPU: a 15 s clip takes about 20 minutes).

## The plan in one look
```json
{"object": "woofer_6in5", "format": "vertical", "sound": "bass_beat",
 "beats": [
  {"show": "whole", "seconds": 2, "title": "How a woofer makes bass"},
  {"show": "apart", "seconds": 4, "title": "What's inside",
   "labels": {"magnet": "Magnet", "voice_coil": "Voice coil", "cone": "Cone"}},
  {"show": "close", "seconds": 6.5, "parts": ["cone", "dust_cap", "voice_coil", "spider"],
   "title": "The coil pushes the cone",
   "move": {"parts": ["cone", "dust_cap", "voice_coil"], "how": "vibrate", "with": "sound"},
   "glow": ["voice_coil"], "labels": {"cone": "Cone", "voice_coil": "Voice coil"}},
  {"show": "together", "seconds": 2.5, "title": "Back in one piece"}]}
```
- `show`: `whole` | `apart` (all, or only `parts`) | `close` (needs `parts`) | `together`
- `move.how`: `vibrate` | `spin` | `slide`; `move.with`: `sound` | `steady`;
  `move.axis`: `up` | `side` | `front`; `amount` (mm) and `speed` are optional
- `sound`: `drums_and_voice`, `bass_beat`, `tone`, `sweep`, `voice`, `none`, or `file` with
  `sound_file` (Video-Creator's narration or music, so the parts move with the real audio)
- `format`: `vertical` (720x1280), `wide` (1280x720), `square` (1080x1080)

## Rules
- Move only parts that really move that way. Vibrations are shown enlarged and slowed; the
  check adds the on-screen note that says so. Never remove that note.
- Labels name parts; facts and sizes belong to the narration (from `refsheet.md`).
- One idea a beat. A title is at most 40 characters, a label at most 22, at most 5 labels a beat.
- The check is the judge: never render a plan whose check is not `ok`.
