# 01 — Motion: motion graphics, procedural animation and code-driven video

**Scope:** the VISUALS seat, plus the FX handoff for moving elements. This file answers one question — what can an agent drive frame-accurately and repeatably to make the moving picture, and where does each tool stop being automatable. Read `research/00-brief.md` for slot names, tier labels and the commercial-use test; they are used here verbatim and not redefined.

**One rule governs every row:** the deliverable of this stage is not a project file, it is a *render* — ProRes 4444 with alpha, a PNG sequence, or VP9 WebM — plus a manifest naming engine, version and seed. A tool that cannot emit that unattended is a design tool, not a pipeline stage.

---

## 1. What this stage has to do

The channel teaches music, audio engineering, video and realtime graphics. That fixes four jobs, and they want different engines:

| Job | Frequency | Shape of the output | What it punishes |
|---|---|---|---|
| **Title cards, lower thirds, chapter stings** | every video, 3–8 per cut | short, alpha, text, brand-exact | anything that cannot re-render the same comp 40 times with new text |
| **Diagrams and explainers** (signal flow, EQ curves, beat grids, node graphs) | every video, 6–20 per cut | vector, precise, slow-moving | tools with no deterministic layout language |
| **Beat-synced backgrounds and transitions** | every music video, some tutorials | full-frame, 2–8 s, loopable | tools that cannot read `features.json` (owned by 02) and quantise to the beat grid |
| **3D / procedural inserts** (waveform in 3D, room acoustics, shader explainers) | 1–3 per video | 5–15 s, alpha or matte | 8 GB VRAM, and render times that exceed a night |

Two hard constraints follow from the brief and shape everything below. First, **the software being taught must be visibly driven** — so this stage's output is often a plate that sits *over* a screen capture, which means alpha is not optional. Second, **every asset ships in a monetised video**, so a non-commercial licence on a motion tool is a hard fail, not a preference. That single test removes three of the most-recommended tools in this category (Cavalry's free tier, Notch Indie, Houdini Apprentice) from the primary path.

`licence_weights` is `n/a` for every entry in this file — no model weights are involved in the motion stage. Code, asset and plugin licences are separated per row.

---

## 2. Table 1 — identity, licence, price, tier

Prices are as read on 2026-12-05. "Owned" means the brief states the user holds it.

| # | Name + version checked | Slot | Code licence | Asset / output licence | Plugin licence | Price today | Platform | min VRAM | Tiers | T0 disposition |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **After Effects 26.3** | VISUALS, FX, EDIT | `proprietary: Adobe CC EULA`, seat-bound subscription | output is yours; bundled templates/fonts separately licensed | per plugin — many "free" AE plugins are personal-use only | included in owned CC seat (US$22.99/mo single-app per brief) | Win x64, macOS | 0 (CPU renderer) | T0,T1,T2,T3,CPX | `fits` |
| 2 | **Blender 5.2.3 LTS** (rel. 2026-10-22) | VISUALS, FX | `GPL-2.0-or-later` source; binaries distributed under GPL-3.0-or-later | **artwork is your sole property, commercial use explicitly granted** | add-ons inherit GPL if distributed | free | Win 11/10/8.1 x64, macOS 13+, Linux glibc 2.28+ | 0 (CPU Cycles); EEVEE wants a GL 4.3 GPU | T0,T1,T2,T3,CPX | `fits` (Cycles CPU; 1080p EEVEE fine, 4K needs care) |
| 3 | **DaVinci Resolve 21 / Fusion 21** | VISUALS, FX, EDIT | `proprietary: Blackmagic EULA`, free tier + Studio | output yours | OpenFX plugins separately licensed | free; Studio US$295 (listed at US$236, −20%, on 2026-12-05) | Win x64, macOS, Linux | 0 (GPU-accelerated, CPU fallback) | T0,T1,T2,T3,CPX | `fits` |
| 4 | **Fusion Studio 21** | VISUALS, FX | `proprietary: Blackmagic EULA` | output yours | OFX separately licensed | US$295 one-time | Win x64, macOS, Linux | 0 | T0,T1,T2,T3 | `fits` |
| 5 | **TouchDesigner 2025.33230** (2026-09-01) | VISUALS, FX, CONTROL | `proprietary: Derivative EULA`, keyed per machine | output yours | n/a | Non-Commercial free (1280×1280 cap); Educational from US$300; **Commercial from US$600**; Pro from US$2200 | Win 10/11, macOS 13+ | 4 (min), 8+ recommended | T0,T1,T2,T3,CPX | `fits` |
| 6 | **Natron 2.5.x** | FX, VISUALS | `GPL-2.0` | output yours | OFX (openfx-io/misc/arena/gmic bundled) | free | Win 8.1/10/11 x64, Linux, macOS Intel | 0 (GL 2.0; software fallback) | T0,T1,T2,T3,CPX | `fits` |
| 7 | **Houdini Indie 21** | FX, VISUALS | `proprietary: SideFX EULA` | output yours; Indie is commercial-use **under US$100k revenue** | n/a | **US$299/yr**; Apprentice free but **non-commercial + watermark** | Win, Linux, macOS | 0 (CPU Karma); XPU wants a GPU | T2,T3 | `impossible` (substitute: Blender Geometry Nodes — see 5.3) |
| 8 | **Cavalry 2.6** | VISUALS | `proprietary: Scene Group EULA` | output yours | n/a | Starter £0 forever (**1080p cap**); Professional **£16/mo billed annually** | Win, macOS | 0 | T0,T1,T2,T3 | `fits` — but see automation note 5.4 |
| 9 | **Manim Community 0.22.1** (rel. 2026-10-27) | VISUALS | `MIT` | output yours | n/a | free | any (Python ≥3.11) | 0 (CPU) | T0,T1,T2,T3,**CPX** | `fits` |
| 10 | **ManimGL (`manimgl`)** | VISUALS | `MIT` | output yours | n/a | free | any (Python ≥3.10; FFmpeg + OpenGL) | 0 | T0,T1,T2,T3,CPX | `fits` |
| 11 | **Motion Canvas 3.11** | VISUALS | `MIT` | output yours | n/a | free | any (Node + Chromium) | 0 | T0,T1,T2,T3,CPX | `fits` |
| 12 | **Remotion 4.x** | VISUALS, DELIVER (render) | `proprietary: Remotion licence` — **free for individuals and companies ≤3 people, unlimited commercial use** | output yours | n/a | free at this scale; Company US$0.01/render, US$100/mo min; Creators US$25/mo/seat; Enterprise from US$500/mo | any (Node + Chromium) | 0 | T0,T1,T2,T3,CPX | `fits` |
| 13 | **Rive** (editor + CLI) | VISUALS | runtimes MIT; editor `proprietary` | output yours but **free tier stamps a Rive splash screen** | n/a | Free US$0; **Cadet US$9/seat/mo** (no splash, 3-seat cap); Voyager US$32; Enterprise US$120 | Win, macOS, web | 0 | T0,T1,T2,T3 | `fits` |
| 14 | **Cables.gl** (standalone) | VISUALS | `MIT` | "anything you make with cables is yours" | n/a | free | Win, macOS, Linux, browser | 0 | T0,T1,T2,T3 | `fits` |
| 15 | **vvvv gamma** | VISUALS, CONTROL | `proprietary: vvvv EULA` (T.R.U.S.T) | output yours | n/a | free for non-commercial/evaluation/teaching; **any commercial use needs a paid per-developer licence** (price not captured) | Win only | 0 | T0,T1,T2,T3 | `fits` |
| 16 | **Notch** | VISUALS, FX | `proprietary: 10bit FX EULA` | output yours | n/a | Indie US$299/yr **hobbyist + non-commercial, resolution-limited export**; **VFX US$120/mo or US$1269/yr** (up to 16K, no revenue limit); RFX US$196/mo | **Windows only** | 0 | T1,T2,T3 | `fits` (simple scenes) |
| 17 | **FFmpeg 8.1.1** (measured on this machine) | VISUALS, FX, DELIVER | `LGPL-2.1-or-later` core; this build is `--enable-gpl --enable-version3` (gyan.dev full) | output yours | n/a | free | Win, macOS, Linux | 0 (CPU; NVENC optional) | T0,T1,T2,T3,**CPX** | `fits` |
| 18 | **OpenTimelineIO** | EDIT | `Apache-2.0` | n/a (no media) | n/a | free | any (Python 3.9–3.15) | 0 | T0,T1,T2,T3,CPX | `fits` |
| 19 | **ISF + ISF standard shaders** | FX | `MIT` (spec, codebase, shaders) | "commercial or noncommercial … completely free of charge" | host must support ISF | free | Win, macOS, Linux | 0 | T0,T1,T2,T3,CPX | `fits` |
| 20 | **glslViewer** | VISUALS, FX | `BSD-3-Clause` | output yours | n/a | free | Win, macOS, Linux | 0 (GL 3.3) | T0,T1,T2,T3,CPX | `fits` |
| 21 | **Three.js / react-three-fiber** | VISUALS | `MIT` | output yours | n/a | free | any (WebGL/WebGPU) | 0 | T0,T1,T2,T3,CPX | `fits` |
| 22 | **lottie-web 5.13.0** (2024-11-18) | VISUALS (interchange) | `MIT` | output yours | AE plugin (Bodymovin) same MIT | free | any | 0 | T0,T1,T2,T3,CPX | `fits` |

