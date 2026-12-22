# Our own 3D models, ready to reuse

One folder per object: `<words that name it>/model.glb`, `licence.json` (must say `"commercial_ok": true`) and
`preview.png` when there is one. A scene uses one by its words: `{"kind": "model", "model": "woofer"}` finds
`woofer_6in5` (`made_model` in `pipeline/engines/blender_shot.py`). To add a model, add its folder here; nothing else.

| Folder | What | Made with |
|---|---|---|
| `woofer_6in5` | the speaker in the videos; cone, dust cap and coil move (`"motion": "play"`) | Blender, in code, from the MCM 55-5665 datasheet (`tools/vc3d/examples/woofer_6in5`) |
| `dynamic_microphone` | handheld vocal microphone | Blender, in code (`tools/vc3d/examples/dynamic_mic`) |
| `human_ear` | grey silicone ear, like the one on a binaural microphone: the listener | Ideogram 4.6 picture on this PC, sculpted by `tools/vc3d/relief/picture_to_model.py`; for front views, turned up to about 35 degrees |
