# 05 — Editing, compositing, delivery and social specs

**Run date:** 2026-12-06 (the brief itself is v1.0, dated 2026-12-05) · **Topic:** 05 of 09 · **Owns:** EDIT (primary), DELIVER, CAPTIONS — and MIX only as the loudness *measurement* at the end of the chain (03 and 07 own the master)
**Contract:** follows `research/00-brief.md` v1.0 — slots §3, tier vocabulary §4, entry shape §5, confidence labels §6, commercial-use test §7. Nothing here redefines those words.

**Lookup budget:** 8 live fetches, all on licence / price / current version. Six returned usable text; two returned nothing useful (kdenlive.org answered with a redirect stub containing no page text, GitHub served navigation chrome with no README), so the facts those two would have settled are counted UNVERIFIED in §14 rather than guessed at.

---

## 1. What this stage has to do

| Job | Input | Output | The property that decides the tool |
|---|---|---|---|
| **Assemble** | `visuals/*.mov`, capture MKVs, `voice/wav/*`, `music/bed.wav`, `markers.json` | `edit/timeline.otio` + `rough.mp4` | a timeline a *program* can write, not a project a human must click |
| **Caption** | `script.json`, `voice/manifest.json`, `mix/master.wav` | `captions/*.srt`, `*.vtt`, `*.ass` + a burn decision | text that matches the audio within a frame, on every platform |
| **Deliver** | master + captions + thumbnail + metadata | one MP4 per platform, sidecars, upload manifest | repeatable encode settings, and a loudness number you can prove |

The test applied to every row below is the one that matters at 2 a.m.: **can it emit the same file twice from a config, with an exit code, and no mouse?** A tool that renders beautifully but needs a human to press Export is a design tool; one that renders headlessly but cannot be told *what* to render is a library. `licence_weights` is `n/a` for all twelve entries — no model weights are involved in editing, encoding or captioning, so code, asset and plugin licences are the three that decide — `licence_plugin` is `n/a` for most of the twelve, and licensed separately for Resolve (third-party OFX) and Premiere (per-effects-plugin). And because the video shows software being driven, **captions must survive being burned at 1080×1920 over a busy UI** and **vertical reframes must be deterministic**: a 16:9 screen capture cropped by a face-tracker will one day crop the menu item the episode is about.

---

## 2. The twelve entries

One record per tool, split across two tables for width — Table 1a carries identity and licence, Table 1b platform, tier and the reason each row exists. Sources are in §14. Resolve's VRAM figures are Blackmagic's published floor, not a measurement made here.

### Table 1a — identity, licence, price, version

| # | Name + version | Release / maintained | Slot | `licence_code` | `licence_asset` | `price_today` | Confidence |
|---|---|---|---|---|---|---|---|
| 1 | **DaVinci Resolve 21** (free) | 2026, rolling; `yes` | EDIT, DELIVER, CAPTIONS, MIX | `proprietary: Blackmagic EULA`, free tier | output is yours; bundled templates/fonts separately licensed | **free** | VERIFIED (version, free/Studio split, Studio price — Blackmagic page) |
| 2 | **DaVinci Resolve Studio 21** | 2026, rolling; `yes` | EDIT, DELIVER, CAPTIONS | `proprietary: Blackmagic EULA` | output is yours | **US$295 one-time** (no discount shown today) | VERIFIED |
| 3 | **Premiere Pro 26.x** | not checked [U6] | EDIT (interchange target only) | `proprietary: Adobe CC EULA`, seat-bound | output yours; bundled assets separate | included in owned CC seat | PROBABLE |
| 4 | **Media Encoder 26.x** | not checked [U6] | DELIVER (watch-folder only) | `proprietary: Adobe CC EULA` | output yours | included in owned CC seat | PROBABLE |
| 5 | **Kdenlive** (KDE Gear) | not confirmed [U3] | EDIT (free fallback) | `GPL-2.0-or-later` | output yours | free | PROBABLE |
| 6 | **Shotcut** | not confirmed [U3] | EDIT (free fallback) | `GPL-3.0` | output yours | free | PROBABLE |
| 7 | **FFmpeg 9.1 "Gauss"** | 2026-11-20; `yes` (9.0.3 on 2026-11-28, 8.1.4 on 2026-11-30) | DELIVER, EDIT (assembly), CAPTIONS, FX | `LGPL-2.1-or-later` core; GPL only if built `--enable-gpl` | output yours | free | VERIFIED (ffmpeg.org) |
| 8 | **OpenTimelineIO 0.18.1** | 2025-11-09; **`at-risk: no release in 12 months`** | EDIT (interchange spine) | `Apache-2.0` | n/a (no media) | free | VERIFIED (PyPI) |
| 9 | **MoviePy 2.2.1** | 2025-05-21; **`at-risk: no release in 12 months`** | EDIT (composition logic) | `MIT` | output yours | free | VERIFIED (PyPI) |
| 10 | **auto-editor 29.3.1** | 2025-11-04; `at-risk: no release in 12 months` | EDIT (first pass, NLE export) | `Unlicense` (public domain) | output yours | free | VERIFIED (PyPI) |
| 11 | **LosslessCut** | not confirmed [U5] | EDIT (operator triage) | `GPL-3.0` | output yours | free | PROBABLE |
| 12 | **VapourSynth** (`vspipe`) | not confirmed [U4] | EDIT, FX (frame server) | `LGPL-2.1` | output yours | free | PROBABLE |

