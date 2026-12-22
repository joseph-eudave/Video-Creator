---
name: make-animated-video
description: Make a finished animated lesson video (animation, voice, music, sound effects, subtitles) with this pipeline, from a topic to a reviewed package. Use for any request to create, improve or fix an animated video, whichever agent or model is driving (Claude, Codex, a local LM Studio/Bionic model) and whichever tools it needs (Manim beats, a custom Manim scene, EffectCraft, Blender, ComfyUI).
---

# Make an animated video

This repo already is the video factory. Drive it; don't rebuild it. Every stage (voice, music, sound
effects, animation, mix, subtitles, packaging) exists and is cached. Your job is to give it a good script
with good pictures, add custom animation only where the built-in pictures fall short, and check the result
before the owner sees it.

Read first: `CLAUDE.md` (rules), `config/scripting-guidelines.md` (voice and tone), `references/craft.md`
(what makes an animated explainer good, with sources), `references/tools.md` (EffectCraft, Blender, ComfyUI,
FilmCraft recipes that were tested on this PC).

## Ground rules

- Commands run from the repo root on Windows. `vc` is `vc.bat` (PowerShell: `.\vc.bat ...`).
- Never publish, post or schedule, never install software or models, and never spend money without the
  owner's yes. Building and rendering locally is fine.
- Open source first, and every new model, font, sound or tool needs a licence that allows a monetised
  channel (`licence-check` skill). Record what you used in the lesson's licences.
- Never overwrite what the owner edited by hand (approved scripts, FilmCraft projects, `package.json`).
  Keep a copy aside first.
- The pipeline's own brain (`pipeline/brain/`) gets no tools. Don't give it any. You, the agent, may use tools.

## 0. See what this PC can do

```
.\vc.bat health
```

It lists ffmpeg, GPU, voice (Drama 3), Manim, LaTeX, the brain backends (Claude CLI, cloud API, LM Studio,
Ollama), ACE-Step music, ComfyUI and faster-whisper, with a fix for each missing one. Also check the
optional tools in `references/tools.md` (EffectCraft, Blender). Plan around what is there; ask the owner
before anything needs installing.

## 1. Pick the route

| Situation | Route |
|---|---|
| Normal lesson, any brain (also a small local model) | **A. Beat DSL**: `vc new`, the brain writes beats, the pipeline animates them |
| A picture no beat covers, a few lines of Manim do it | **A + `manim` beat** (last resort inside the DSL, checked by `visuals/freeform.py`) |
| A bespoke animation (morphing, many objects, a custom diagram), and you can write and test Python | **B. Custom scene**: the lesson's own `scene.py` |
| Kinetic titles, lower thirds, logo stings, 3D text, effects | **C. EffectCraft** render (see tools.md) |
| Motion or depth Manim can't do: a spinning coin, parallax layers, a path drawing itself, objects in 3D | **A + `scene` beat** (Blender 2d / 2.5d / 3d from a JSON spec; skill `blender-animation`, try it with `vc blender`) |
| A one-off 3D shot the scene vocabulary can't describe | **C. Blender** headless render (see tools.md and the `blender-animation` skill) |
| A painted still: background, thumbnail, illustration | **C. ComfyUI** (`vc thumbs`, or its API) |

Default to A. Go to B or C only when the result would be clearly better, not because it is more impressive.
Small local models (8-14B) should stay on route A: they follow the beat schema reliably but write poor free
Manim code.

## 2. Route A: topic to video with the beat DSL

```
.\vc.bat new "what a compressor does" --lessons 1 --preset short --lang en es --review-script
```

- `--preset` is short / hook / micro / long (`formats.gui_duration_presets`); `--profile` picks platforms
  (shorts, reels, tiktok, youtube_mid, youtube_long). `--review-script` stops before the voice so the owner
  (or you) can read the script first.
- It plans, writes the English script, runs the rule checks (`visuals/beats.py`, `brain/facts.py`), a
  fact-check review, then writes the Spanish script natively, and builds.
- Beat types and their fields: `DSL_DOC` in `pipeline/visuals/beats.py`. The brain's reply schema only
  allows those types. Broken beats are repaired (`beats.repair`): renamed aliases first, and as a last resort
  a short statement marked `repaired_from`. A `repaired_from` beat is a warning: read it and fix it by hand.
- Edit the script (`topics/<slug>/lessons/<id>/script.<lang>.json`) or approve it in the GUI
  (`python pipeline\gui\server.py`, Details > Script), then `.\vc.bat build topics\<slug> --lang en`.

**What a good script looks like** (details and sources in craft.md):
- The first segment shows the key idea at once, and the hook is one sentence of at most 3 seconds.
- The picture changes about every 3-6 seconds. At 2.7 words per second that is one segment per 8-16 spoken
  words. The validator enforces it (`max_segment_words` in `config/scripting-guidelines.md`: 16 in English,
  20 in Spanish; segments with an audio demo are exempt). A 20-second segment with one beat is a slide: split it.
- Each beat teaches: a diagram of the flow, a plot of the curve, a number landing, a before/after compare.
  A `statement` is for the one line the viewer must remember, not for every segment.
- On-screen text labels; it never repeats the narration (the subtitles already do).
- Audio lessons: give the segment a `demo` recipe and a live visualizer (`scope`, `spectrum`...) so the
  viewer hears and sees the effect.
- Sound effects: at most one per segment, two or three per video, on a reveal or a number landing.

## 3. Route B: a custom Manim scene

For one lesson, put `scene.py` next to the scripts and point `plan.json` at it:

```json
{"id": "fourier-30s", "visuals": {"engine": "manim", "file": "scene.py", "class": "Fourier", "orientation": "vertical"}}
```

Copy the contract from `.claude/skills/make-animated-video/scene-example.py`: read `VC_LANG`, `VC_SCRIPT` and
`VC_TIMING` from the environment, and give each segment exactly its `fit_s` seconds, so the picture follows
the voice after the pace and timing stages. Render with `tools\.venv` (Manim 0.22.1). While working:

```
$env:VC_LANG="en"; tools\.venv\Scripts\python.exe -m manim -ql topics\<slug>\lessons\<id>\scene.py <Class>
```

then `.\vc.bat build topics\<slug> --lang en --stage visuals --force` and the stages after it catch up on the
next build. Manim craft (pacing, opacity layering, transforms over replacements, safe margins) is in craft.md.
Lessons with their own scene stay vertical (no automatic 16:9 copy).

## 4. Route C: external renders

EffectCraft, Blender and ComfyUI renders are made by their own command lines (tools.md). The `scene`, `object`
and `title` beats already render Blender and EffectCraft clips and lay them over the lesson automatically
(visuals stage, `visuals/overlays.py`); use them first. For anything else there is no automatic slot. Use one of these:
- **Stills** (a ComfyUI picture, an EffectCraft or Blender frame): load them in a custom `scene.py` with
  `ImageMobject` and animate them there (pan, zoom, fade, labels on top).
- **Clips** (a title animation, a 3D shot): render with alpha (ProRes 4444 or PNG sequence), then place them in
  the lesson's FilmCraft project (`build/<lang>/edit/*.fcproj`) above the picture track with `filmcraft-cli`,
  and export from FilmCraft (`engines.editor.filmcraft.export_with_filmcraft`). Tell the owner the clip
  lives only in that project: a later rebuild of the edit stage sets it aside and makes a new project.
- Record each render's tool, version, licence and source files next to it.

## 5. Voice, music, sound effects, subtitles

All automatic in `vc build`; know the knobs (in `config/pipeline.json`, per-PC overrides in
`config/pipeline.local.json`, never edited from code):
- **Voice**: Drama 3 with the narrator anchor in `library/voices/<lang>/`. One voice per video. Redo a bad line:
  `.\vc.bat retake topics\<slug> --lesson <id> --lang en --line s03`. The pace stage tightens pauses and speeds up
  a slow narrator to 2.7 words per second, never slower.
- **Music**: ACE-Step instrumental bed from a mood caption (`engines.music`), mixed `audio.music_rel_db` (-20 dB)
  under the voice and ducked; master at -14 LUFS, true peak -1.5 dBFS.
- **Sound effects**: library first, then generated, then built-in one-shots (whoosh, rise, click, pop, impact).
- **Subtitles**: burned into the vertical video above the platform's bottom bar, a few words at a time
  (`captions.burned`: one line of 26 characters), changing with the voice; the same splitter
  (`core/captions.py`) makes the `.srt`/`.vtt` in the package (42 characters, 2 lines). The burned ones are
  timed by text length; the files follow the narrator's words when faster-whisper is installed (the health
  check says which).

## 6. Check before you hand it over

1. Read `topics/<slug>/out/report.json` and each stage log in `lessons/<id>/build/<lang>/logs/`. Fix every
   `QA note`: "picture still for N s" (split the segment or add a beat), "beat X failed" (fix the beat),
   narration mismatch, loudness.
2. Look at the video, not only the logs. If you can read images, take one frame every 2 seconds and look at them:

   ```
   ffmpeg -v error -i topics\<slug>\out\<lesson>-<lang>.mp4 -vf "fps=0.5,scale=270:-1,tile=6x3" -frames:v 1 contact.png
   ```

   Check: something new every few seconds, no text cut off or under the subtitles, nothing in the bottom 20 %
   or right edge except subtitles, readable sizes, one consistent palette.
3. Listen to the first 10 seconds and to every demo: voice clear over the music, no clipped words.
4. Fix, rebuild only the stage that changed (`--stage visuals --force`), check again. Three rounds at most,
   then report what is still wrong.
5. Hand over: the video in `output/<slug>/` (the build copies every final video there; a video you rendered
   with your own script or a one-off command goes there with
   `vc output topics\<slug> --file <video.mp4> --lesson <id> --lang <xx>`, add `--test` for a test; step card
   `pipeline/core/OUTPUT_STEP_CARD.md`), its row in `output/<slug>/READY.md`, the package in `out/publish/<lesson>-<lang>/`, what you changed, what the owner should look at
   (`SPOT-CHECK.md`). The owner approves and publishes.

## 7. When the brain is a local model (LM Studio, Bionic)

- GUI Settings > Brain > "Local only: LM Studio, then Ollama" (chain `lmstudio`, `ollama`), with the model's exact id (e.g. `qwen3.5-9b`,
  as `vc health` lists it) in `brain.models.lmstudio`.
- Keep `brain.lmstudio_thinking` false: a thinking model otherwise spends minutes per call.
- The schema is enforced by LM Studio, so beats come back valid; content quality is the weak spot. Read the
  script before building (`--review-script`), and prefer splitting long segments and replacing generic
  statements with diagrams, compares and numbers by hand over more revision rounds.
- Measure prompt changes with `.\vc.bat eval --lang en` before and after.

## When something fails

Use the `debug-render` skill for a failed stage, `add-visual-beat` when a lesson needs a beat type that
doesn't exist yet (that is how a new picture becomes available to every agent and model), and
`update-handoff` at the end of the session.
