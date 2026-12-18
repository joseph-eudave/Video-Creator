# External tools: tested recipes

Paths are this studio PC's (Windows). Check a tool exists before planning around it; never install one
without the owner's yes. Keep every working file in the lesson's `build/<lang>/` folder or a scratch folder,
never in the repo root.

## EffectCraft (motion graphics, After Effects-style)

- Installed at `C:\Program Files\EffectCraft\` (`effectcraft-cli.exe`, 0.23.0 checked 2026-12-11).
  Licence MIT OR Apache-2.0; the ArtCraft name and logos are trademarks (don't put them in videos).
- Good for: kinetic titles and text presets, lower thirds, logo stings, shape animation, 3D text and glTF
  models (Advanced 3D), 308 effects, templates (`.ectemplate` + values JSON) for cards re-rendered with new text.
- `effectcraft-cli commands --filter text` lists commands with their parameters; `--json` for machine output;
  `effectcraft-cli mcp` runs it as an MCP server for agents that speak MCP.

Tested recipe (a 2 s vertical title, renders in under a second):

```json
[{"command": "comp.new", "params": {"name": "Title", "width": 1080, "height": 1920, "frameRate": 30,
   "duration": 2, "background": "#0f1117", "open": true}},
 {"command": "layer.newText", "params": {"text": "Bitcoin is a shared ledger", "box": [90, 760, 900, 400],
   "size": 96, "fill": "#ffffff", "justify": "center"}},
 {"command": "layer.applyTextPreset", "params": {"preset": "fadeUpCharacters"}}]
```

```
effectcraft-cli --empty run --commands steps.json --save-as title.ecproj
effectcraft-cli --project title.ecproj render-frame --comp Title --time 1.5 --scale 0.25 --out check.png
effectcraft-cli --project title.ecproj render --comp Title --out title.mov --format prores --channels rgba
```

- Use a paragraph `box` for text: a single line at `position` runs off a 1080-wide frame.
- Text presets: typewriter, fadeUpCharacters, bounceInWords, trackingIn, scramble, blurIn, jitter, dropInLines.
- Check a frame (`render-frame`) before the full render; render with alpha (`prores` + `--channels rgba`, or
  `png`) when the clip goes over other pictures.

## Blender (3D)

- Not installed on the studio PC as of 2026-12-11 (`config/pipeline.json` `engines.visuals.blender.enabled`
  is false). Blender is GPL, and what you render with it is yours to use commercially. To install it, give the owner
  `winget install BlenderFoundation.Blender` and wait for their yes.
- Headless render, arguments run in order (load the .blend first, then set output):

```
blender -b scene.blend --factory-startup --python-exit-code 1 -P make_shot.py -- --out shot_ --frames 1 120
```

  `-b` no window, `--factory-startup` ignores personal preferences, `--python-exit-code 1` fails the run on a
  script error, arguments after `--` reach the script's `sys.argv`. Render a PNG sequence with alpha (RGBA,
  Film > Transparent) and encode with ffmpeg, rather than relying on Blender's built-in FFmpeg output.
- 8 GB GPU: EEVEE at 1080p is fine; keep Cycles samples low; don't render while Drama 3 or ACE-Step run
  (`.zwork/gpu.lock`).
- Use it only for real 3D (a room, a speaker cone, a 3D waveform). Flat diagrams belong in Manim.

## ComfyUI (stills)

- `http://127.0.0.1:8188`; workflows exported with "Export (API)" in `config/comfy/` (see its README.txt).
- `.\vc.bat thumbs --topic <slug>` makes thumbnails. For a lesson background or illustration, call the same
  workflow (`pipeline/engines/comfyui.py`) and use the image as an `ImageMobject` in a custom `scene.py`.
- Check the model's licence before using its images in a monetised video (`licence-check` skill).

## FilmCraft (editor)

- `filmcraft-cli` (`C:\Program Files\ArtCraft\FilmCraft\`), MIT OR Apache-2.0. The edit stage builds
  `build/<lang>/edit/*.fcproj` from `timeline.json`; command ids in `config/filmcraft-commands.json`.
- To lay an external clip over the lesson: `filmcraft-cli --project <p.fcproj> --save exec file.import paths=[...]`,
  then `exec timeline.place item=<id> track=V2 seconds=<start>`, then export
  (`filmcraft-cli --project p.fcproj export out.mp4`). A rebuilt edit stage moves the old project to
  `edit/kept/` instead of deleting it, so hand-placed clips are never lost, but they are not carried over.
- `edit/lesson.otio` opens in Kdenlive 25.04+ for a manual finish.

## ffmpeg

- The first full build on PATH (`vc health` names it). NVENC works on this PC (`h264_nvenc`).
- Contact sheet of a render (one frame every 2 s):
  `ffmpeg -v error -i in.mp4 -vf "fps=0.5,scale=270:-1,tile=6x3" -frames:v 1 contact.png`
- Overlay an alpha clip at 12.5 s: `ffmpeg -i base.mp4 -itsoffset 12.5 -i title.mov -filter_complex
  "[0][1]overlay=eof_action=pass" -c:a copy out.mp4` (for a one-off; the pipeline's own master stays the delivery).