### Table 1b — platform, tier, automation boundary

| # | Platform | `min_vram_gb` | `tiers` | `t0_fallback` | Why it is here — entry point, human residue, watchout |
|---|---|---|---|---|---|
| 1 | Win 10/11 x64, macOS 12+, Linux | 2; 4 for 4K [U1] | T0,T1,T2,T3, CPX marginal | `fits` | The `resolve` Python module over a running GUI (§4). **Human residue:** authoring the look. **Watchout:** free is capped at UHD 4K/60 and lacks the Neural Engine [U1][U2] — a vertical that needs subject tracking is a Studio job. |
| 2 | same | 2–4, plus ~2–4 for Neural Engine work [U1] | T0,T1,T2,T3 | `fits` | Same module plus the Studio methods (`CreateSubtitlesFromAudio`, magic mask, Smart Reframe). **Watchout:** seat-bound activation on the render box — the licence is a key, not a file you can copy to a second machine. |
| 3 | Win x64, macOS | 0 (CPU) / 2 GPU | T0,T1,T2,T3, CPX | `fits` | `pymiere` (Python ↔ ExtendScript bridge), CEP/UXP panels, `app.encoder.encodeSequence()` into AME. **Human residue:** everything — `.prproj` is gzipped XML with an undocumented schema and there is **no headless renderer**. **Watchout:** keep it out of the unattended path. |
| 4 | Win x64, macOS | 0 | T0,T1,T2,T3 | `fits` | Watch folders (hot folder + saved preset), `app.encoder` from Premiere. **Human residue:** the app must be running and signed in; no documented CLI. **Watchout:** its failure mode is a dialog, not an exit code. |
| 5 | Win, macOS, Linux | 0 (CPU; GPU for preview) | T0,T1,T2,T3, **CPX** | `fits` | No scripting object model — the real surface is **MLT**: `melt project.mlt -consumer avformat:out.mp4`. **Human residue:** building the project; GUI-only MLT filters. **Watchout:** `.kdenlive` XML is stable enough to template and too weak to be the spine. |
| 6 | Win, macOS, Linux | 0 | T0,T1,T2,T3, **CPX** | `fits` | Same MLT route (`.mlt` + `melt`); no API. **Watchout:** fewer filters than Kdenlive and thin audio routing. |
| 7 | Win, macOS, Linux | 0 (NVENC/QSV/AMF optional) | T0,T1,T2,T3, **CPX** | `fits` | CLI, with `-filter_complex_script` for graphs too long for a command line. **Human residue:** none — this is the deterministic floor. **Watchout:** licensing is build-dependent; pin one build per machine. |
| 8 | any (Python >3.9) | 0 | all | `fits` | `otio.adapters.read_from_file` / `write_to_file`; pure data. **Watchout:** 13 months without a release, and every stage depends on it — vendor the wheel. |
| 9 | any (Python ≥3.9) | 0 | all | `fits` | `VideoFileClip(...).subclipped(a,b)`, `CompositeVideoClip([...])`, `.write_videofile(...)`. **Watchout:** its own README says it is "slower than using ffmpeg directly due to heavier data import/export operations" — composition only, never the encoder. |
| 10 | any (Python ≥3.9) | 0 | all | `fits` | `auto-editor in.mp4 --edit audio:-19dB --margin 0.2s`; `--export resolve` / `premiere` / `kdenlive` / `shotcut` / `final-cut-pro` / `clip-sequence`. **Watchout:** it knows loudness, not your `markers.json` — feed it per-segment clips. |
| 11 | Win, macOS, Linux | 0 | all | `fits` | GUI only, by design: mark in/out, stream-copy export. **Human residue:** the human. **Watchout:** a review tool for capture triage, not a stage. |
| 12 | Win, Linux, macOS | 0 | all | `fits` | `vspipe -c y4m script.vpy - \| x264 ...`; Python per-frame API. **Watchout:** video only — mux the audio back with a known offset. |

