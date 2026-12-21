# output/

Videos that are ready to upload. Nothing in here is tracked by git except this file.

When a build finishes, every lesson and language that passed its checks is copied here by the pipeline
(`pipeline/core/outbox.py`):

```
output/<topic>/<lesson>-<lang>.mp4          vertical video (TikTok, Shorts, Reels)
output/<topic>/<lesson>-<lang>-h.mp4        16:9 copy, when the topic makes one
output/<topic>/<lesson>-<lang>-thumb.png    first thumbnail (the cover frame, -thumb.jpg, until thumbnails are made)
output/<topic>/READY.md                     list with titles and spot-check status
```

"Passed its checks": every build stage ran without failing, every platform length check is ok, and the publish
package exists. QA flags do not stop the copy; READY.md marks those videos "look closely (flagged)".

The working files stay in `topics/<topic>/out/`; Postiz and the GUI keep reading them there. Captions, titles and
descriptions are in `topics/<topic>/out/publish/<lesson>-<lang>/`.

Copy an existing topic by hand: `vc output topics\<topic>` (or `vc output` for every built topic).
Change the folder or turn the copy off in `config/pipeline.local.json`: `"output": {"folder": "...", "enabled": false}`.
