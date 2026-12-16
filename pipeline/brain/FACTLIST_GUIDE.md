# Fact list guide

Why: a wrong number is the fastest way to lose trust, and the stacks we studied (December 2026) that make
explainers at scale all keep facts and sources outside the script. Lesson 4 shipped without "helium 927 m/s";
with the gate, a number like that has to come with its source before the video is built.

## What the gate reads

| Field in the script | Checked |
|---|---|
| narration | numbers, years, names of kind `name` |
| on_screen text | the same |
| visual beats (labels, values, captions, axes) | the same |
| `expr`, `terms`, `tex`, `code`, `x`, `colors`, ids, timings | never (they are formulas, layout or settings) |

Not caught: numbers spelled out in words ("three hundred forty-three") and names you did not list as
`kind: name`. Write numbers as digits in scripts so the gate can see them.

Skipped on purpose: small counts 0–10 with no unit ("two waves", "3 steps"). A unit makes them a fact again
("3 dB").

Matching: values match within 1 %. English and Spanish formats both work (1,235.5 and 1.235,5; 1 235).
Units after the number are read (Hz, kHz, dB, LUFS, ms, m/s, %, years/años, USD, MXN and more).

## factlist.json

```json
{"facts": [{"id": "speed-of-sound", "claim": "Sound travels at about 343 m/s in dry air at 20 °C",
  "kind": "number", "value": 343, "unit": "m/s", "also": [20],
  "source": {"title": "Speed of sound", "publisher": "Encyclopaedia Britannica", "url": "https://..."},
  "quote": "exact words from the page", "read_on": "2026-12-16"}]}
```

One fact list per lesson, shared by every language: values are numbers, not text. `lessons/<id>/sources.<lang>.md` is
written from it for the video description and the archive.

## Settings

`config/pipeline.json` → `review.facts_gate`: `warn` (default: problems show in `vc check` and qa.json),
`block` (the writer's check fails and QA marks the video not ok; the file is still kept), `off`.
Turn on `block` once a few lessons have full fact lists.

## For a small local model
Give it the step card and one fact at a time: "Here is the claim and the page text. Copy the sentence that
states it, exactly. If no sentence states it, answer NONE." Never ask it to supply a URL from memory.

## Troubleshooting
- Many "no fact" errors for layout numbers: the field is not in the skip list; add its key to
  `SKIP_KEYS` in `brain/factlist.py` (and a test).
- A year read as a quantity: give it `kind: year`.
- A sourced fact still fails: check the unit and that the value really appears in the quote (formats like
  "343 metres per second" count; "three hundred" does not).