---

## 3. Resolve free versus Studio — what is actually gated

Blackmagic's own sentence: Studio "includes everything in the free version plus the DaVinci AI Neural Engine, dozens of additional Resolve FX, temporal and AI spatial noise reduction, text based editing, magic mask, film grain, optical blur and more. It also supports 10-bit video up to 120 frames per second and resolutions beyond 4K." Price on the same page: "Buy Online Now $295". The Neural Engine paragraph names what it powers: "facial recognition, object detection, smart reframing, speed warp retiming, super scale, auto color and color matching". Composing the two statements — the page never says it in one line — **Smart Reframe is Studio-only**, as are magic mask, super scale and speed warp. That composition is an inference from two verified paragraphs, so it is labelled PROBABLE.

| Capability | Free | Studio | Why it matters here |
|---|---|---|---|
| Render queue, all codecs, Deliver page | yes | yes | the pipeline only needs this |
| ResolveFX, Fusion page, Fairlight | yes (FX subset) | + dozens of FX | free is enough for assembly |
| **DaVinci Neural Engine** (Smart Reframe, magic mask, super scale, speed warp, IntelliSearch in 21) | **no** | yes | vertical reframes, object isolation |
| 10-bit, >60 fps, >UHD 4K | no — capped at UHD 4K/60 [U1] | yes | 120 fps vertical is Studio |
| Temporal/spatial AI noise reduction | no | yes | screen capture rarely needs it |
| Scripting API | **UNVERIFIED [U2]** | yes | the whole EDIT automation question |

[U2] is the load-bearing unknown in this file. Blackmagic's feature page lists the Neural Engine, FX and format limits as the Studio deltas and does **not** list the scripting API in either column; the community position is that the `resolve` module loads in the free build with a reduced method set. I could not settle it on a Blackmagic page within the lookup budget, so the recommendation buys Studio rather than betting a render night on it. **US$295 once, against a pipeline whose whole EDIT stage is one Python module, is not a close call.**

---

## 4. The `resolve` module and render-queue automation

Three environment variables, one import, then an object graph. Paths are the Windows defaults:

```bat
set RESOLVE_SCRIPT_API=%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting
set RESOLVE_SCRIPT_LIB=C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll
set PYTHONPATH=%RESOLVE_SCRIPT_API%\Modules;%PYTHONPATH%
```

```python
import DaVinciResolveScript as dvr          # ships in ...\Developer\Scripting\Modules
resolve = dvr.scriptapp("Resolve")          # attaches to a RUNNING Resolve, never starts one
pm  = resolve.GetProjectManager()
prj = pm.GetCurrentProject() or pm.LoadProject("episode")
```

The API is instrument-shaped, not file-shaped: `MediaPool.ImportMedia([...])`, `CreateTimelineFromClips(name, clips)`, `Timeline.AppendToTimeline([{...}])` with `StartFrame`/`EndFrame`, `Timeline.AddTrack("video")`, `Timeline.Export(path, resolve.EXPORT_OTIO)` [U12]. Clip properties and Fusion title insertion (`InsertFusionTitleIntoTimeline`) are the same shape: set a property, read it back, assert.

Render-queue automation is four calls and a poll:

```python
prj.SetRenderSettings({"SelectAllFrames": True, "TargetDir": out_dir,
    "CustomName": "yt_2160", "ExportVideo": True, "ExportAudio": True,
    "FormatWidth": 3840, "FormatHeight": 2160, "FrameRate": "24"})
job = prj.AddRenderJob()
prj.StartRendering(job)
while prj.IsRenderingInProgress():
    time.sleep(2)
assert prj.GetRenderJobStatus(job)["JobStatus"] == "Complete"
```

`LoadRenderPreset("YouTube 2160p")` beats hand-setting every key, because a preset is a named object the operator can fix once in the GUI.

**The boundary, stated plainly:** `scriptapp()` attaches to an already-running application — Resolve is not a headless renderer, and a `-nogui` mode is reported but documented on no page read this run [U11]. The scheduler therefore starts `Resolve.exe`, waits for the module to answer, runs the script, and treats a timeout as a failed job. Resolve renders cannot be parallelised the way FFmpeg jobs can.

---

## 5. Fusion page, DCTL, Smart Reframe, subtitle tracks

