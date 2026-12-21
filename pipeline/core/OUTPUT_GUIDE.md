# Guide: the output folder

`output/<topic>/` (at the project root, setting `output.folder`) holds every final video of a topic, whatever made
it. The working files stay in `topics/<topic>/out/`; Postiz, the GUI and `vc thumbs` read those. `output/` is the
copy the owner picks up and uploads.

## One shared function

Every writer of a final video goes through `pipeline/core/outbox.py`:

| Writer | How it reaches output/ |
|---|---|
| `vc build` (all stages or `--stage deliver`) | the Deliver stage calls `outbox.export()` as soon as `out/<lesson>-<lang>.mp4` and `-h.mp4` are written |
| end of every `vc build` | `outbox.export_topic()` adds thumbnails, QA flags and the package status |
| Editor tab, `vc edit redo/apply/voice` | they rebuild through `vc build`, so the Deliver stage copies the new video |
| `vc compile` | `outbox.export_long()`: `long-<lang>.mp4` and its chapters |
| `vc shorts` | `outbox.export_shorts()`: `shorts/<clip>.mp4` (only for a video inside a topic) |
| hand-run scripts, one-off and test renders | `vc output <topic> --file <video> [--lesson L --lang xx] [--test]`, or `outbox.place_file()` from Python |
| legacy `projects/fourier-30s/mux.py` | calls `outbox.place_file()` itself |
| anything missed | `vc output [topic]` copies every delivered video again |

Any brain (Claude, LM Studio, Ollama) is the same: the brain writes scripts, the build exports.

## Names

```
<lesson>-<lang>.mp4         vertical video (brand kit on)
<lesson>-<lang>-h.mp4       16:9 copy
<lesson>-<lang>-thumb.png   first thumbnail (else the cover frame, -thumb.jpg)
long-<lang>.mp4             vc compile
shorts/<clip>.mp4           vc shorts
<name>.mp4                  vc output --file without a lesson
READY.md                    one row per video: checks, QA flags, spot-check status, test mark, what made it
ready.json                  the same for code
```

## Nothing is held back

A video is copied even when a check failed. READY.md says why not to upload it yet ("do not upload yet: platform
checks: ...", "no publish package yet", "the build did not finish"). QA flags show as "look closely (flagged)".
A topic named `test-...` or `bl1-...` (setting `output.test_prefixes`), or with `"test": true` in topic.json, or a
file placed with `--test`, is marked "TEST render, not for upload".

## Not final videos

720p phone review copies (`out/phone/`), animatics, review sheets, scene clips (`build/<lang>/clips/`) and masters
in `build/` are working files. They stay where they are.
