# output/

Every final video lands here, one folder per topic, whatever made it. Nothing in here is tracked by git except
this file. The pipeline puts the files here through one function (`pipeline/core/outbox.py`):

```
output/<topic>/<lesson>-<lang>.mp4          vertical video (TikTok, Shorts, Reels)
output/<topic>/<lesson>-<lang>-h.mp4        16:9 copy, when the topic makes one
output/<topic>/<lesson>-<lang>-thumb.png    first thumbnail (the cover frame, -thumb.jpg, until thumbnails are made)
output/<topic>/long-<lang>.mp4              long video from vc compile (+ .chapters.txt)
output/<topic>/shorts/<clip>.mp4            Shorts from vc shorts
output/<topic>/<name>.mp4                   a hand-run or one-off render placed with vc output --file
output/<topic>/READY.md                     every video with its checks, QA flags, spot-check status and test mark
output/<topic>/ready.json                   the same for code: what made each file and when
```

Who puts them here: `vc build` (the deliver stage, at once, and the end of the build for thumbnails and flags),
the Editor tab and `vc edit` (they rebuild through `vc build`), `vc compile`, `vc shorts`, and
`vc output topics\<topic> --file <video.mp4> [--lesson <id> --lang <xx>] [--test]` for anything rendered by hand.
`vc output topics\<topic>` (or `vc output` for every topic) copies all delivered videos again.

Nothing is held back. Upload only rows whose Checks say "passed":
- "do not upload yet: <reason>": a platform length check failed, the build did not finish, or there is no publish
  package yet.
- "look closely (flagged)": QA or the script review flagged it.
- "TEST render, not for upload": a test topic (`test-...`, `bl1-...`, or `"test": true` in topic.json) or a file
  placed with `--test`.

The working files stay in `topics/<topic>/out/`; Postiz and the GUI keep reading them there. Captions, titles and
descriptions are in `topics/<topic>/out/publish/<lesson>-<lang>/`. 720p phone review copies stay in
`topics/<topic>/out/phone/`.

Change the folder or turn the copy off in `config/pipeline.local.json`: `"output": {"folder": "...", "enabled": false}`.