**Fusion page** is the Fusion engine inside Resolve, comps stored in the project (`.drp`) and reachable via `resolve.Fusion().GetCurrentComp()`, then Fusion's own tool API (`comp:AddTool("TextPlus")`). It is the right home for a title that must be *composited* rather than overlaid — and it inherits 01's 8 GB problem: a heavy node graph is a swap-fest.

**DCTL** is the one part of Resolve's look that is *text*: a C-like per-pixel kernel compiled for the active GPU API, checked into git, reviewable in a diff. That property, not its speed, is why it belongs here — a `.drp` is a binary blob no agent can review, while a `.dctl` is a function with an input and an output. Use it for the fixed house colour maths that must be identical on every machine; keep the creative grade in the GUI. Whether the free build exposes every DCTL host is unconfirmed [U9]; on Studio it is in the manual.

**Smart Reframe** is Studio-only (§3) and is a *Neural Engine* feature, i.e. an inspector action with a subject track, not a documented call. Do not build the 3–5 verticals on it: build them on a per-shot crop rectangle from `markers.json` plus a fixed FFmpeg crop, and reserve Smart Reframe for the two or three hero shots where the subject genuinely moves.

**Subtitle tracks** exist, and `Timeline.CreateSubtitlesFromAudio()` is an AI method, i.e. Studio. The deterministic route this pipeline takes is: `captions/*.srt` is the master of record, ASS is the styled render input, and **FFmpeg burns it** — a Resolve subtitle track is for the human polish pass, not for the agent.

---

## 6. The owned Adobe side: Premiere, Media Encoder, and where they stop

The summary from which everything follows: **Premiere has no headless renderer.**

| Path | What an agent can do | Where it stops |
|---|---|---|
| **ExtendScript** (`app.project`, `app.encoder.encodeSequence`) | build a sequence, import XML/AAF, queue an encode to AME, save the project | running Premiere, signed-in seat, ES3 dialect, no exit code |
| **UXP** | modern JS, sandboxed, better panels | Premiere's UXP DOM coverage is still partial; the complete object model is ExtendScript [U6] |
| **`pymiere`** (Python ↔ ExtendScript bridge) | drive the above synchronously from Python, with return values | third-party bridge that must chase every release; fails closed when Adobe renames something |
| **AME watch folders** | drop a file in a folder, get an encode from a saved preset | AME must be open and signed in; no CLI; failure is a dialog |
| **`aerender`** (After Effects) | full unattended render of an existing `.aep` | owned by 01 — see `research/01-motion.md` |

`auto-editor --export premiere` writes the FCP7-style XML Premiere imports cleanly, and that is Premiere's real job here: a **hand-fix target** for the 10% of cuts a human wants to nudge, with AME as the "encode this one properly" button. Either one in the unattended path buys a render that dies at 3 a.m. behind a modal dialog.

---

## 7. Free fallbacks that are actually reachable

| Tool | Engine / project format | Automation surface | Use it when |
|---|---|---|---|
| **Kdenlive** | MLT; `.kdenlive` = XML | `melt project.mlt -consumer avformat:out.mp4` | CPX machines, or a Linux render box with no Resolve seat |
| **Shotcut** | MLT; `.mlt` = XML | `melt` again | same, fewer filters, simpler project file |
| **Blender VSE** | `bpy` `scene.sequence_editor` | `blender -b x.blend -a`; strips built in Python | procedural assembly where strips come from the script that made the visuals — record owned by `research/01-motion.md` |
| **Natron** | OFX node graph | `NatronRenderer` CLI + Python | a comp that must run with no Resolve licence — record owned by `research/01-motion.md` |

The pattern worth noticing: **Kdenlive and Shotcut are front-ends to MLT, and MLT is what renders.** Neither has a scripting API worth the name; both have an XML project and a CLI renderer behind it. That makes them legitimate CPX fallbacks and illegitimate spines — you would be templating a schema its own maintainers treat as internal.

---

## 8. FFmpeg as the deterministic backbone

FFmpeg is the only component here guaranteed to produce the same bytes twice from the same input and arguments, and the only one whose "project file" is a command line you can diff. 9.1 "Gauss" (2026-11-20) is current; the machine's build was 8.1.1 when 01 measured it, and everything below is valid on 7.x and later.

**Filter graphs.** Past about six inputs `-filter_complex` becomes an unquotable Windows nightmare — write the graph to a file and use `-filter_complex_script graph.txt`. Every graph below is written that way in the pipeline.