**Read this table with three cautions.**

- Resolve's **free** version is capped at "up to 60 fps in resolutions as high as Ultra HD 3840 x 2160" (Blackmagic's own text). That is enough for 4K YouTube and not enough for 120 fps vertical experiments. "Remote scripting API" is listed among Studio's additions; the free/Studio scripting boundary is one of the unverified items below.
- TouchDesigner's **Non-Commercial** tier is "for personal use or learning. Not for paying projects", is capped at 1280×1280, and does **not** list the "Export H.264/H.265 movies in realtime" capability that Educational/Commercial/Pro list. A monetised channel with a TD graph in it needs the US$600 Commercial key before the first frame is recorded.
- Notch **Indie** says "hobbyists and non-commercial use" and resolution-limits exports. It is not usable for this channel at any price below VFX (US$120/mo). It is in the table because the brief asks for it, not because it belongs in the stack.

---

## 3. Table 2 — the automation entry point, and the human residue

This is the column that decides the pipeline. "Headless" means: no window, exit code, deterministic output.

| Tool | Entry point an agent can call | What it produces | What still needs a human |
|---|---|---|---|
| After Effects | `aerender.exe -project x.aep -comp "Comp" -s 1 -e 240 -OMtemplate "ProRes4444" -output out.mov`; `-rqindex n` for a queue item; `-continueOnMissingFootage`; `-mfr ON 90` to cap CPU | MOV/PNG/EXR per output-module template | **Authoring.** `aerender` only renders an existing project. Creating or editing comps needs a scripted AE session (`afterfx.exe -r script.jsx`, PROBABLE — that flag is not on the aerender page). Plugin licensing per render node, and fonts, must be present or "the render fails" (Adobe's words) |
| Blender | `blender -b scene.blend -P build.py` — bpy builds geometry, sets GN inputs, writes `render.filepath`, calls `bpy.ops.render.render(animation=True)` | PNG/EXR sequence, FFmpeg-encoded video, or GLB/Alembic caches | Look-dev and art direction; GN node graphs are data, so they *can* be generated, but taste cannot |
| Fusion (in Resolve) | Lua/Python console inside the Fusion page; comps saved as **macros** (a macro with exposed parameters is the closest thing this stack has to a reusable function) | EXR/ProRes via the Resolve render, or Fusion Studio's own saver | Building the macro the first time; deciding what to expose |
| Fusion Studio | same scripting model, plus unlimited free render nodes, Studio Player and a bin server (per Blackmagic's compare table) | as above, at 32K+ instead of the 16K cap inside Resolve | Node-farm setup |
| TouchDesigner | Python inside (`td` module), OSC/MIDI/WebSocket DATs in; Movie File Out TOP records; Perform mode hides the UI | MOV/MP4/PNG **in realtime** — a 60 s clip takes 60 s | Everything is authored by hand; there is no project-generation API. Recording is wall-clock, so dropped frames are dropped content |
| Natron | `natron -b` headless with a Python script calling `app.render()`; project files are XML "easily editable by humans" (project README) | EXR/PNG/ProRes sequences via Writers | Node-graph authoring; the project is at-risk (one maintainer appeal banner) |
| Manim CE | `manim -qh scene.py SceneName`; `-s` for last frame, `-n` to jump; CI-friendly exit codes | MP4 (H.264) or PNG frames; alpha is **not** the default output, so overlays need an explicit transparent render or a matte pass | Writing the scene; Manim's layout engine is good at maths and bad at brand systems |
| Motion Canvas | `@motion-canvas/core` renders through a headless browser harness; the editor is a Vite app | MP4/PNG via the browser | The composition code; there is no node editor |
| Remotion | `npx remotion render <entry> <comp> out.mp4`; server-side rendering and Lambda are first-class; **OTIO export exists in its docs nav** | MP4/WebM/PNG, and an OTIO timeline | React components; still the best fit when the graphic is *data* (charts, captions, per-video numbers) |
| Rive | Rive CLI: local builds are free and unlimited, "no account"; only publishing counts against the plan | `.riv` + MP4/GIF/PNG sequence/WebM export | State-machine design; Rive is for interactive graphics, and video export is a side door |
| Cables.gl | standalone offline build; browser runtime; MIDI/OSC in | WebM via canvas capture, or a PNG sequence from the standalone build | Patch authoring |
| vvvv gamma | compiled .NET runtime; OSC/MIDI/DMX/Spout; no headless renderer in the docs I read | Spout/NDI frames to a recorder | Patch authoring |
| Notch | JavaScript scripting nodes; Blocks/EXE export on RFX tier; "VFX Blocks for After Effects" listed as *coming soon* | MP4/PNG up to 16K (VFX tier) | Everything; and the AE bridge is not shipped |
| FFmpeg | `ffmpeg -i in.mov -c:v prores_ks -profile:v 4 -pix_fmt yuva444p10le out.mov`; `-f lavfi` for synthetic sources; `-filter_complex` for graphs | anything | Nothing — this is the most automatable tool in the file |
| glslViewer | CLI/console + OSC; "headless rendering", "PNG sequence export" (project README) | PNG sequence, images | Shader authoring |
| OpenTimelineIO | `otio.adapters.write_to_file(tl, "cut.otio")`; adapters for FCP XML, AAF, CMX3600 EDL | the edit decision list that Resolve/Premiere import | The decision itself |

**The general law this table encodes:** in this category, *rendering* is solved and *authoring* is not. Every engine above will re-render a known scene forever; none will invent a good-looking one. The pipeline's leverage is therefore in **parameterised templates** — a comp/macro/scene with named inputs — not in trying to generate projects from scratch. The three that accept parameters best are AE output-module + comp templates, Blender GN/bpy, and Remotion components; that is why they are the three.

---

## 4. Table 3 — release state, maintenance, confidence

| Tool | Newest release | Maintained? | Confidence | Source read 2026-12-05 |
|---|---|---|---|---|
| After Effects 26.3 | 2026-06 (per brief) | yes, rolling CC | VERIFIED for `aerender` behaviour; version from brief | helpx.adobe.com/after-effects/desktop/render-and-export/automate-rendering/automated-rendering-network-rendering.html (page "Last updated Nov 3, 2026") |
| Blender 5.2.3 LTS | 2026-10-22 | yes, 2-year LTS | VERIFIED | blender.org/download |
| Blender 5.3 | announced, "expected November 10, 2026" on the download page; the online manual already reads "Blender 5.3 Manual" | imminent | **UNVERIFIED** exact status | blender.org/download; docs.blender.org/manual/en/latest |
| Resolve / Fusion 21 | 21.x | yes | VERIFIED | blackmagicdesign.com/products/davinciresolve/studio; …/fusion/compare |
| Fusion Studio 21 | 21 | yes | VERIFIED | …/fusion/compare (price shown as "Fusion Studio 21 $295") |
| TouchDesigner 2025.33230 | 2026-09-01 | yes | VERIFIED | derivative.ca/download |
| Natron 2.5.x | 2.5.1 pre2 is the newest tag on the releases page; 2.5.0 is the stable line | **at-risk** — repo banner: "Natron is looking for developers and maintainers!" | licence VERIFIED, date **UNVERIFIED** | github.com/NatronGitHub/Natron + /releases |
| Houdini 21/22 | H22 is the current marketing cycle on SideFX's nav | yes | VERIFIED for prices | sidefx.com/buy |
| Cavalry 2.6 | 2.6 | yes | VERIFIED | cavalry.scenegroup.co/pricing |
| Manim CE 0.22.1 | 2026-10-27 (0.30.0a1 pre on 2026-11-22) | yes | VERIFIED | pypi.org/project/manim |
| ManimGL | current | yes | VERIFIED (licence + install) | github.com/3b1b/manim |
| Motion Canvas 3.11 | 3.x | yes | VERIFIED (licence) | github.com/motion-canvas/motion-canvas |
| Remotion 4.x | current | yes | VERIFIED (pricing page updated 2026-11-23) | remotion.dev/docs/license/pricing |
| Rive | current | yes | VERIFIED (pricing) | rive.app/pricing |
| Cables.gl | current | yes, small team (375★ repo, 103 open issues) | VERIFIED (MIT) | github.com/cables-gl/cables |
| vvvv gamma | current | yes | VERIFIED (licence model), price **UNVERIFIED** | visualprogramming.net + /licensing/ |
| Notch | 1.0 open beta / 0.9.23 gold | yes, mid-migration | VERIFIED | notch.one/pricing |
| FFmpeg 8.1.1 | installed here | yes | **measured on this machine** | `ffmpeg -version` in this session |
| OpenTimelineIO | current | yes, ASWF project | VERIFIED (Apache-2.0) | github.com/AcademySoftwareFoundation/OpenTimelineIO + LICENSE.txt |
| ISF | current | yes (VIDVOX) | VERIFIED (MIT) | isf.video |
| glslViewer | current | yes | VERIFIED (BSD-3-Clause, ©2025) | github.com/patriciogonzalezvivo/glslViewer + LICENSE |
| Three.js | current | yes | VERIFIED (MIT, ©2010-2026) | github.com/mrdoob/three.js/LICENSE |
| lottie-web 5.13.0 | 2024-11-18, last commit 2024-11-19 | **at-risk: no release in 24 months** | VERIFIED | github.com/airbnb/lottie-web |
| Cavalry CLI | Enterprise tier only | — | VERIFIED ("Cavalry CLI — Enterprise"; "contact us to enquire about rendering via the Cavalry CLI") | cavalry.scenegroup.co/pricing |

---

## 5. Notes where a cell cannot carry the nuance

### 5.1 After Effects is the anchor, and the anchor is the weakest link

AE wins on three things nothing else in this file matches: a decade of tutorial-grade templates to borrow, an output-module system that writes ProRes 4444 with alpha in one flag, and `aerender` — a genuinely scriptable, documented batch renderer with per-item queue targeting (`-rqindex`), frame ranges (`-s`/`-e`), template selection (`-RStemplate`/`-OMtemplate`), and a non-royalty-bearing render-node mode triggered by dropping an empty `ae_render_only_node.txt` into `C:\Users\<user>\Documents` or `C:\Users\Public\Documents\Adobe`.

It loses on three others. **It is CPU-bound**: the renderer is not a GPU renderer, so a 3070 buys almost nothing and a 5090 buys almost nothing either — tier changes do not speed up AE comps, only CPU and multi-frame rendering do (`-mfr ON <pct>`). **It is seat-bound and network-hostile**: Adobe documents that you cannot render one movie file across machines, only image sequences, and that missing fonts/effects/encoders fail the whole render. **It is the least stable automation target here**: the scripting host has been ExtendScript (ES3) for two decades, and the UXP migration timetable for AE scripting is one of the unverified items — pin the AE version per project and treat any `.aep` automation as version-locked.

Practical rule: use AE for the things only AE has (specific templates, specific plugins, text animation presets), not as the general renderer. For anything the pipeline generates from data, Blender bpy or Remotion will be faster, more deterministic and cheaper to re-run.

**Lottie/Bodymovin** deserves its own line: the AE → JSON path is the cheapest way to get crisp, resolution-independent alpha overlays for the vertical cuts. But `lottie-web` has not shipped since 2024-11, its README still lists "image sequences, videos and audio are not supported" and "no negative layer stretching", and rendering JSON to video means driving it in a headless browser — one more Chromium in the pipeline. Use it for web/overlay delivery, not as the master render path.

### 5.2 Blender: the actual workhorse, and the licence is the reason

Blender's licence is the single most useful fact in this file. The Blender Foundation states plainly: **"What you create with Blender is your sole property… free for you to use as you like… Blender can be used commercially by artists, by studios to make animation films or VFX."** There is no revenue cap, no watermark, no tier. Code is GPL-2.0-or-later (binaries distributed as GPL-3.0-or-later), Cycles is Apache-2.0, and — importantly for a pipeline that ships Python — **published bpy scripts must be GPL-compatible**, while *calling* Blender over a process boundary from your own code is not a derivative work.

What that means concretely: `blender -b scene.blend -P build.py` is a legal, free, GPU-optional render farm of one. Geometry Nodes are data, so an agent can write a GN modifier's inputs as JSON and get deterministic variation without touching the node editor. Grease Pencil 3 gives 2D-in-3D annotation for explaining a signal path. The Video Sequencer is a real NLE and, from 5.3, gains OpenTimelineIO support — which makes Blender a possible *assembly* fallback if Resolve scripting ever blocks.

The 8 GB reality: Cycles at 1080p with denoising fits comfortably; 4K with motion blur, volumes or many GN instances will tile and spill; EEVEE needs a GL 4.3 GPU and is fine at 1080p on a 3070. On CPX, Cycles CPU still renders — slowly — which is why Blender is the only 3D tool in this file that survives the CPU-only tier.

### 5.3 Fusion, Natron, Houdini — three compositors, three different reasons

**Fusion** is the best-value compositor in the world right now and it is already installed: the Fusion page is inside Resolve 21, and Blackmagic's own compare table prices standalone **Fusion Studio 21 at US$295** while noting what only Studio adds — unlimited free render nodes, a Studio Player, a bin server, and 32K+ images versus Resolve's 16K cap. The automation unit is the **macro**: build once, expose parameters, drag onto any clip on the Edit page. That is a title-card factory with no scripting at all, and it is the reason Fusion outranks Natron here even though both are node compositors.

**Natron** is the free-software answer: GPL-2.0, OpenFX v1.4 support, Python scripting, headless batch rendering, project files that are human-editable XML. It is also the file's clearest **at-risk** entry — the repository's own README says "Natron is looking for developers and maintainers!" and the newest tag on the releases page is a 2.5.1 *pre*-release. Recommendation: keep it as the escape hatch if a GPL-only build is ever required, not as a dependency.

**Houdini** is the strongest procedural-motion tool in the file and the worst fit for the budget. Indie is **US$299/yr** and genuinely commercial — but only under **US$100k revenue**, capped at 3 licences per studio. Apprentice is free and explicitly "personal non-commercial projects" with a watermark. For a channel that may or may not cross US$100k, Indie is a bet, not a foundation. It earns a place only if the channel starts teaching procedural FX seriously; until then Blender's Geometry Nodes cover 80% of the same ground for zero dollars.

### 5.4 Cavalry is beautiful and cannot be driven — the "what I would drop" case

Cavalry 2.6 is the most interesting AE alternative in years: procedural, fast, £16/mo for Professional. But the pricing page is unambiguous about the automation boundary: the **JavaScript API is a Pro feature**, and **"Cavalry CLI" is listed as Enterprise**, with "contact us to enquire about rendering via the Cavalry CLI". The Starter tier also caps composition resolution at **1920×1080**. So the cheap tiers cannot be scripted headlessly and the scriptable tier is sales-gated. For an agent-driven pipeline that is disqualifying — this is the one tool I would actively drop despite liking it.

### 5.5 The code-driven tier: pick on output contract, not on language

Five engines here overlap heavily; the differentiator is what they emit and how they take direction.

- **Manim CE** is the best CPX story in the entire programme: pure Python, MIT, CPU-only, `manim -qh scene.py Scene` with sane exit codes, and a layout language built for exactly the diagrams this channel needs (axes, vectors, transforms, LaTeX). Its weakness is brand systems — it looks like Manim unless you fight it. **ManimGL** is 3b1b's own fork (`pip install manimgl`), MIT, same idea, less stable API, better for replicating his visual grammar.
- **Motion Canvas** (MIT) is the best "presentation-style" engine: TypeScript generators, real-time editor preview, and a design ethos explicitly about "informative vector animations and synchronise them with voice-overs" — which is this channel's exact shape. Caveat: rendering is browser-based, so headless output needs a Chromium harness; the licence is clean, the render path is the work.
- **Remotion** is the only engine here whose **licence is a revenue test**: free for "any individual or small company" up to 3 people with "unlimited commercial use", then US$0.01/render with a US$100/mo floor, or US$25/mo/seat for creators. A one-person channel is free and clear. It also documents an **OpenTimelineIO** integration, which would make it the only code-driven engine able to hand an editable timeline to Resolve.
- **Cables.gl** (MIT, standalone offline) and **vvvv gamma** are node-graph realtime tools; Cables is free and MIT with a small team behind it, vvvv requires a paid per-developer licence for *any* commercial use — including, by its own wording, academic research and NPO work. Both lose to TouchDesigner here because TD is already owned and has the better recording path.
- **Three.js / react-three-fiber** (MIT) is the substrate, not the tool: use it when the graphic must be a real 3D scene in a browser, and render it through Remotion or Puppeteer. **p5.js** belongs in the same sentence but its SPDX licence was not re-confirmed on this run — see Unverified.

### 5.6 TouchDesigner is the realtime anchor and the licence is a trap door

TD is the only owned tool that can react to audio, MIDI and OSC at frame rate and record the result. Its model is CHOPs (signal), TOPs (image), SOPs (geometry), DATs (text/table); Python drives all of them; OSC/MIDI/WebSocket DATs are the external control surface; Movie File Out TOP records.

Three facts decide how it is used here. **One:** recording is *realtime* — Blackmagic-style offline rendering does not exist, so a 3-minute visual costs 3 minutes and any dropped frame is lost content. TD is therefore a **capture** tool (slot CAPTURE, owned by 08) as much as a VISUALS tool, and it should be recorded through OBS or Movie File Out while the operator performs. **Two:** the free Non-Commercial key caps output at **1280×1280** and forbids paying projects — a monetised channel needs **Commercial at US$600**. **Three:** the recommended spec is "Video RAM 4GB minimum, 8GB+ recommended" — which means a 3070 is exactly at the recommended line, and 4K TD work is where the 24 GB tier starts to earn itself.

Resolume (Avenue €299, Arena €799, Wire €399) is the playback layer for live shows, not a producer of tutorial graphics; it is listed for completeness. Notch is a Windows-only realtime engine whose Indie tier is non-commercial and whose commercial VFX tier is US$120/mo — TouchDesigner already covers that job at a one-off US$600. vvvv and Cables are covered above.

### 5.7 The shader layer is the cheapest visual variety available

**ISF** is the highest-leverage free asset in this file: an MIT-licensed open format (shader + metadata) with "over 200 standard color adjustment, blurs, distortion, geometry and stylizing shaders", usable "for commercial or noncommercial applications completely free of charge", and supported by Resolume, VDMX and a dozen hosts. One ISF folder gives every compatible host the same grain, blur, glitch and colour toolkit — no per-host plugin purchases. Check each shader's own header before shipping, because community ISF shaders are not covered by the spec's MIT licence.

**glslViewer** (BSD-3-Clause) is the headless renderer for GLSL: console/OSC control, audio and video textures, "headless rendering" and "PNG sequence export" per its README. That combination — shader + audio texture + PNG sequence out — is a complete beat-reactive background generator with no GUI at all, and it runs on integrated graphics, which makes it a CPX asset.

**Shader Park** compiles JavaScript to shaders and ships CLI converters (`toThreeJS`, `toOffline`, `toRawSDF4Meshing`) plus TouchDesigner integration; its licence was not captured on this run (see Unverified). Use it only after checking.

---

## 6. Alpha and interchange, measured on this machine

I tested the two alpha paths rather than trusting the docs. FFmpeg **8.1.1** (gyan.dev full build, `--enable-gpl --enable-version3`) was already installed.

**ProRes 4444 — PASS.**

```
ffmpeg -loop 1 -i t2.png -t 0.4 -c:v prores_ks -profile:v 4 -pix_fmt yuva444p10le pa3.mov
→ ffprobe: codec_name=prores  profile=4444  pix_fmt=yuva444p12le
→ alphaextract + signalstats reads a real alpha plane
```

`prores_ks` advertises `yuv422p10le yuv444p10le yuva444p10le`; asking for `yuva444p10le` yields a 4444 profile file whose alpha plane FFmpeg can decode and composite. **This is the master format for every overlay in the pipeline.**

**WebM VP9 — writes alpha, but FFmpeg cannot read it back.**

```
ffmpeg … -c:v libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0 va3.webm
→ ffprobe: pix_fmt=yuv420p, TAG:alpha_mode=1
→ alphaextract fails: "Requested planes not available"
```

The alpha *is* written — the muxer stamps `alpha_mode=1`, and the encoder advertises `yuva420p` among its supported formats — but **FFmpeg's own decoder does not surface the alpha plane**, so you cannot verify or composite a WebM-alpha file inside FFmpeg. VP8 behaves identically (`alpha_mode=1`, no decodable plane). Practical consequence: WebM alpha is a *delivery* format for browsers/OBS only; every QC and compositing step must happen on the ProRes 4444 or PNG-sequence master. Do not build a pipeline that needs to read its own WebM alpha back.

**PNG sequence** remains the universal fallback: every engine in Table 1 can write one, it is lossless, it is trivially resumable, and it is the only format that survives a crash mid-render without a corrupt container.

**Interchange.** OpenTimelineIO is Apache-2.0, stable, and supports VFX platform 2023–2027 / Python 3.9–3.15. Two details that bite: since **v0.16 the PyPI package ships only core formats**, with FCP XML / AAF / CMX3600 EDL adapters moved to the separate **OpenTimelineIO-Plugins** package; and OTIO is "not a container format for media" — it references media by path, so every adapter round-trip is also a path-rewrite problem. AAF and FCPXML remain the only routes into Premiere; EDL remains the lowest-common-denominator fallback that loses effects but never loses timing.

FFmpeg is also the **timestamp authority**: `-f lavfi -i "color=…:d=0.4"` produced exact 0.4 s files here, which is how the pipeline should pad or trim a visual to a beat grid without touching an NLE.

---

## 7. What I would actually install first on an 8 GB 3070

Ordered by return per hour of setup, not by prestige. Nothing here needs more than 8 GB, which is the point: **the motion stage is the one stage in this programme that a 3070 handles without apology.**

1. **FFmpeg 8.1.1** — already present on this machine; pin the gyan.dev full build so `prores_ks`, `libvpx-vp9`, `libass` and `nvenc` are all in one binary. Everything else writes into it.
2. **Blender 5.2.3 LTS** — the single most valuable free install. `-b/-P` headless, Geometry Nodes as data, Grease Pencil for annotation, Cycles CPU when VRAM is tight, and an artwork licence that needs no lawyer. Pin the LTS, not 5.3, until 5.3 has a point release.
3. **DaVinci Resolve 21 / Fusion** — already owned. Use Fusion **macros** for the reusable title-card and lower-third system; that is the highest-value motion work in the whole pipeline and it needs no scripting.
4. **Manim CE 0.22.1** in its own venv (Python ≥3.11) — the CPX-proof diagram engine, and the fastest way to make an EQ curve or a beat grid that is *correct* rather than decorative.
5. **OpenTimelineIO + OpenTimelineIO-Plugins** — install both, because the core package alone cannot read AAF or FCPXML.
6. **Motion Canvas 3.11** or **Remotion**, not both, chosen by one question: is the graphic a *sequence of ideas* (Motion Canvas) or a *rendering of data* (Remotion)? For this channel, Remotion wins because the same JSON that drives the graphic also drives the caption and the description.
7. **ISF shader pack + glslViewer** — the cheapest variety in the file; glslViewer is the only shader tool here that runs on integrated graphics.
8. **After Effects** — already owned, but demoted: use it for templates that only AE opens, render through `aerender`, and never make it the general renderer.
9. **TouchDesigner Commercial key (US$600)** — only when a realtime piece is actually being recorded; until then the Non-Commercial key is fine for learning and its 1280×1280 cap does not matter because nothing is shipping.

**Not installed, deliberately:** Cavalry (no headless path below Enterprise), Notch (Indie is non-commercial, VFX is US$120/mo for a job TD already does), Houdini (US$299/yr and a revenue cap for ground Blender covers), Natron (at-risk), vvvv (paid per-developer for any commercial use).

**The one thing I would build before any of it:** a render contract. Every engine writes `visuals/<slug>_v###.mov` (ProRes 4444) plus `visuals/<slug>_v###.json` naming engine, version, seed, frame range, fps and alpha flag. Without that manifest, nine engines produce nine incompatible piles and the EDIT stage cannot be automated. With it, the engines become interchangeable — which is the only real defence against any one of them changing its licence.

---

## 8. What only becomes possible at 24–32 GB

On T0 the constraint is not *whether* a tool runs — every tool in Table 1 runs — it is **how many can be resident at once, and at what resolution**.

At **24 GB (T2)** three things change qualitatively. Blender can hold a 4K Cycles scene with motion blur, volumes and large GN instancing sets without tiling, so a 15-second 3D insert becomes an overnight job instead of a two-night job. TouchDesigner can run 4K60 with multiple movie streams and heavy feedback TOPs, which is the difference between a 720p proof and a 4K deliverable. And the whole chain can run *concurrently* — Resolve + Blender render + OBS + a DAW — which turns a serial nightly pipeline into a parallel one.

At **32 GB (T3, 5090 class)** the last constraint that matters is Houdini's Karma XPU and large pyro/FLIP caches, plus Blender simulation caches held in RAM rather than spilling to disk. Nothing in the *editing* or *motion-graphics* path needs it: AE does not use the GPU, Manim does not use the GPU, Natron does not use the GPU for most graphs, and FFmpeg's NVENC path is the same at 8 GB as at 32 GB. The honest summary is that **T3 buys speed and simultaneity in this stage, not capability** — which is exactly why the tier ladder is a config row, not a rewrite.

The one genuine capability cliff is generative video (owned by 04, not here): nothing in the motion stage needs 24 GB, but a pipeline that composites generated plates will want it, and that is where the cloud-burst tier earns its place.

---

## 9. Alternatives considered and rejected

| Tool | Why it is named | Why it is not in the stack |
|---|---|---|
| **Cavalry** | best modern AE alternative, £16/mo | JS API is Pro-only and **CLI is Enterprise**; Starter caps at 1080p — no affordable headless path (§5.4) |
| **Notch** | strong realtime particles | Indie is non-commercial + resolution-limited; VFX is US$120/mo for a job TD does at a US$600 one-off |
| **vvvv gamma** | excellent node-graph realtime | "Any commercial use requires a per-developer license", price not published on the pages read |
| **Natron** | the only GPL compositor with OFX + headless | maintainer appeal banner, 2.5.1 still a pre-release — keep as escape hatch |
| **Houdini Apprentice** | free full FX feature set | "personal non-commercial projects", renders with a watermark — cannot ship |
| **Houdini Indie** | US$299/yr commercial | revenue cap US$100k, 3-licence limit — a bet, not a foundation |
| **Rive** | interactive vector motion | free tier stamps a splash screen; video export is a side door to an interactive product |
| **lottie-web** | crisp alpha overlays | no release since 2024-11; no video/audio/image-sequence support; needs a browser to become frames |
| **Shader Park** | JS→shader with CLI converters | licence not captured this run (Unverified) |
| **p5.js / Processing** | the classic creative-coding pair | p5's SPDX not re-confirmed here; Processing is a Java IDE with no batch-render contract comparable to `manim`/`remotion` |
| **VDMX** | respected VJ host | macOS-only, so it cannot be part of a Windows-first build |
| **Synesthesia / Magic Music Visuals** | audio-reactive VJ tools | no licence or price could be read on this run (Synesthesia's site showed no pricing; Magic's site returned a bot check) — Unverified, therefore not recommended |
| **HitFilm** | named in the brief | fxhome.com returned marketing copy only — no version, price or release date; treat as at-risk and do not build on it |
| **Blender Video Sequencer as NLE** | free, scriptable | Resolve owns EDIT (05) and OTIO is the spine; VSE is a fallback if Resolve scripting breaks |

---

## 10. Sources

All read 2026-12-05 unless stated.

| Claim group | URL | Grade |
|---|---|---|
| Blender 5.2.3 LTS, released 2026-10-22; Windows 11/10/8.1; 5.3 "expected November 10, 2026"; 5.3 to add OpenTimelineIO, better VSE, Grease Pencil | https://www.blender.org/download/ | VERIFIED |
| Blender licence: GPL-2.0-or-later source, GPL-3.0-or-later binaries, Cycles Apache-2.0; "What you create with Blender is your sole property"; published bpy scripts must be GPL-compatible | https://www.blender.org/about/license/ | VERIFIED |
| Blender 5.3 manual is live (so 5.3 is at or past release) | https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html | VERIFIED (page title only) |
| `aerender` full argument list, `ae_render_only_node.txt` locations, "you cannot use multiple render engines to render a single movie file", missing font/effect/encoder fails the render | https://helpx.adobe.com/after-effects/desktop/render-and-export/automate-rendering/automated-rendering-network-rendering.html | VERIFIED |
| AE JavaScript object model (app/project/renderQueue/OutputModule) still the documented automation surface, guide dated 2025-01-25 | https://ae-scripting.docsforadobe.dev/ | VERIFIED (existence + content index) |
| Resolve free caps at 60 fps / 3840×2160; Studio adds "remote scripting API"; Studio US$295, listed at US$236 on the day | https://www.blackmagicdesign.com/products/davinciresolve/studio | VERIFIED |
| Fusion Studio 21 = US$295; Fusion-in-Resolve 16K cap vs Studio 32K; Studio adds unlimited render nodes, Studio Player, bin server | https://www.blackmagicdesign.com/products/fusion/compare | VERIFIED |
| Fusion supports Lua and Python scripting; macros with exposed parameters | https://www.blackmagicdesign.com/products/fusion/ | VERIFIED |
| TouchDesigner 2025.33230 (2026-09-01); 4 GB VRAM min / 8 GB recommended; Non-Commercial free 1280×1280 "not for paying projects"; Educational from US$300; Commercial from US$600 incl. realtime H.264/H.265 export; Pro from US$2200 | https://derivative.ca/download | VERIFIED |
| Natron GPLv2, headless rendering, Python scripting, OpenFX v1.4, "looking for developers and maintainers"; 2.5.1 pre2 newest tag | https://github.com/NatronGitHub/Natron and https://github.com/NatronGitHub/Natron/releases | VERIFIED (licence/features), UNVERIFIED (release date) |
| Houdini Indie US$299/yr, revenue under US$100k, 3-licence cap; Apprentice free, personal non-commercial, watermark; Core US$1,475; FX US$3,505 | https://www.sidefx.com/buy/ | VERIFIED |
| Cavalry 2.6: Starter £0 with 1920×1080 cap; Professional £16/mo billed annually; JS API = Pro; Cavalry CLI = Enterprise, on enquiry | https://cavalry.scenegroup.co/pricing | VERIFIED |
| Manim CE 0.22.1 released 2026-10-27, MIT, Python ≥3.11 | https://pypi.org/project/manim/ | VERIFIED |
| Manim CE is MIT (3b1b LLC + community), `manim -p -ql` usage | https://github.com/ManimCommunity/manim | VERIFIED |
| ManimGL = `manimgl`, MIT, Python ≥3.10, FFmpeg + OpenGL + optional LaTeX, `-w/-o/-s/-n` flags | https://github.com/3b1b/manim | VERIFIED |
| Motion Canvas MIT; `@motion-canvas/core` 3.11; TypeScript generators; "synchronize them with voice-overs" | https://github.com/motion-canvas/motion-canvas and /blob/main/LICENSE | VERIFIED |
| Remotion free for individuals and companies ≤3 people with "unlimited commercial use"; US$0.01/render + US$100/mo min; US$25/mo/seat; Enterprise from US$500/mo | https://www.remotion.dev/docs/license/pricing | VERIFIED |
| Rive Free US$0 (splash screen), Cadet US$9/seat/mo (3-seat max), Voyager US$32, Enterprise US$120; runtimes MIT; CLI unlimited local builds, 50 publishes/mo free | https://rive.app/pricing | VERIFIED |
| vvvv: free for non-commercial/evaluation/teaching; "Any commercial use requires a per-developer license. Commercial use includes academic research and usage by NPOs" | https://visualprogramming.net/licensing/ | VERIFIED (model), UNVERIFIED (price) |
| Cables MIT; offline standalone; "anything you make with cables is yours" | https://github.com/cables-gl/cables and https://cables.gl/ | VERIFIED |
| Notch: Indie US$299/yr hobbyist/non-commercial + resolution-limited export; VFX US$120/mo or US$1269/yr up to 16K; RFX US$196/mo; Windows only | https://www.notch.one/pricing/ | VERIFIED |
| Resolume Avenue €299, Arena €799, Wire €399; watermark until serial; 12 months of updates | https://resolume.com/shop/ | VERIFIED |
| ISF MIT; "over 200 standard … shaders"; "commercial or noncommercial applications completely free of charge" | https://isf.video/ | VERIFIED |
| glslViewer BSD-3-Clause (©2025); headless rendering, PNG sequence export, OSC + console control, audio textures | https://github.com/patriciogonzalezvivo/glslViewer and /blob/main/LICENSE | VERIFIED |
| Three.js MIT (©2010-2026) | https://github.com/mrdoob/three.js/blob/dev/LICENSE | VERIFIED |
| lottie-web 5.13.0, 2024-11-18, MIT; unsupported: image sequences, video, audio; no negative layer stretching | https://github.com/airbnb/lottie-web | VERIFIED |
| OpenTimelineIO Apache-2.0; FCP XML / AAF / CMX3600 adapters; post-v0.16 core-only PyPI package, adapters in OpenTimelineIO-Plugins; Python 3.9–3.15; "not a container format for media" | https://github.com/AcademySoftwareFoundation/OpenTimelineIO and /blob/main/LICENSE.txt | VERIFIED |
| FFmpeg 8.1.1 present locally; `prores_ks` supports `yuva444p10le`; 4444 alpha decodes; `libvpx-vp9` writes `alpha_mode=1` but its alpha plane is not decodable by FFmpeg | measured in this session — `ffmpeg -version`, `ffmpeg -h encoder=prores_ks`, `-h encoder=libvpx-vp9`, encode+probe+`alphaextract` round trip | VERIFIED (measured) |
| Shader Park CLI converters, TouchDesigner/three.js integration | https://github.com/shader-park/shader-park-core | PROBABLE (licence not captured) |
| p5.js is an MIT/LGPL-family library — not re-confirmed this run | https://github.com/processing/p5.js (README carries no licence text; p5js.org/license did not load) | UNVERIFIED |
| HitFilm current version, price and maintenance status | https://fxhome.com/hitfilm | UNVERIFIED |

---

## Unverified

Unverified: 12 claims — Natron release date; vvvv gamma price; Synesthesia price+licence; Magic Music Visuals price+licence; HitFilm version/price/status; p5.js SPDX licence; Shader Park licence; Resolve free-vs-Studio scripting boundary; AE ExtendScript→UXP timetable; Blender 5.3 release status; Houdini Karma XPU VRAM floor; Motion Canvas headless render command.

1. **Natron release date** — the releases page lists tags without dates and the GitHub API refused this session's request; the stable line is 2.5.x, the newest tag is 2.5.1 pre2. Maintenance risk is verified independently by the repo's maintainer-appeal banner.
2. **vvvv gamma price** — the licensing page states a per-developer licence is required for any commercial use but publishes no figure; the "Buy licenses" route was not resolved to a price.
3. **Synesthesia** — homepage read, no pricing or licence page content returned.
4. **Magic Music Visuals** — the site returned a security-check interstitial.
5. **HitFilm** — fxhome.com returned feature marketing with no version, price or release date.
6. **p5.js licence** — the repo README carries no licence text and p5js.org/license did not load; do not rely on the commonly cited LGPL-2.1 without checking `LICENSE` in the package.
7. **Shader Park licence** — repo read, no licence file or badge captured.
8. **Resolve scripting boundary** — Blackmagic's Studio page lists "remote scripting API" as a Studio addition; whether the free build's in-app script console is equally capable was not tested here.
9. **AE scripting host migration** — Adobe's UXP timetable for AE scripting; the community guide read is dated 2025-01-25 and documents the ExtendScript-era object model, which is evidence of the present, not of the roadmap.
10. **Blender 5.3 status** — the download page calls it upcoming ("expected November 10, 2026") while the online manual already renders as "Blender 5.3 Manual"; either the page lags or 5.3 slipped. Pin 5.2.3 LTS either way.
11. **Houdini Karma XPU VRAM floor** — SideFX's system-requirements page was not read; the T0 disposition for Houdini in Table 1 is therefore about render *time*, not a measured memory figure.
12. **Motion Canvas headless render** — licence and architecture verified; a documented one-command headless render was not found on the pages read.

---

## Verdict

**Primary choice per slot this file owns.** VISUALS has two: **Blender 5.2.3 LTS** for anything procedural, 3D, or generated from data (`blender -b -P`, Geometry Nodes as parameters, artwork licence unambiguous) and **DaVinci Resolve/Fusion macros** for the recurring title-card and lower-third system, because a macro with exposed parameters is a reusable function that needs no code at all. **After Effects 26.3** stays as the template-compatibility layer, rendered only through `aerender`, never as the general renderer. **Manim CE 0.22.1** owns diagrams and is the CPX path. **FFmpeg 8.1.1** owns format conversion, alpha normalisation and the final assembly glue, with **ProRes 4444 as the master alpha format** — measured working here — and WebM alpha demoted to delivery-only because FFmpeg cannot read its own alpha back. **OpenTimelineIO** is the interchange spine. **TouchDesigner** owns realtime, at the US$600 Commercial key, recorded in realtime rather than rendered.

**The one thing I would drop: Cavalry.** It is the most attractive AE alternative in the file and it cannot be driven headlessly below an Enterprise sales call, with a 1080p cap on the tier that is actually free.

**Biggest risk:** not a render failure — a *licence* failure. Three of the most-recommended tools in this category (Cavalry's Starter tier, Notch Indie, Houdini Apprentice) are non-commercial by their own wording, and the TouchDesigner key that is already installed may be Non-Commercial, which caps output at 1280×1280 and forbids paying projects. The pipeline must check the licence tier of the *tool* before it renders, not after it publishes — and TouchDesigner's key type is the first thing to confirm on the reference machine.

**Unverified: 12 claims** — listed above.
