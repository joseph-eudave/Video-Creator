# 03 — DAW, music production and mastering

**Run date:** 2026-12-05 · **Topic:** 03 of 09 · **Owns:** MUSIC (primary), MIX (shared with 07), CONTROL (mapping path only — hardware belongs to 08)
**Contract:** follows `research/00-brief.md` v1.0 — slot names §3, entry shape §5, confidence labels §6.

---

## What this stage has to do

MUSIC hands on `music/bed.wav` + optional `music/stems/*.wav` at 48 kHz/24-bit with loop points and a section map. MIX turns voice + bed into `mix/master.wav` + `loudness.json`. Both are ordinary audio engineering; a competent human with the software already owned can do either.

The pipeline's actual question is narrower and much harder: **which of these DAWs will produce the same file twice, unattended, at 2 a.m., with nobody in the room** — and which only look automatable because they expose a script API that still needs a GUI to finish the job. Three properties decide it, and only three:

1. **A render entry point that is not a mouse click** — a CLI that renders and exits, or a script that terminates the process.
2. **A project format a program can build or patch** — text, or a documented object model deep enough to set tempo, routing and plugin state.
3. **A licence that lets monetised output ship** without a per-video fee or a non-commercial clause.

Sound, workflow and stock content decide whether the music is any good. They do not decide whether the pipeline runs. This file therefore judges every DAW on the first three, and treats the fourth as a separate, secondary opinion.

A second, tutorial-specific requirement runs through everything below: the software being taught must be **driven on camera, repeatably**. That is not the same problem as rendering. A demo needs fixed window layouts, named markers, a controller mapped to one obvious knob, and a session template that puts the same twelve tracks in the same order every episode. §8 covers that.

---

## 1. Where each DAW actually stops

| DAW | Script entry point | Unattended render | What still needs a human | Verdict |
|---|---|---|---|---|
| **FL Studio** | Python, in three *disjoint* APIs: piano-roll (`flpianoroll`), MIDI-controller scripts, Edison audio scripts (`enveditor`) — confirmed in Image Line's own API stubs | None found: no CLI render switch in the manual or the API index | The export dialog; every Patcher and plugin edit; all arrangement | **Compose + demo only** |
| **Ableton Live 12** | Live Object Model (LOM) via Max for Live, AbletonOSC (OSC over UDP, port 11000) or AbletonJS | None: export is a GUI command; a remote script only exists while Live is open | Export Audio/Video; any device parameter not exposed to LOM | **Compose + demo only** |
| **REAPER 7.86** | ReaScript in EEL2, Lua 5.4 or Python; plus `-renderproject`, `-peaktest`, `-batchconvert` | **Yes** — `reaper.exe -renderproject x.rpp` is documented as "render project and exit" | Building the project once; auditioning the result | **The render engine** |
| **Bitwig Studio** | Java controller API, typed, with the reference shipped inside the app (Help → Documentation → Developer Resources) | None documented | Export; project assembly | Controller experiments only |
| **Ardour 9.10** | Lua bindings with a published class reference | No single-flag render-and-exit documented | Session export | Free-software fallback |
| **Audacity 4 / Tenacity** | Macros + Nyquist; Tenacity adds Python via named pipes | Batch macro chains, not project render | Everything else | Destructive prep only |
| **Pro Tools** | SoundFlow macros (Avid advertises 1,700+ built-in) | None | Everything | Only to teach Pro Tools |

The pattern is not "old DAWs are worse". It is that **FL Studio and Ableton are instrument-first products** — their automation is designed to let a human hand do more per hour, not to let a machine do the whole job. Reaper is the outlier because its author exposed the renderer as a command-line verb and the project file as text. That single design decision, not the price, is why Reaper earns a place next to FL.

---

## 2. Owned anchors

### 2.1 FL Studio

**Record — FL Studio** (version not confirmed this run; see Unverified 1)

| Field | Value |
|---|---|
| `slot` | MUSIC, CONTROL |
| `licence_class` | plugin (proprietary application) |
| `licence_code` | `proprietary: Image Line EULA` — perpetual licence, "Lifetime FREE updates" per Image Line's own editions page |
| `licence_weights` | `n/a` |
| `licence_asset` | `n/a` for your own recordings; bundled samples, presets and project files remain under the IL EULA and may not be redistributed as a library |
| `licence_plugin` | per third-party plugin; FL hosts VST2/VST3 |
| `price_today` | **already owned.** Edition prices not confirmed — the compare-editions table is client-rendered and returned `0` in every price slot on this run |
| `platform` | Windows x64 (macOS also) |
| `min_vram_gb` | 0 — CPU/disk bound; Vital and other GPU-UI plugins are the only VRAM consumers inside it |
| `tiers` | T0, T1, T2, T3, CPX |
| `t0_fallback` | `fits` |
| `last_release` + `maintained` | not confirmed this run; the product is actively sold with lifetime updates |
| `reason` | The fastest route from "explain a synth" to "hear a synth", and its Python APIs let a script generate the exact MIDI you want to teach — a chord progression, a scale, a drum pattern — instead of drawing it by hand. |
| `watchout` | No CLI render; the piano-roll module is explicitly unavailable to controller scripts, so "generate the MIDI" and "map the hardware" are two different programs that cannot share state. |
| `source` | https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll and https://www.image-line.com/fl-studio/compare-editions/ , read 2026-12-05 |
| `confidence` | VERIFIED for the API structure and the lifetime-update claim; UNVERIFIED for version and edition prices |

**The three APIs are the thing to understand.** Image Line's stub documentation splits the Python surface into three contexts that do not overlap:

- **Piano Roll Scripting** — `flpianoroll` with `ScriptDialog`, `score`, `Note`, `Marker`, `Utils`. The docs are explicit: "this module is not accessible in MIDI Controller Scripts, it can only be used in scripts that run in FL Studio's piano roll." So a piano-roll script can generate or mangle notes and markers, and nothing else.
- **MIDI Controller Scripting** — a separate, much larger tree: Arrangement, Channels, Mixer, Patterns, Playlist, Transport, UI (Browser/Editors/Keyboard/Navigation/Overlays/Windows), Device, Undo. This is the API that can press play, open a window and paint a hint message — i.e. the API that makes a demo *legible on camera*.
- **Edison Audio Scripting** — `enveditor` (Sample, Script dialog, Utils), i.e. offline sample surgery inside Edison.

What this buys the channel: a script can build the teaching material (the progression, the pattern, the marker set) deterministically, and a second script can map a controller so the on-screen demo is one knob turn. What it does not buy: a render. FL's export is an interactive dialog, and nothing in the API index exposes it.

**Patcher** is FL's modular host. It is a strong teaching device — routing and layering visible in one window — but its state lives inside the `.flp`, and the API index contains no Patcher module. Treat Patcher patches as *content* (saved presets you open on camera), not as something the pipeline configures.

**Edison** is the reason FL can double as a sample-prep tool: `enveditor` scripts can process audio offline, which covers trimming, normalising and gap-filling before a sample enters the library.

### 2.2 Ableton Live 12 + Max for Live

**Record — Ableton Live 12 Suite** (12 is current; **Live 13 is announced for early 2027**)

| Field | Value |
|---|---|
| `slot` | MUSIC, CONTROL |
| `licence_class` | plugin (proprietary application) |
| `licence_code` | `proprietary: Ableton EULA` — "registered to a single user and can be installed on up to two of their computers" |
| `licence_weights` | `n/a` |
| `licence_asset` | `n/a` for your recordings; Core Library content and Packs are licensed, not owned |
| `licence_plugin` | per Max for Live device; M4L devices are third-party code with their own terms |
| `price_today` | **already owned.** Live 13 pre-order is 20% off for Live 12 owners; buying or upgrading to Live 12 now includes the matching Live 13 edition free on release |
| `platform` | Windows x64 (macOS also) |
| `min_vram_gb` | 0 |
| `tiers` | T0, T1, T2, T3, CPX |
| `t0_fallback` | `fits` |
| `last_release` + `maintained` | Live 12 shipping; Live 13 "will be released in early 2027", pre-order open — `yes` |
| `reason` | The deepest object model of any DAW here: tempo, cue points, clip properties, device parameters and view selection are all addressable, and AbletonOSC turns that model into plain OSC so one Python process can drive an entire on-camera demo without a plugin. |
| `watchout` | Live 13 lands early 2027 and majors do move the LOM; any automation written against 12 must be re-tested after the upgrade, and M4L devices are the most fragile part. |
| `source` | https://www.ableton.com/en/live/ and https://www.ableton.com/en/shop/live/ , read 2026-12-05 |
| `confidence` | VERIFIED for version, 13 timing, Suite/M4L bundling, licence policy and pre-order terms; prices of Intro/Standard/Suite UNVERIFIED |

Facts that matter from Ableton's own pages: Live comes in **Intro, Standard, Suite**; **Intro is capped at 16 tracks and Scenes**; **Suite includes Max for Live** plus Melodyne essential, the Softube Classic Dynamics & EQ Pack and Looplet. Max for Live standalone is **USD 199**, or **USD 99** crossgrade if you own Live Standard and Max/MSP. Live 13 adds a Step Sequencer, ARA 2, Capture Automation, 32 Macros per Rack and new Rack types — all of which change what a tutorial can demonstrate, none of which change the render story.

**AbletonOSC** is the load-bearing piece for automation. It is a MIDI remote script (MIT licensed) that exposes the Live Object Model over OSC: it listens on **port 11000** and replies on **11001**, and requires **Live 11 or above**. It is installed by copying a folder into `\Users\<user>\Documents\Ableton\User Library\Remote Scripts` and selecting it as a Control Surface. Its address space covers song transport, tempo, cue points, track/clip properties, device parameters, and view selection — including `/live/view/set/selected_track`, which is exactly what you need to make the camera look at the right thing at the right moment.

The catch is structural, not technical: **a remote script runs inside a running Live**. AbletonOSC cannot start Live, cannot render, and cannot survive Live closing. It is a puppeteer, and the puppet must be awake. That is fine for CAPTURE (file 08) and useless for an unattended MIX.

**Max for Live** is the only Ableton component that can *generate* material inside the set — a sequencer, a randomiser, a MIDI transformer, a visualiser. It is the right tool for "show a generative patch running", and the wrong tool for "produce the bed while I sleep".

---

## 3. REAPER — the render engine

**Record — REAPER 7.86**

| Field | Value |
|---|---|
| `slot` | MUSIC, EDIT, MIX |
| `licence_class` | code (proprietary application) |
| `licence_code` | `proprietary: Cockos licence`. Two prices, one binary: **US$60 discounted**, **US$225 commercial**. The discounted licence applies if you are an individual using it personally, **or** "using REAPER commercially, and yearly gross revenue does not exceed USD $20,000", **or** you are an educational/non-profit organisation |
| `licence_weights` | `n/a` |
| `licence_asset` | `n/a` — rendered audio is yours |
| `licence_plugin` | hosts VST/VST3/CLAP; JSFX plugins you write are your own code |
| `price_today` | **US$60** one-time at the channel's likely revenue, **US$225** once gross revenue passes US$20,000/yr. New licences include free upgrades through **version 8.99**; 60-day full-function evaluation |
| `platform` | Windows x64 (also macOS, Linux); portable install supported |
| `min_vram_gb` | 0 |
| `tiers` | T0, T1, T2, T3, CPX |
| `t0_fallback` | `fits` |
| `last_release` + `maintained` | **2026-11-05 (7.86)** — `yes`, frequent point releases |
| `reason` | The only DAW in this set that can be built by a script, rendered by a script and verified by a script: text `.rpp` projects, three embedded scripting languages, and a render verb on the command line. |
| `watchout` | US$60 is a *revenue-qualified* licence, not a hobby licence — crossing US$20,000 gross in a year obliges the US$225 tier; and `reaper.exe` is a desktop application, so `-renderproject` needs a logged-in session, not a Windows service. |
| `source` | https://www.reaper.fm/purchase.php , https://www.reaper.fm/sdk/reascript/reascript.php , https://github.com/ReaTeam/Doc/blob/master/REAPER-CLI.md — read 2026-12-05 |
| `confidence` | VERIFIED for version, date, both prices, the revenue test and the ReaScript languages. The CLI switches are **PROBABLE**: ReaTeam's document is a transcription of `reaper.exe -?`, which I could not run here because Reaper is not installed on this machine |