```bash
# lower third with alpha between 3 s and 8 s, bed ducked under the voice
ffmpeg -i base.mp4 -i lower.mov -i bed.wav -filter_complex \
 "[0:v][1:v]overlay=enable='between(t,3,8)':format=auto[v]; \
  [2:a]volume=0.18[bed];[0:a][bed]amix=inputs=2:duration=first[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -crf 18 -c:a aac -b:a 384k out.mp4
```

**Loudness, two passes** — measurement then correction, because single-pass `loudnorm` is a dynamic normaliser and audibly pumps on narration:

```bash
ffmpeg -i mix/master.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2> ln.json
ffmpeg -i mix/master.wav -af "loudnorm=I=-14:TP=-1:LRA=11:measured_I=-18.2:measured_TP=-1.8:measured_LRA=7.1:measured_thresh=-28.9:offset=0.2:linear=true" -ar 48000 -c:a pcm_s24le out.wav
```

**Subtitles.** `-vf "subtitles=en.ass:fontsdir=fonts"` (libass) burns styling, positioning and margins SRT cannot express; `ass=` is the older spelling of the same filter. ASS is a render input, never a platform artefact.

**drawtext and visualisers.** `drawtext` needs an explicit `fontfile` on Windows and escaping for `:` and `'` — prefer `textfile=` over `text=` so the string never touches shell quoting. `showspectrum`/`showwaves` draw the visualiser from the master itself, so picture cannot drift from sound: `[0:a]showspectrum=s=1920x1080:mode=combined:color=intensity:scale=cbrt[v]`, which replaces a whole category of After Effects work for music episodes.

**vidstab** is two passes and a side file: `vidstabdetect=shakiness=8:result=trf.txt` then `vidstabtransform=input=trf.txt:smoothing=30:zoom=2`. Camera plates only — on screen capture it warps UI text.

**minterpolate** (`fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1`) is the filter to use almost never: very slow, and it invents artefacts on text and hard edges, which is most of this channel's footage.

**Alpha out.** ProRes 4444: `-c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -vendor apl0`. VP9: `-c:v libvpx-vp9 -pix_fmt yuva420p -crf 28 -b:v 0 -auto-alt-ref 0` — drop `-auto-alt-ref 0` and the alpha plane is discarded. VP9 alpha is a WebM feature; MP4 silently drops it.

### 8.1 The encoder ladder

| Encoder | Licence | Runs on | Wins at | Loses at |
|---|---|---|---|---|
| `libx264` | `GPL-2.0` | CPU, all tiers | 1080p delivery, maximum compatibility; CRF 18–20 is visually lossless for screen content | 4K long-form speed |
| `libx265` | `GPL-2.0-or-later` **or** commercial from MulticoreWare | CPU | 4K masters at half the bitrate of H.264 | speed; old-phone compatibility |
| `libsvtav1` | `BSD-3-Clause` (AOMedia) | CPU, 8+ cores | 4K YouTube uploads, best bits-per-quality available free | slow; preset 6 is the practical knee |
| `h264_nvenc` / `hevc_nvenc` | NVIDIA Video Codec SDK, `proprietary`, redistributable in FFmpeg builds | RTX 3070 (Ampere, 7th-gen: H.264 + HEVC only) | proxies, dailies, overnight batch where 2× speed beats 10% bitrate | quality per bit versus x264 slow; no AV1 on Ampere [U8] |
| `av1_nvenc` | same SDK | Ada (RTX 40) and Blackwell (RTX 5090) only | T2/T3 AV1 at GPU speed | absent on T0/T1 cards — a real ladder rung, not a preference [U8] |
| `hevc_qsv` / `av1_qsv` | Intel oneVPL, `proprietary` | Intel iGPU / Arc | the CPX path when the CPU has Quick Sync | quality and driver fragility |
| `h264_amf` / `hevc_amf` | AMD AMF, `proprietary` | Radeon | nothing this pipeline needs | quality behind NVENC at equal bitrate |
| `prores_ks` | `LGPL-2.1` (in FFmpeg) | CPU | the master and every alpha hand-off | size — 4K 4444 is ~1 GB/min |
| `libvpx-vp9` | `BSD-3-Clause` | CPU | alpha WebM for the overlay path | speed |

Consequence for the ladder: **deliver with x264 at 1080p and SVT-AV1 at 4K on CPU; use NVENC for proxies and vertical cutdowns where turnaround beats 8% bitrate.** The RTX 3070 cannot encode AV1 at all, so AV1 delivery is CPU-only at T0/T1 and becomes a GPU path only at T2/T3.

---

## 9. The Python layer: MoviePy, auto-editor, LosslessCut, VapourSynth

**MoviePy 2.2.1** is the composition-logic layer, and 2.x renamed the 1.x API that every pre-2025 tutorial uses — worth pinning for that reason alone. From the PyPI README: `VideoFileClip("in.mp4").subclipped(10, 20).with_volume_scaled(0.8)`, `TextClip(font="Arial.ttf", text="...", font_size=70, color="white").with_duration(10).with_position("center")`, `CompositeVideoClip([clip, txt_clip])`, then `.write_videofile("result.mp4")`. Use it where the *decision* is per-frame or per-segment — text that changes on every beat, a crop that follows `features.json` — and hand the encode to FFmpeg.

**auto-editor 29.3.1** is the first pass, and its most valuable feature is not the cut but `--export resolve|premiere|kdenlive|shotcut|final-cut-pro|clip-sequence`: the cheapest way to turn a 40-minute capture into an NLE timeline with the dead air already gone. It cuts on loudness (`--edit audio:-19dB`) or motion (`--edit motion:threshold=0.02`) with `--margin 0.2s` of padding so cuts do not clip consonants. It does not read `markers.json`, so run it per segment.

**LosslessCut** is the operator's tool: stream-copy cuts at keyframes, no re-encode, no quality loss. Right way to triage a bad capture before it reaches the pipeline, wrong thing to automate — there is no API, and the GUI is the feature.

**VapourSynth** is the frame server of last resort: a Python graph evaluated per frame, piped as Y4M into x264 (`vspipe -c y4m g.vpy - | x264 --demuxer y4m ...`). It wins where FFmpeg's filters run out — per-frame conditional logic, a custom mask, a frame-accurate repair — and shares FFmpeg's weakness: no audio.

---

## 10. OpenTimelineIO as the interchange spine

OTIO is not a media container and not a renderer. It is the cut list: `Track` → `Clip` with `source_range`, plus `markers`, `metadata` and `effects` as inert data. `edit/timeline.otio` is the master of record for EDIT, and every renderer is fed by converting at the edge.

```python
import opentimelineio as otio
tl = otio.adapters.read_from_file("edit/timeline.otio")
for clip in tl.find_clips():
    print(clip.name, clip.range_in_parent().start_time.to_seconds())
otio.adapters.write_to_file(tl, "edit/timeline.fcpxml", adapter_name="fcpx_xml")
```

**What each NLE can actually import** — the weakest part of the whole interchange story, and the table that decides the architecture:

| Target | Native OTIO? | Practical path | Survives | Dies |
|---|---|---|---|---|
| **Resolve 21** | yes — import, and `Timeline.Export(..., EXPORT_OTIO)` back out [U12] | direct | cuts, tracks, transforms, markers, names | effects, grades, Fusion comps, transitions |
| **Premiere Pro** | no | `auto-editor --export premiere` (FCP7 XML) or AAF; OTIO's `fcpx_xml` writes **FCPX** XML, which Premiere does **not** read [U12] | cuts, tracks, basic speed/duration | effects, nesting, titles |
| **After Effects** | no | fed by rendered comps, not timelines | — | everything timeline-shaped |
| **Kdenlive / Shotcut** | no | `auto-editor --export kdenlive` / `shotcut`, or MLT XML | cuts, tracks | filters, effects |
| **Blender VSE** | no | build strips in `bpy` from the OTIO data | cuts, transforms | audio routing |

The conclusion is architectural: **OTIO is the spine for data, not the universal import format.** A `timeline.otio` plus a per-target adapter at the edge beats any fantasy of one file every NLE opens. And because 0.18.1 has had no release in over a year, vendor the wheel and pin it — an upstream breaking change would take the whole EDIT stage with it.

---

## 11. The delivery matrix

YouTube's numbers are its own published recommendations, read this run: MP4 with the moov atom at the front ("Fast Start") and no edit lists; H.264 High, progressive, 4:2:0, 2 consecutive B-frames, closed GOP of half the frame rate, CABAC, variable bitrate; AAC-LC 48 kHz (stereo 384 kbps); BT.709 for SDR; 35–45 Mbps at 2160p 24/25/30 versus 8 Mbps at 1080p.