### 3.1 Does it earn a place next to FL?

Yes — but not as a replacement, and not because it sounds better. It earns the place because it is the only member of the set whose **project is data**. `.rpp` is a plain-text tree: track order, routing, item positions, plugin states, render settings. A pipeline can write it, diff it, version it and regenerate it. FL's `.flp` and Ableton's `.als` are opaque containers; Ableton's LOM lets you *drive* a live set but not *author* a file offline, and FL has neither.

That single property is what turns "render the bed" from an operator task into a pipeline step. Add three more and the argument closes:

- **`-renderproject`**, documented as "render project and exit". The render settings live in the project, so the command is one line and the output is deterministic. **`-peaktest`** (since 7.62) does a dry-run render and reports peak output — a cheap gate before committing a 20-minute render.
- **`-batchconvert`** with a `<CONFIG>` block that includes `NORMALIZE 1 -6.0 0` (1=peak, 2=true peak, 3=LUFS-I, 4=LUFS-S, 5=LUFS-M, 6=RMS since 7.50) and `BRICKWALL 1 -1.0` — i.e. loudness normalisation and a true-peak ceiling as *command-line* operations, without opening a GUI at all.
- **ReaScript in three languages**, embedded: EEL2, Lua 5.4, and Python 2.7–3.x. Lua and EEL have UI and graphics; **Python has neither** — so a Python-based pipeline should use ReaScript for logic and accept that any UI must be drawn by Lua/EEL. Scripts bind to keys, MIDI and OSC, and `get_action_context()` reads the incoming MIDI/OSC value — which is precisely how a mapped knob becomes a repeatable on-camera action.

The honest limits: Reaper's stock plugins are functional but not beautiful on camera, its MIDI editing is weaker than FL's piano roll, and its built-in instruments are thin. Nobody should compose the music in it. **Compose in FL or Ableton; assemble, render and master in Reaper.**

### 3.2 The render contract

```
rem music bed + stems, then master — all headless
"C:\Program Files\REAPER\reaper.exe" -renderproject "D:\chan\ep07\music\bed.rpp"
"C:\Program Files\REAPER\reaper.exe" -renderproject "D:\chan\ep07\music\stems.rpp"
"C:\Program Files\REAPER\reaper.exe" -peaktest "D:\chan\ep07\music\bed.rpp"
```

Three project files, one template: `bed.rpp` (stereo bed), `stems.rpp` (per-bus stems, same tracks muted differently), `master.rpp` (voice + bed + master chain). Because `.rpp` is text, all three are generated from the same JSON at the start of a run, so a tempo change or a track rename propagates without opening the GUI.

`-close:exit` exists for closing projects non-interactively, and `-nonewinst` lets a second invocation reuse a running instance — useful when a controller script is already holding Reaper open.

---

## 4. The rest of the field

| Name (version) | Verdict for this channel |
|---|---|
| **Bitwig Studio** | The Java controller API is the best-typed, best-documented extension surface of any DAW here — a real API with a real class hierarchy, and the official examples repo is MIT. But it buys controller integration, not rendering, and it is a second DAW to learn next to two already owned. **Rejected** — revisit only if FL's controller scripting becomes the bottleneck. |
| **Ardour 9.10** | GPL-2.0, documented Lua with a published class reference, and a video timeline that can play the episode's cut while you score it — genuinely attractive for teaching. But Windows is its weakest platform, binaries are pay-what-you-want while the source is gratis, and there is no `-renderproject` equivalent. **Fallback**, not primary. |
| **Audacity 4** | Free, open source, and the right tool for one job the DAWs do badly: destructive prep — trim silence, fix DC offset, resample, split a long take. Its macro chains are batchable. **Keep installed**, one slot (MIX prep). |
| **Tenacity** | The Audacity fork with Python-via-named-pipes scripting. Ideologically cleaner, materially behind: no version or release date is published on its landing page, so maintenance is unconfirmed. **Watch, do not adopt.** |
| **Pro Tools** | Intro is free forever; Artist **US$99/yr**, Studio **US$299/yr**, Ultimate **US$599/yr** (list; the Nov 3–29 2026 promotion at $79/$199/$399 has expired). Worth a seat only if the channel teaches Pro Tools or a collaborator sends `.ptx`. Its SoundFlow macro layer is genuinely good automation — but it automates *a human's clicks*, not a render queue. **Out of scope.** |
| **Logic Pro** | macOS-only. Changes nothing on a Windows-first build; relevant only if a guest sends a Logic project. **Out of scope.** |
| **Adobe Audition** | A separate CC entitlement from Premiere, useful for spectral repair and podcast-style dialogue work. If the existing plan is single-app Premiere, Audition is an extra subscription; Resolve's Fairlight already covers most of it. **Skip.** |

Note on the "free DAW" question: Ardour is the only fully free-software DAW here, and it is a good one. It is still not the render engine, because "free" and "scriptable end-to-end" are different properties and only the second one matters to a pipeline.

---

## 5. Free instruments and effects worth teaching with