| Platform | Picture | fps | Codec / bitrate | Duration cap | Thumbnail | Chapters |
|---|---|---|---|---|---|---|
| **YouTube long** | 3840×2160 or 1920×1080, 16:9 | match source: 24/25/30/48/50/60 | H.264 High 4:2:0 8-bit; 35–45 Mbps @4K30, 8 Mbps @1080p30, 12 Mbps @1080p60 | 5–20 min target | 1280×720 PNG/JPG, <2 MB | description timestamps, first at `0:00` [U7] |
| **YouTube Shorts** | 1080×1920, 9:16 | 30 or 60 | H.264 High, 10–12 Mbps | 3 min [U7] | frame grab | none |
| **TikTok** | 1080×1920, 9:16 | 30 or 60 | H.264 High, 8–12 Mbps | 10 min upload [U7] | 1080×1920 cover | none |
| **Instagram Reels** | 1080×1920, 9:16 | 30 | H.264 High, 8–10 Mbps | 3 min [U7] | cover frame | none |
| **LinkedIn** | 1080×1350 (4:5) or 1920×1080 | 30 | H.264 High, 8–10 Mbps | 10 min [U7] | custom image | none |
| **X** | 1920×1080 or 1080×1080 | 30 | H.264 High, 5–8 Mbps | 2:20 free tier [U7] | frame grab | none |

| Platform | Captions delivered | Burn or sidecar | 9:16 safe area | Loudness target |
|---|---|---|---|---|
| **YouTube long** | SRT (master) + VTT | sidecar; burn only as a stylistic variant | n/a (16:9) | −14 LUFS integrated, −1 dBTP, LRA ≤ 9 |
| **YouTube Shorts** | SRT | **burn** — most views are muted-first | text inside top 10% / bottom 20% | −14 LUFS |
| **TikTok** | ASS → burned | **burn**; SRT upload is not reliably available [U7] | ≈130 px top, ≈480 px bottom for UI | −14 LUFS |
| **Instagram Reels** | ASS → burned | **burn**; no sidecar upload in the standard flow [U7] | bottom ~20% covered by chrome | −14 LUFS |
| **LinkedIn** | SRT | sidecar, SRT accepted | bottom ~15% | −14 LUFS |
| **X** | SRT | sidecar | bottom ~10% | −14 LUFS |

Three rules make this operational. First, **one master, six encodes**: the master is ProRes 4444 or a high-bitrate native-resolution H.264, and every row is a derived file named in the upload manifest. Second, **−14 LUFS is a ceiling, not a target to beat** — platforms normalise down, so a hotter master only loses dynamic range, and −1 dBTP leaves room for AAC overshoot. Third, **burn decisions are per platform, not per video**: one `captions/en.ass` feeds the verticals, one SRT feeds YouTube and LinkedIn. Vertical framing is where the episode gets lost: a 16:9 screen capture cropped by a tracker will eventually crop the thing being taught. The deterministic version is a per-shot rectangle in `markers.json` (`crop_x`, `crop_y`, `crop_w`, `crop_h`), applied by `crop=` with a 1.15× punch-in for legibility. Reserve Smart Reframe for shots a human watches.

---

## 12. Archive and publish automation

The archive is the cheap half: `archive/manifest.json` carrying a SHA-256 per artefact, the tool version that made it, and the licence verdict per asset, written by the runner that produced the file. Everything else can be re-rendered; the manifest is what proves which licence applied to which frame. Publishing is the expensive half, and the constraint is quota, not code. YouTube Data API v3 `videos.insert` is a resumable upload, `captions.insert` adds the sidecar, `thumbnails.set` the image, and the daily quota is 10,000 units against roughly 1,600 per upload — **five or six uploads a day, not sixty** [U10]. Two traps: an OAuth client left in "Testing" mode expires its refresh token every seven days, and the `youtube.upload` scope is restricted — fine for one owned channel, a verification problem for anything distributed. Treat upload as a queued, retried, rate-limited job with a local `uploaded.json`, never the last line of the render script.

TikTok, Reels and LinkedIn have no public upload API with the same guarantees; those stay manual, which is why the manifest carries the platform file name and caption text — so the human step is drag, drop, paste. **The publish gate:** no upload runs unless every asset's `licence_verdict` in `provenance.json` is `pass`. Fail closed; a missing verdict is a fail.

---

## 13. Alternatives considered and rejected

| Rejected | Why |
|---|---|
| **Resolve's built-in YouTube/Vimeo/X presets** | one file per platform with no per-platform bitrate, caption or safe-area control; the ladder belongs in FFmpeg |
| **Premiere as the render engine** | no headless renderer; every automation path ends behind a modal dialog |
| **Blender VSE as the primary editor** | excellent for procedural strips, thin on multitrack audio and captions — `research/01-motion.md` |
| **Natron as the primary compositor** | no timeline, no audio, no delivery — record owned by `research/01-motion.md` |
| **Kdenlive/Shotcut as the spine** | templating an XML schema the maintainers treat as internal |
| **MoviePy for encoding** | its own docs concede it is slower than FFmpeg; compose there, encode in FFmpeg |

---

## 14. Unverified (12 claims)

1. **[U1]** Resolve's minimum VRAM (2 GB, 4 GB for 4K) and the exact free-build format ceiling — Blackmagic's config page was not opened; the free/Studio split itself is verified.
2. **[U2]** Whether the free build exposes the `resolve` module with a usable method set. Not stated either way on Blackmagic's page; community reports say yes. The file's most load-bearing unknown.
3. **[U3]** Current Kdenlive and Shotcut versions — kdenlive.org returned a redirect stub with no text.
4. **[U4]** VapourSynth's current release and exact SPDX id.
5. **[U5]** LosslessCut's current version and licence (believed GPL-3.0).
6. **[U6]** Premiere Pro / Media Encoder version numbers, and how much of the Premiere DOM UXP now covers.
7. **[U7]** Every non-YouTube platform figure: duration caps, bitrates, caption-upload support and safe-area margins for Shorts, TikTok, Reels, LinkedIn and X. None of those pages were opened.
8. **[U8]** NVENC generation per card — specifically no AV1 encoder on Ampere, AV1 on Ada/Blackwell. Not checked against NVIDIA's matrix.
9. **[U9]** DCTL availability and host set in the free build.
10. **[U10]** YouTube Data API quota cost per upload (~1,600 units) and the seven-day testing-mode token expiry.
11. **[U11]** Resolve's `-nogui` headless mode for scripted automation.
12. **[U12]** Resolve's `EXPORT_OTIO` type, and that OTIO's `fcpx_xml` output is not readable by Premiere.

Verified live this run, and therefore not counted: Resolve 21 exists, Studio's feature delta and its US$295 price (blackmagicdesign.com, 2026-12-06); FFmpeg 9.1 "Gauss" on 2026-11-20 with 9.0.3 and 8.1.4 point releases (ffmpeg.org, 2026-12-06); YouTube's container, codec, GOP, chroma, 48 kHz audio and full SDR bitrate ladder (support.google.com, 2026-12-06); OTIO 0.18.1 on 2025-11-09, Apache-2.0, Python >3.9 (pypi.org, 2026-12-06); MoviePy 2.2.1 on 2025-05-21, MIT, method names quoted in §9 (pypi.org, 2026-12-06); auto-editor 29.3.1 on 2025-11-04, Unlicense, `--export` target list (pypi.org, 2026-12-06).

---

## 15. Verdict

**Install first, in this order:** DaVinci Resolve **Studio 21** (US$295 one-time, bought rather than bet against [U2]) as the EDIT/DELIVER seat; **FFmpeg 9.1** as encoder, loudness meter and caption burner; **OpenTimelineIO 0.18.1** vendored into the repo as the timeline spine; **MoviePy 2.2.1** for composition logic only; **auto-editor 29.3.1** for the first-pass silence cut and its `--export resolve`. Premiere and Media Encoder stay for hand-fixes and nothing else. On CPX, Resolve degrades to a Kdenlive/`melt` render with FFmpeg doing the delivery encodes, and the pipeline survives because every stage above is a CLI or a Python module.

**What I would drop:** Premiere and Media Encoder from the automated path entirely — the only two components here whose failure mode is a dialog box rather than an exit code, and the pipeline is worth more without them.

**Biggest risk:** not the licence, the **staleness of the spine**. OTIO (13 months), MoviePy (19) and auto-editor (13) have all gone a year without a release, and OTIO is the one dependency every other stage reads. Pin, vendor, and keep a `timeline.json` fallback that is nothing but segments and in/out points — a 40-line reader you own will outlive any of them. Second risk, stated plainly: the whole EDIT stage rests on one unverified sentence, that the `resolve` module works in the free build [U2]; buying Studio at the start makes the question moot, which is why the recommendation does.

Unverified: 12 claims — Resolve VRAM floor and free-format ceiling [U1]; free-build scripting [U2]; Kdenlive/Shotcut versions [U3]; VapourSynth version and licence [U4]; LosslessCut version and licence [U5]; Premiere/AME versions and UXP coverage [U6]; all non-YouTube platform specs [U7]; NVENC generation per card [U8]; DCTL in the free build [U9]; YouTube API quota [U10]; Resolve `-nogui` [U11]; Resolve OTIO export and the Premiere XML path [U12].