**Table conventions.** Every row is **0 GB VRAM**, **T0–T3 + CPX**, `t0_fallback: fits` — these are CPU DSP plugins, and the only VRAM they consume is their GUI. Two exceptions are called out in the notes: VCV Rack wants a dedicated GPU, and Vital's UI is OpenGL-accelerated. Columns that actually vary are licence, price and maintenance.

| Name (version) | Slot | `licence_code` | `licence_weights` | `licence_asset` | `licence_plugin` | Price today |
|---|---|---|---|---|---|---|
| **Vital** (version not confirmed) | MUSIC | `proprietary freeware` — no source published | `n/a` | `n/a` — wavetables you make are yours; bundled presets under EULA | `proprietary`, VST2/VST3 | free tier + paid Plus/Pro (prices not confirmed) |
| **Surge XT** (version not captured) | MUSIC | `GPL-3.0` | `n/a` | `n/a` — factory patches/wavetables ship under the project's terms | `GPL-3.0`, VST3/CLAP/AU/LV2 | free |
| **Cardinal** (version not confirmed) | MUSIC, FX | `GPL-3.0-or-later` | `n/a` | **artwork per module: CC0 → CC-NC-ND**, and the Rack "Component Library" is CC-NC | `GPL-3.0-or-later`, VST2/VST3/CLAP/LV2/AU | free |
| **VCV Rack 2 Free** (2.6.6) | MUSIC | `GPL-3.0` (free build is open source; Pro is closed) | `n/a` | **per-module: the Library mixes free, paid and non-commercial modules** | `proprietary` for Pro ($149) | free; **Pro US$149** or from US$19/mo via VCV+ |
| **Dexed** (version not confirmed) | MUSIC | `GPL-3.0` (PROBABLE — not re-read) | `n/a` | `n/a` | `GPL-3.0` | free |
| **TDR Nova** (2.2.3) | MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary`, VST2/VST3/AAX/AU | free |
| **Valhalla Supermassive** (5.0.0) | FX, MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary`, VST2/VST3/AAX | free, "no strings attached" |
| **Kilohearts Essentials** (34 plugins) | FX, MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary`, VST2/VST3/AAX/AU | free with an account |
| **Airwindows** (no tagged releases) | FX | `MIT` | `n/a` | `n/a` | `MIT` | free |
| **iZotope free line** (unconfirmed) | FX, MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary` | free |
| **Youlean Loudness Meter** (unconfirmed) | MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary` | free tier (limits unconfirmed) |
| **Voxengo SPAN** (unconfirmed) | MIX | `proprietary freeware` | `n/a` | `n/a` | `proprietary` | free |

### Notes where a cell cannot carry it

**Vital** — the flagship free wavetable synth and the one to teach spectral warping with: animated controls, 60 fps GPU-optimised UI, MPE, microtuning via `.tun`/`.scl`/`.kbd`, and a text-to-wavetable service capped at 5 requests/day on the free tier. Requires **OpenGL 3 or higher**, 64-bit, Windows 10+. *Watchout:* I could not read a licence or EULA page on vital.audio — `/faq` 404s and the product page states no licence terms — so **whether the free tier permits monetised output is UNVERIFIED** and must be settled from the EULA inside the installer before this synth appears on a paid video. This is the single most important licence gap in this file.

**Surge XT** — GPL3, and genuinely huge: 2,800+ factory patches, 700+ wavetables, 12 oscillator algorithms, 16 effect slots, and a Lua "formula modulator" for custom LFO shapes. Ships VST3/CLAP/AU/LV2, needs 4 GB RAM, runs on Windows 7+. *Watchout:* VST2 builds "may not be redistributed" for SDK-licensing reasons — teach the VST3/CLAP, not a VST2 you built yourself.

**Cardinal** — a self-contained VCV Rack inside a plugin, GPLv3+, with ~80 bundled module collections and no external module loading. This is the right way to put modular synthesis on camera inside a DAW: one plugin instance, no second audio engine. *Watchout, and it is a real one:* Cardinal's own README says included modules have artwork "licensed separately from their code … ranging from CC-0 to CC-NC-ND", and even the Rack Component Library is CC-NC. The **code** is GPLv3+; a **screenshot of the GUI** reproduces that artwork. Showing Cardinal on a monetised video is a different licensing question from shipping its code, and it is unresolved here — flag it for the licence gate rather than assume it is fine.

**VCV Rack 2 Free** — 2.6.6, open source, 30+ built-in modules plus a 2,000-module Library. *Watchout:* VCV's own requirements say a "dedicated Nvidia/AMD graphics card from 2013 or later" is expected and "integrated (non-dedicated) graphics such as Intel HD are not recommended" — so this is the one tool in the file with a **CPX caveat**. Also, Library module licences vary module by module and include paid and non-commercial ones; "VCV Rack is open source" does not mean "every module you patch with is".

**TDR Nova 2.2.3** — free parallel dynamic EQ, Windows/macOS/Linux, VST2/VST3/AAX/AU, and its changelog explicitly fixes behaviour in DaVinci Resolve — which matters if the master chain ever moves into Fairlight. The teaching value is that one plugin demonstrates parametric EQ, dynamic EQ and multiband compression at once.

**Valhalla Supermassive 5.0.0** (updated 2025-11-26) — 22 reverb/echo modes, VST2/VST3/AAX, Windows 7+. The best free "make it sound expensive" plugin for a music bed, and a good teaching example of feedback-delay-network design. *Watchout:* the page says free "no strings attached" but does not state the commercial-output clause; assume it passes and record it as UNVERIFIED until the EULA is read.

**Kilohearts Essentials** — 34 free effects (Compressor, Limiter, Transient Shaper, Tape Stop, Trance Gate, 3-Band EQ, Reverb, Convolver-adjacent tools), free with an account, usable as plain plugins or as Snapins in a Kilohearts host. The teaching win is consistency: one visual language across 34 effects makes a "here is what a compressor does" segment easy to shoot. *Watchout:* the free tier is an account-gated licence, not a public-domain grant; the EULA's commercial-output clause was not read this run.

**Airwindows** — MIT, ~300 effect plugins, no installers, no copy protection, and a maintainer who publishes the DSP source with each release. The most licence-clean effects in this file: MIT code, nothing to negotiate. *Watchout:* the GitHub repo is read-only and publishes **no releases** — binaries come from airwindows.com, and the plugin names (Galactic, Verbity, Pressure5…) are not self-explanatory, so they need a crib sheet before they go on camera.

**iZotope free / Youlean / SPAN** — all three are proprietary freeware and all three are useful: iZotope for the "this is what a de-esser hears" demo, Youlean for a large on-screen LUFS meter the camera can read, SPAN for spectrum comparison. *Watchout:* none of the three was confirmed live this run — iZotope's free line-up changes, Youlean's free tier is limited relative to Pro, and Voxengo's current version and licence text were not opened. Gate all three behind Unverified 7–9 before they become load-bearing.

**What is genuinely missing from the free list:** a free, licence-clean **convolution reverb with good IRs** (the IRs are the licence problem, not the plugin) and a free **pitch/time tool** that does not sound worse than the DAW's own. Neither is a blocker; Reaper's ReaVerb plus CC0 IRs covers the first, and each DAW's native warping covers the second.

---

## 6. Session to mastered WAV: the cheapest repeatable path

Total marginal cost: **US$60** (Reaper), assuming FL/Ableton already owned and the free plugins above. Everything else is `pip install` and `winget`.

**Step 1 — compose where the instrument is.** FL for pattern-based electronic work; Ableton for sound design and anything that benefits from Max. Do not fight this: the composition DAW is chosen for speed, and it is allowed to be a GUI.

**Step 2 — export stems, once.** Both DAWs export per-track or per-bus stems from a dialog. This is the last human click in the music path, and it is acceptable because it happens once per episode, not once per revision.

**Step 3 — assemble and render in Reaper, headless.** A generator script writes `bed.rpp` and `stems.rpp` from the episode JSON (tempo, track list, item positions, gain). Then:
```
reaper.exe -renderproject music\bed.rpp
reaper.exe -renderproject music\stems.rpp
```
Output: 48 kHz/24-bit WAV, deterministic, no GUI. `-peaktest` first if the project is new.

**Step 4 — master. Three tools, three different jobs.**

| Tool | What it actually does | Use it for | Do **not** use it for |
|---|---|---|---|
| **Matchering 2.0** (GPL-3.0, verified from its LICENSE) | Matches target to a **reference** track on RMS, frequency response, peak and stereo width; ships as a Python library, a `matchering-cli`, a Docker image and a ComfyUI node; needs 4 GB RAM | Making a *music release* (the track from the episode) sit next to commercial records | The bed under narration — matching to a loud pop master is exactly wrong for dialogue |
| **Spotify `pedalboard`** (GPL-3.0, © 2021–2026 Spotify AB) | Runs a chain of built-in effects **and any VST3** from Python, with `load_plugin()`, releasing the GIL; Windows amd64 wheels, Python 3.10–3.15 | Reproducible master chains: the same TDR Nova + limiter settings applied by code, not by hand | Anything needing lookahead-heavy linear-phase work at scale |
| **FFmpeg `loudnorm`** (LGPL/GPL build) | EBU R128 normalisation with a two-pass mode driven by `measured_I`, `measured_LRA`, `measured_TP`, `measured_thresh`, `offset`, `linear` | Final platform delivery level and a true-peak ceiling | Creative mastering — it has no opinion about tone |

**The two-pass loudnorm, exactly.** Pass 1 measures and prints JSON; pass 2 feeds those numbers back so the gain is applied linearly:

```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1.0:LRA=9:print_format=json -f null -
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1.0:LRA=9:measured_I=-21.75:measured_TP=-18.06:measured_LRA=0.00:measured_thresh=-31.75:offset=-0.05:linear=true -ar 48000 -c:a pcm_s24le mix_master.wav
```

I ran the measurement pass on this machine against a 3-second 440 Hz tone (`ffmpeg -f lavfi -i sine=… -af loudnorm=…:print_format=json -f null -`) and it returned `input_i -21.75`, `input_tp -18.06`, `input_lra 0.00`, `input_thresh -31.75`, `output_i -13.95`, `target_offset -0.05`, `normalization_type "dynamic"`. Two things follow: the parameter names above are exact, and **the filter decides for itself whether a linear pass is possible** — it reported `dynamic` on a signal with no loudness range, so a pipeline must read `normalization_type` from pass 1 rather than assume linear.

**Step 5 — verify, then write `loudness.json`.** Never trust the encoder; measure the file that will ship. `ffmpeg -i master.wav -af ebur128=peak=true -f null -` gives integrated LUFS, LRA and true peak; parse it into the manifest with the target per platform (file 05 owns the platform targets).

**Step 6 — hand off.** `mix/master.wav` at 48 kHz/24-bit plus `loudness.json`. The bed is delivered 15–20 dB under the voice with the limiter catching peaks; the platform loudness target belongs on the *master*, not on the bed, so the two never fight.

**What this path deliberately avoids:** rendering in FL or Ableton (needs a human), mastering in a GUI (not reproducible), and any cloud mastering service (a per-minute cost and an upload of unreleased audio for a job three local tools do for free).

---

## 7. Sample and loop sourcing — the licence test, not the library list

The full survey of libraries, APIs and attribution automation belongs to **`research/06-assets.md`**. What belongs here is the rule that decides whether a loop can enter a session at all, because a bed built on a non-commercial loop pack contaminates every video that uses it.

| Class | Can it ship on a monetised video? | The trap in a DAW context |
|---|---|---|
| **CC0 / Public Domain** | Yes, no attribution obligation (keep provenance anyway) | Rare in "free pack" marketing; often mislabelled |
| **CC BY 4.0** | Yes, with TASL attribution in the description | Easy to lose track once the loop is inside a `.rpp`; the provenance record must be written at import, not at publish |
| **CC BY-NC / NC-SA** | **No** | The most common licence on "free loop pack" sites |
| **"Royalty-free for music"** | Usually yes for the *recording*, but check redistribution: you may not repackage the samples as a library | Fine for a video, **not** fine for a "here is the raw sample" A/B segment if the terms forbid standalone redistribution |
| **Demo/tutorial content inside a paid library** | Depends on the library's EULA | Showing a Kontakt/Serum preset browser on camera is usually fine; playing out an unmodified demo loop is often not |

Practical consequence for this pipeline: **the bed should be either (a) composed from scratch in FL/Ableton, or (b) assembled from CC0 sources with a `provenance.json` written at import.** Anything else needs a human licence read before the render. Composing from scratch is also the better teaching story — a tutorial that says "here is the loop I made" beats one that says "here is a loop I bought".

---

## 8. Making a session repeatable — and demoable on camera

A tutorial session has two jobs: it must sound right, and it must *show* the right thing at the right moment without the presenter hunting for a window. Both are solved by preparing the session before recording, not by editing afterwards.

| DAW | Template | Macro / action | Keyboard & MIDI | On-camera legibility |
|---|---|---|---|---|
| **FL Studio** | Save a `.flp` as a template with fixed track order, colour coding and a mixer layout | MIDI-controller Python scripts can chain operations and print **hint messages** into FL's hint bar | Controller scripts map hardware to any parameter; piano-roll scripts generate the material | Hint-bar messages are the cheapest on-screen caption in any DAW — use them for "step 3: low-pass at 800 Hz" |
| **Ableton Live 12** | Save the Set as the default template; one track per demo role | Max for Live devices for anything repeatable (randomisers, sequencers); AbletonOSC for external triggers | Key Map mode for one-key actions; MIDI map for knobs | `/live/view/set/selected_track` + `/live/view/set/selected_clip` let a script point the camera at the exact device |
| **REAPER** | Project templates (`.rpp`) + track templates; portable install keeps the whole config in one folder | ReaScript actions; `Main_OnCommand` for any built-in; `-batchconvert` for prep | Any action binds to a key, MIDI or OSC; `get_action_context()` reads the value | Screensets give fixed window layouts; OSC control surface gives a script full transport control |
| **Bitwig** | Project template | Java controller extension | Controller API | Only worth it if Bitwig becomes the teaching subject |

**The three things that actually break a shoot**, and their fixes:

1. **Window drift.** A plugin window opens at a different size each launch, and the camera framing changes mid-sentence. Fix: fixed screensets/layouts per DAW, and capture a *window*, not the desktop. (Capture mechanics are file 08's problem; the DAW-side fix is the saved layout.)
2. **Non-deterministic material.** A randomiser or an LFO-driven patch means take 2 does not match take 1, and the edit cannot cut between them. Fix: bake the random seed into the template — sequence the part, freeze it, and keep the generative version as a separate demo.
3. **Silent failure.** A MIDI controller is unplugged, a script errors, and the take is unusable but looks fine. Fix: a pre-roll check that plays 4 bars and reads the meter before the presenter speaks — automatable in Reaper via `-peaktest`, manual elsewhere.

**MIDI mapping is the CONTROL handoff.** This file specifies only the *mapping path* — MIDI learn, OSC, or a controller script — and defers the hardware choice, the button layout and the "reachable while talking" constraint to `research/08-capture.md`. The one rule worth stating here: **map one physical control per teaching point, not one per parameter.** A demo where the presenter turns a single macro and three things move is legible; a demo where they hunt for the right knob is not.

---

## 9. Tier consequences

DAWs are not a GPU workload. Every application in this file is CPU- and disk-bound, so the tier ladder changes almost nothing about *which* DAW you run and a great deal about *what runs alongside it*.

| Tier | What changes for this stage |
|---|---|
| **T0** (8 GB VRAM / 32 GB RAM) | All of it runs. The constraint is RAM and I/O, not VRAM: a 40-track mix with several convolution reverbs and a sampled instrument will page if Resolve and Chrome are also open. Workflow fix: bounce stems early, freeze instrument tracks before the mix. |
| **T1** (12–16 GB / 64 GB) | More headroom to keep a sampled instrument loaded while OBS and a browser run. Nothing in the DAW changes. |
| **T2** (24 GB / 64–128 GB) | The mix session, Resolve, OBS and a local model can coexist. This is the first tier where "render the bed while editing picture" stops being a scheduling problem. |
| **T3** (32 GB+ / 128 GB) | No practical ceiling for audio. The gain is concurrency, not quality. |
| **CPX** (integrated graphics) | Every DAW, every plugin and the whole master chain still run — audio is CPU work. Two exceptions: **VCV Rack** explicitly does not recommend integrated graphics, and **Vital**'s OpenGL UI will drop frames (the audio is unaffected). |

**8 GB honesty rule applied here:** there is no quantisation, offload or tiling story in this file because there is no model. The 8 GB constraint is real but it lands on *coexistence* (OBS + DAW + Resolve + browser at once), not on the DAW. Saying "the DAW needs 8 GB" would be false in both directions.

---

## 10. What I would actually install first on the 8 GB 3070

In this order, on day one:

1. **REAPER 7.86 — US$60.** Install portable, on `D:`, with the whole config in one folder. This is the render engine and the master bus, and it is the only purchase in the file. Budget the US$225 upgrade honestly once the channel's gross revenue crosses US$20,000.
2. **FL Studio** (owned) — keep exactly as it is. It is the composition DAW and the best on-camera piano roll.
3. **Ableton Live 12 Suite** (owned) — keep for Max and for LOM demos. Do not rebuild anything for Live 13 until 13 ships.
4. **Surge XT + Vital + Cardinal** — the three teaching synths. Surge for "here is what an oscillator is", Vital for wavetable/spectral work, Cardinal for modular without a second audio engine.
5. **TDR Nova + Valhalla Supermassive + Kilohearts Essentials** — the three teaching effects. Nova for EQ/dynamics, Supermassive for space, Kilohearts for the "one visual language across 34 effects" segment.
6. **Matchering + pedalboard + FFmpeg** — the master chain as code. `pip install matchering pedalboard`, plus an FFmpeg build on `PATH` (gyan.dev's build or a winget package — the winget id varies by repository, so confirm with `ffmpeg -version` rather than trusting a package name). Verify with the loudnorm measurement pass in §6.
7. **AbletonOSC** — MIT, five minutes to install, and it is what makes an Ableton demo scriptable rather than hand-driven.

**What I would not install yet, and why:** Bitwig (a third DAW to learn, for a controller API that does not render), Pro Tools (a subscription for a format nobody is sending you), Ardour (a good DAW whose Windows build is its weakest, and Reaper already owns the render slot), VCV Rack Free (Cardinal does the same job inside the DAW, without a second audio engine and without the dedicated-GPU requirement).

**The one thing I would drop from the naive plan:** using FL or Ableton as the render path. It is the obvious choice — they are owned, they are where the music is — and it is the choice that quietly reintroduces a human at 2 a.m. Compose there, render here.

**Biggest risk:** not a tool, a habit — building "automation" that is really a saved GUI state. FL's Patcher and Ableton's M4L both encourage it, because both are wonderful to demo and neither is addressable offline. The pipeline's rule should be: anything that must happen unattended has to be expressible as a `.rpp` plus a command line, or it does not count as automated.

---

## 11. What only becomes possible at 24–32 GB

Be honest about this: **if the channel only made music, 24 GB of VRAM would buy nothing at all.** Every DAW and every plugin here is CPU-bound, and the master chain runs on a laptop. The tier does not make the audio better; it makes the *studio* concurrent.

At **T2 (24 GB / 64 GB RAM)** three things change. First, the whole episode can be live at once — the mix session with its convolution reverbs, Resolve with the picture cut, OBS capturing, and a browser open for reference — without any of them paging. Second, sampled instruments stop being a scheduling problem: a full orchestral or drum-library template stays loaded while the rest of the pipeline runs, instead of being bounced to stems the moment Resolve opens. Third, and this is the real unlock, a local model from file 04 (stem separation, a music generator, an ASR pass) can run *while* the mix session is open, so "separate the stems, fix the bed, re-render" becomes one sitting rather than three.

At **T3 (32 GB+ / 128 GB)** nothing in the DAW changes again; the gain is that the concurrent set gets bigger and the render queue never waits for memory. The honest recommendation is therefore: **do not buy VRAM for the DAW.** Buy RAM (64 GB is the cheapest real upgrade on this path), and spend the GPU budget on the stages that actually need it — 01, 04 and 05.

The one genuine T2/T3 audio upgrade is GPU-accelerated *analysis* at scale (file 02's job, not this one): separating, transcribing and beat-tracking a whole episode's stems in seconds rather than minutes. That is worth a bigger card. Rendering a stereo bed at 48 kHz is not.

---

## Sources

All read 2026-12-05 unless stated.

| # | URL | Status |
|---|---|---|
| S1 | https://www.reaper.fm/purchase.php — version 7.86 (2026-11-05), US$60/ US$225, revenue test, upgrades through 8.99 | **VERIFIED** |
| S2 | https://www.reaper.fm/sdk/reascript/reascript.php — EEL2 / Lua 5.4 / Python 2.7–3.x, Python has no UI, MIDI/OSC binding via `get_action_context` | **VERIFIED** |
| S3 | https://github.com/ReaTeam/Doc/blob/master/REAPER-CLI.md — `-renderproject` "render project and exit", `-peaktest` (7.62), `-batchconvert` CONFIG block | **PROBABLE** — transcription of `reaper.exe -?`; Reaper not installed here, so not run |
| S4 | https://www.ableton.com/en/live/ — Live 12 current, Live 13 early 2027, Intro 16 tracks, Suite includes M4L | **VERIFIED** |
| S5 | https://www.ableton.com/en/shop/live/ — licence policy (1 user / 2 computers), rent-to-own terms | **VERIFIED** |
| S6 | https://www.ableton.com/en/shop/ — Max for Live USD 199 / USD 99 crossgrade | **VERIFIED** |
| S7 | https://github.com/ideoforms/AbletonOSC — MIT, Live 11+, port 11000/11001, remote-script install path, LOM address space | **VERIFIED** |
| S8 | https://github.com/bitwig/bitwig-extensions — MIT, Java, docs in-app under Help → Documentation → Developer Resources | **VERIFIED** |
| S9 | https://ardour.org/ — Ardour 9.10 current | **VERIFIED** |
| S10 | https://ardour.org/download — "Ardour is licensed under the GNU Public License v2", ready-to-run vs source | **VERIFIED** (licence); price **UNVERIFIED** |
| S11 | https://manual.ardour.org/scripting/ — Lua Scripting + Lua Bindings Class Reference | **VERIFIED** |
| S12 | https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll — `flpianoroll`, "not accessible in MIDI Controller Scripts" | **VERIFIED** |
| S13 | https://www.image-line.com/fl-studio/compare-editions/ — editions, "Lifetime FREE updates"; price cells client-rendered as `0` | **VERIFIED** for editions/updates; prices **UNVERIFIED** |
| S14 | https://surge-synthesizer.github.io/ — 2,800+ patches, 700+ wavetables, formats, 4 GB RAM, Win7+ | **VERIFIED** |
| S15 | https://github.com/surge-synthesizer/surge — "released … under GPL3", VST2 may not be redistributed | **VERIFIED** |
| S16 | https://github.com/DISTRHO/Cardinal — GPLv3+, no external modules, artwork CC0→CC-NC-ND, Rack Component Library CC-NC | **VERIFIED** |
| S17 | https://vcvrack.com/Rack — Rack 2 Free 2.6.6, Pro US$149 / from US$19/mo, dedicated-GPU requirement | **VERIFIED** |
| S18 | https://valhalladsp.com/shop/reverb/valhalla-supermassive/ — 5.0.0, updated 2025-11-26, 22 modes, free | **VERIFIED** |
| S19 | https://www.tokyodawn.net/tdr-nova/ — 2.2.3, free, Win/macOS/Linux, Resolve fix in changelog | **VERIFIED** |
| S20 | https://kilohearts.com/products/kilohearts_essentials — 34 free plugins, account required | **VERIFIED** |
| S21 | https://github.com/airwindows/airwindows — MIT, read-only, no releases published | **VERIFIED** |
| S22 | https://github.com/sergree/matchering + https://raw.githubusercontent.com/sergree/matchering/master/LICENSE — GPL-3.0, 4 GB RAM, CLI/ComfyUI/Docker | **VERIFIED** |
| S23 | https://github.com/spotify/pedalboard — GPL-3.0, © 2021–2026 Spotify AB, VST3 hosting, Windows amd64 | **VERIFIED** |
| S24 | Local runs on this machine: `ffmpeg -h filter=loudnorm` (parameters), a 3-second 440 Hz sine measurement pass returning `input_i`/`input_tp`/`target_offset`/`normalization_type`, and `ffmpeg -h filter=ebur128` confirming `peak` accepts `none`/`sample`/`true` | **VERIFIED (executed here)** |
| S25 | https://www.avid.com/pro-tools — Intro free, Artist $99, Studio $299, Ultimate $599 per year; Nov 3–29 2026 promo $79/$199/$399 | **VERIFIED** |
| S26 | https://www.audacityteam.org/ — "Audacity 4" is the current release, free and open source | **VERIFIED** (version family); licence text **UNVERIFIED** |
| S27 | https://tenacityaudio.org/ — features, Nyquist + Python named pipes; no version/date published | **VERIFIED** (site read); maintenance **UNVERIFIED** |
| S28 | https://vital.audio/ — features, OpenGL 3, Windows 10+, free/Plus/Pro tiers; **no licence page reachable** | **VERIFIED** for features; licence **UNVERIFIED** |
| S29 | https://trac.ffmpeg.org/wiki/AudioVolume — blocked by an Anubis proof-of-work wall on this run | **NOT READ** — loudnorm behaviour instead verified by running the filter (S24) |

---

## Unverified

Seventeen claims, each one a price, a version or a licence term I could not read on a primary page during this run:

1. **FL Studio** edition prices and the current version — `image-line.com` product pages are client-rendered; the compare table returned `0` for every edition and edition-detail rows came back as unrendered template placeholders.
2. **Ableton Live 12** Intro/Standard/Suite prices — the shop page carries no text prices.
3. **Bitwig Studio** price and current version — `bitwig.com/buy` renders prices client-side.
4. **Vital** commercial-use terms — no reachable FAQ or EULA page (`/faq` returns 404).
5. **Audacity** exact code licence (GPL-2.0-or-later is memory, not a page read).
6. **Tenacity** current version and maintenance status — no release date published on the landing page.
7. **iZotope** current free-plugin line-up.
8. **Youlean Loudness Meter** free-tier limits.
9. **Voxengo SPAN** version and licence text.
10. **Dexed** version and licence.
11. **Logic Pro** price.
12. **Ardour** ready-to-run binary price (the pay-what-you-want floor).
13. **ReaPack** and **SWS Extension** current versions.
14. **AbletonJS** licence.
15. **Valhalla Supermassive** commercial-output clause in the EULA.
16. **TDR Nova** commercial-output clause in the EULA.
17. **Kilohearts Essentials** commercial-output clause in the EULA.

Items 15–17 are the cheap ones to close and the ones most likely to bite: three free plugins on the teaching list whose "free" is a price, not a licence grant. Items 1–3 only matter if a second seat is ever bought. Item 4 is the one to settle before the first monetised video that uses Vital.

---

## Verdict

**Primary per owned slot.** MUSIC: FL Studio for pattern-based work, Ableton Live 12 Suite for sound design and Max — both already owned, both explicitly *not* the render path. MIX: a three-tool chain — Matchering when a reference is the right target, `pedalboard` when the chain must be code, FFmpeg `loudnorm` for the final platform level — glued by Reaper as the bus. EDIT (for audio only): Reaper 7.86 at US$60, because `-renderproject` plus a text `.rpp` is the only unattended render in the set.

**The one thing I would drop:** VCV Rack Free. Cardinal does the same teaching job inside the DAW, without a second audio engine, without a dedicated-GPU requirement, and without the module-licence lottery.

**Biggest risk:** mistaking a saved GUI state for automation. FL's Patcher and Ableton's Max for Live are the two most demo-friendly features in this file and neither is addressable offline; an "automated" music stage that still needs someone to click Export is a human in the loop with extra steps. Secondary risk: the three free plugins whose commercial-output clauses are unread (§5, items 15–17), and Vital's unresolved licence, which is the only one that could invalidate a finished video.

Unverified: 17 claims — FL prices/version; Ableton edition prices; Bitwig price/version; Vital licence; Audacity licence; Tenacity version; iZotope free line-up; Youlean limits; SPAN version/licence; Dexed version/licence; Logic price; Ardour binary price; ReaPack/SWS versions; AbletonJS licence; Valhalla/TDR/Kilohearts commercial-output clauses.
