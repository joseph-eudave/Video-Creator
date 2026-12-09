# 08 — Screen capture, tutorial recording and guided hardware control

**Run date:** 2026-12-06 · **Topic:** 08 of 09 · **Owns:** CAPTURE, CONTROL
**Contract:** `research/00-brief.md` v1.0 — slot names §3, entry shape §5, confidence labels §6, tier ladder §4.
**Version contradiction, stated here and again at the top of the verdict:** the ask says "OBS 31". `obsproject.com/download` read this run serves **OBS Studio 33.0.3, released 29 October** ([1] — the page prints no year; the site footer reads 2026). 31.1.1 survives only as the minimum OBS that Advanced Scene Switcher 1.36.1 will load into ([3]). Everything below is written for 33.0.3 with 31 as the compatibility floor.

---

## What this stage has to do

CAPTURE is the one stage that cannot be re-run cheaply. A render repeats; a take with a dropped frame, a clipped consonant or 80 ms of drift costs the operator a second performance. So the stage is judged on three things, and picture quality is third:

1. **Nothing is lost** — no dropped frames, no clipped audio, no file that a crash corrupts.
2. **The take is addressable** — every step has a timestamp that survives into the edit as a marker, not a note on paper.
3. **The rig is invisible** — the demoed application is the subject; OBS, the controller and the overlays must not appear in frame or steal the operator's attention while they talk.

CONTROL has a matching pair of jobs: a hand must find the key without looking, and a script must be able to press the same key. A device that satisfies only the first is a comfort; only the second is a test harness.

What this file does **not** own: the encode ladder and platform specs (05), the music bed and mix (03), the regenerated visual plates (01), and the orchestrator that runs any of it (09). Cross-references name the owning file.

---

## 1. The capture stack

OBS is the recorder because it is the only free tool that carries scene switching, six discrete audio tracks, a websocket API and a plugin ABI in one process. Every other row exists to remove exactly one of its weaknesses: no animated moves (Move Transition), no per-source second output (Source Record), no clean feed from another application (NDI), no proper keyer (Downstream Keyer), no virtual audio device (Banana, VB-Cable).

| Tool (version checked) | Slot | Licence (code / plugin) | Price today | min VRAM · tiers · T0 | The job it wins | Watchout | src |
|---|---|---|---|---|---|---|---|
| **OBS Studio 33.0.3** | CAPTURE, CONTROL | `GPL-2.0-or-later` / `n/a` | free | 0 · T0–T3, CPX · `fits` | The only free recorder with scene switching, six audio tracks, a websocket and a plugin ABI at once; recording and the review proxy are the same take. | Every plugin below is built against an OBS major; a 31-era build loading in 33 is a test, not an assumption. | [1] |
| **obs-websocket 5.x** (bundled since 28) | CAPTURE, CONTROL | `GPL-2.0` / `n/a` | free | 0 · all · `fits` | The automation surface — `StartRecord`, `StopRecord`, and `GetRecordStatus.outputDuration`, the only marker clock that cannot drift from the file. | Protocol 5 ≠ protocol 4; port 4455; a 4.x client fails silently, not loudly. | [2] |
| **Advanced Scene Switcher 1.36.1** | CAPTURE | `GPL-2.0` / `n/a` | free | 0 · all · `fits` | A rules engine without writing a plugin: switch scene on window focus, run a macro on hotkey, fire HTTP at a step boundary. | Requires OBS ≥ 31.1.1; macros are a GUI artefact — export and version them or the setup dies with the profile. | [3] |
| **Move Transition** | CAPTURE | `GPL-2.0` / `n/a` | free | 0 · all · `fits` | Animated move/resize between scene items — how a tutorial punches into one knob without an NLE round-trip. | Scaling a 1080p capture 1.6× is soft: capture 1440p if you plan to punch in. Version and licence UNVERIFIED. | — |
| **Source Record** | CAPTURE | `GPL-2.0` / `n/a` | free | 0 · all · `fits` | Records one source to its own file at its own resolution — clean TD plate and 1080×1920 take from the same performance. | A second encoder session; on 8 GB make it x264 `ultrafast`, not a second NVENC. Version and licence UNVERIFIED. | — |
| **DistroAV** (NDI, formerly obs-ndi) | CAPTURE | `GPL-2.0` code / NDI runtime `proprietary: Vizrt NDI SDK` | free | 0 · all · `fits` | Clean feed from TouchDesigner, Resolve or Blender with no window capture, no cursor and no second monitor. | NDI on loopback still encodes: 1080p60 SpeedHQ is roughly 100–150 Mbps and costs CPU. Version, licence and runtime bundling UNVERIFIED. | — |
| **Downstream Keyer** | CAPTURE | `GPL-2.0` / `n/a` | free | 0 · all · `fits` | A real DSK with fade, for the step chip and take number that make a review pass watchable at 2× speed. | It burns into the file it keys: put it on the review output, never on the master. Version and licence UNVERIFIED. | — |
| **FFmpeg** (`gdigrab`, `ddagrab`) | CAPTURE | `LGPL-2.1-or-later`, `GPL-2.0` if built `--enable-gpl` / `n/a` | free | 0 · all · `fits` | The headless path: capture with no GUI, and grab one frame at an exact timestamp for step documentation. | `gdigrab` is CPU-bound and loses GPU-composited windows; `ddagrab` is full-desktop only and needs `hwdownload` before any software encoder. Version UNVERIFIED. | — |
| **ShareX** | CAPTURE | `GPL-3.0` / `n/a` | free | 0 · all · `fits` | Stills, ten-second clips, GIFs and OCR for thumbnails and step docs — the capture tool you use forty times an episode. | No multi-track audio and no scene model: it is not the session recorder. Version UNVERIFIED. | — |
| **VoiceMeeter Banana 2.1.3.0** | CAPTURE | `proprietary: VB-Audio donationware` / `n/a` | free to use; licence invited after 30 days — "free to use with all functions available (except optional features)" ([7]) | 0 · all · `fits` | 3 physical + 2 virtual I/O and 5 buses, with the virtual ASIO clocked from output A1 — one clock domain for DAW, mic and OBS. | The whole engine runs at A1's sample rate: a 44.1 kHz project on a 48 kHz A1 is resampled silently. | [7] |
| **VB-Cable** | CAPTURE | `proprietary: VB-Audio donationware` / `n/a` | free | 0 · all · `fits` | One stereo virtual cable for the routes Banana's buses do not cover (browser into OBS, OBS monitor into a call). | One client per side and no mixing; using it for the DAW path adds a second resampler. Licence text UNVERIFIED. | [7] |

**Settings that matter more than the plugin list**, in the order they bite:

- **Canvas 1920×1080 at 60 fps** for delivery; canvas 2560×1440 when the episode will punch in (Move Transition, or a Resolve zoom), because scaling down is sharp and scaling up is not.
- **Advanced output, NVENC HEVC, CQP 18–20, preset P5, look-ahead off, psycho-visual tuning on, two B-frames, multipass off.** On a 3070 this is a dedicated-silicon encode; the GPU cost is the compositor pass, not the encoder. AV1 encode is Ada-and-later — the 3070 cannot do it, so HEVC is the ceiling.
- **Record MKV, remux after** (`ffmpeg -i take.mkv -c copy take.mp4`): an MKV survives a crash with the moov atom missing, an MP4 does not.
- **Three audio tracks, 48 kHz**: 1 = mic, 2 = DAW/virtual bus, 3 = spare (game, NDI, phone). OBS mixes them into the file and hands them to MIX (03) separately; a single mixed track cannot be repaired.
- **Colour tagged at capture**: Rec.709, limited range, or Resolve will import washed out and someone will "fix" it in the grade.

---

## 2. Screen-capture APIs: what actually grabs pixels

| API | What it can grab | Cost at 1080p60 | Use it for | Fails when |
|---|---|---|---|---|
| **Windows Graphics Capture** (Win10 1903+) | One window or one monitor, GPU-composited, cursor optional | One extra composition pass; the cheapest correct path | Every window capture in OBS ("Window Capture → Windows 10 (1903 and up)") | The app draws with a protected overlay, or the OS is Win10 where the capture border is always drawn |
| **DXGI Desktop Duplication** (Win8+) | A whole output only | Lowest CPU of all; a straight GPU copy | Full-screen demos, TD in exclusive fullscreen | Mode change, HDR toggle, hybrid-GPU laptop, or a resolution switch mid-take kills the stream |
| **BitBlt / GDI** | Window content as the window manager sees it | High CPU, low fidelity | Fifteen-year-old Win32 utilities with no GPU surface | Anything Chromium, Electron, Unity, Unreal, TD or Blender — returns black |
| **`ddagrab`** (FFmpeg, D3D11) | Whole desktop, GPU frames | Near-zero copy, then `hwdownload` | Headless capture on a machine with no OBS, and CI smoke tests | Wants full desktop; frames must be downloaded before libx264 |
| **`gdigrab`** (FFmpeg) | Desktop or a window title | CPU-bound; drops frames under load | Last-resort capture, single-frame grabs | GPU-composited windows; sustained 60 fps |
| **ScreenCaptureKit** (macOS 12.3+) | Window or display, with audio | Native, low | The only modern macOS path; OBS uses it | Not Windows — listed because the brief's slot vocabulary names it |
| **`avfoundation`** (FFmpeg, macOS) | Screen index or device | Moderate | Scripted capture on a Mac | No per-window targeting; superseded by SCK |

The rule is one line: **WGC for windows, DXGI for the desktop, `ddagrab` when there is no OBS, BitBlt never.** OBS's method menu renames all of them, which is why operators think they are choosing a "capture card" when they are choosing an API.

---

## 3. Audio for a DAW demo: one clock or it drifts

```
mic ──XLR──▶ interface in 1 ──WASAPI──────────────────────────▶ OBS track 1

FL / Ableton ──ASIO (VoiceMeeter VAIO)──▶ Banana strip 1 ──B1──▶ "VoiceMeeter Output" ──▶ OBS track 2
                                              └──A1──▶ interface out ──▶ monitors
```

Both paths land on the same hardware clock: the mic's WASAPI stream and Banana's A1 both run on the interface's crystal, so they cannot drift apart — only offset by their buffers.

The rule that makes this work is on VB-Audio's own page: the virtual ASIO's sample rate and buffering are **given by main output A1** ([7]). Set A1 to the interface at 48 kHz and the DAW, the monitor path and the stream OBS captures all live in the interface's clock domain.

- **Drift needs two clocks; offset needs two buffers.** A 20-minute take with a USB mic on its own crystal and an interface on another drifts by roughly 50–120 ppm — 60–145 ms, which is visible on a mouth at 60 fps and unfixable by nudging. A single clock with two buffer paths gives a constant offset of 0–40 ms, which one measured value removes.
- So: **never mix a USB mic with an interface in a long take.** Mic on the interface, or accept the drift.
- **Measure the offset once per configuration** with a slate: two frames of white plus a 1 kHz beep at the head of the take. OBS's per-source sync offset takes the measured value; the beep also lets the edit align by waveform when the offset changes mid-project.
- **Record the DAW multitrack separately anyway.** OBS's track 2 is the sync reference, not the master. If the virtual device glitches, the performance still exists as 48 kHz/24-bit stems (03).
- **Do not put OBS's own monitor on the same bus you are capturing** — that is a feedback loop with a 20 ms delay, and it will be discovered live.

**ASIO4ALL** — `proprietary` freeware, closed source, version UNVERIFIED; slot: none (a driver shim, not a capture tool); price free; Windows only; 0 VRAM · all tiers · `fits`. Its one legitimate job is making a consumer onboard codec look like ASIO to a DAW when there is no interface. On this machine, with an interface present, it is the wrong tool: it inserts a WDM→ASIO stage, two applications then fight for one device, and the "always resample" option silently resamples the project. Use the interface's own ASIO driver; use VoiceMeeter's virtual ASIO when the DAW and OBS must share.

---

## 4. One session, three applications, 8 GB

The failure mode is not "OBS is slow". It is that a GPU-accelerated application asks for more VRAM than exists, Windows starts paging surfaces over PCIe, every GPU client stalls — including OBS's compositor — and OBS reports **rendering lag**, not encoding lag. Dropped frames with an idle encoder is the signature of contention, and the fix is scheduling, not bitrate.

| Process | Working set at 1080p60 — PROBABLE, not measured on this machine | Note |
|---|---|---|
| Windows desktop + Chrome (8 tabs) | 1.2–1.8 GB | The browser is usually the largest single consumer and the one nobody counts |
| OBS 33, one WGC source, NVENC HEVC, 3 tracks | 0.5–0.8 GB | Encoder is dedicated silicon; the buffers are the cost |
| TouchDesigner, modest network, 1080p TOPs | 0.8–1.6 GB | Grows with every movie file and every 4K TOP |
| Blender 4.x EEVEE viewport, mid scene | 1.5–2.5 GB | EEVEE Next is greedier than EEVEE Legacy |
| Blender Cycles + OptiX, 1080p | 2.5–5 GB and unbounded | Grows with textures, not with samples |

TD + OBS + browser is already 2.5–4.2 GB of 8. One Cycles render then takes the rest and pages. Hence the only rule that survives contact: **one GPU-heavy application at a time, and OBS is always one of them.**

| Pass | What runs | OBS state | Why this order |
|---|---|---|---|
| A | TouchDesigner realtime | Recording, NVENC HEVC, 1440p canvas if punching in | TD is the most latency-sensitive; record it on a clean GPU |
| B | Blender, EEVEE viewport only, Cycles off | Recording, same settings | EEVEE is a raster viewport; it coexists with OBS at 1080p |
| C | FL Studio / Ableton demo | Recording, GPU idle | Audio-critical pass gets the quiet machine; latency spikes are audible, not visible |
| D | Cycles or any headless render | **Stopped** | `blender -b file.blend -f 12` after the take; present the result as a movie file in the next take, never live |

Also: **display at 60 Hz for the session.** Capturing a 144 Hz panel at 60 fps produces judder that looks like dropped frames and is not. **NVMe for the record path** — 1080p60 HEVC CQP 20 is 40–80 Mbps, trivial; ProRes 422 HQ is ~220 Mbps and still fine, but a SATA drive plus a Windows update is not.

**CPX degradation:** OBS survives (x264 `ultrafast`, 1080p30, one audio track), ShareX survives, Banana survives, FFmpeg `gdigrab` survives at 30 fps. TouchDesigner and Blender do not run on integrated graphics at any quality worth recording, so the CPX episode is a DAW + talking-head episode (substitute per 01).

---

## 5. Where Camtasia and ScreenFlow still beat free

| Tool | Platform | What it genuinely does better | Why it still loses here |
|---|---|---|---|
| **Camtasia** (`proprietary: TechSmith EULA`, perpetual or subscription, price UNVERIFIED) | Windows, macOS | One app from record to publish; automatic zoom-on-click, cursor smoothing, callouts, and a timeline a non-editor finishes | No scripting, no headless render, a project format nothing else reads, and the pipeline needs `markers.json` and an OTIO spine (05), not a `.trec` |
| **ScreenFlow** (`proprietary: Telestream EULA`, macOS only, price UNVERIFIED) | macOS only | The same, with better multi-track and iOS capture | It does not run on Windows at all — not a candidate |
| **Free substitute** | — | OBS + Move Transition + Resolve | Costs one afternoon of scene setup, and produces files the rest of the pipeline can read |

Two of Camtasia's features are worth stealing rather than buying, and both are reproducible from telemetry the machine already emits: **zoom-on-click** (log cursor position and button events with `pynput`, convert to keyframed Transform in Resolve/Fusion) and **cursor smoothing** (same log, a moving average, then a Transform path). That is §7 and §8's job, and it costs nothing but an afternoon.

---

## 6. Controllers: what each one can actually bind

Binding classes, used as the cell alphabet. The letter is the **kind** of path, not its completeness:

- **V** — vendor first-party profile or plugin, ships with the device software.
- **S** — scripted bridge: a Companion module, Resolve's scripting API, OSC, or a WebSocket.
- **N** — native host control-surface support with a dedicated script.
- **L** — MIDI learn / MIDI map inside the host.
- **K** — keystrokes only: the device sends a hotkey and the host maps it.
- **–** — no path worth using.

### 6.1 Pointer-class devices

| Device | OBS | Resolve | AE | FL | Ableton | TD | Price today |
|---|---|---|---|---|---|---|---|
| **Stream Deck** MK.2 / XL / + XL / Neo | **V** — Elgato's own OBS plugin ([4]); scenes, sources, filters, audio, record | **S** — Companion module over Resolve's scripting API | **K** — hotkeys; parameters only via a UXP panel listening on a socket | **K** | **K** — Ableton Key Map | **S** — Companion generic OSC into an OSC In CHOP | MK.2 **US$119.99**, XL **US$199.00**, Neo **US$99.99**, + XL **US$349.99** ([5]) |
| **Stream Deck Studio** | **V** | **S** | **K** | **K** | **K** | **S** | UNVERIFIED |
| **Loupedeck** / Logitech MX Creative Console | **K** | **K** | **V** — Adobe-native plugin | **K** | **K** | **–** | UNVERIFIED |
| **TourBox Elite** | **K** | **K** | **V** — Adobe preset set | **K** | **K** | **–** | UNVERIFIED |
| **ShuttlePRO v2** | **K** | **V** — per-app preset, jog/shuttle | **K** | **–** | **K** | **–** | UNVERIFIED |
| **SpaceMouse** | **–** | **K** | **–** | **–** | **–** | **K** — 3D viewport navigation | UNVERIFIED |
| **Monogram Creative Console** | **K** | **S** — via its own plugin set, module coverage UNVERIFIED | **V** | **K** | **K** | **–** | UNVERIFIED |

### 6.2 MIDI-class devices

All of these bind through the host's MIDI implementation, so the same device can be **N** in one app and **L** in another. The column that decides a purchase is not the device, it is which host has a script for it.

| Device | OBS | Resolve | AE | FL | Ableton | TD | Price today |
|---|---|---|---|---|---|---|---|
| **Launchpad X / Mini** | – | – | – | **L** | **N** | **L** | UNVERIFIED |
| **Launch Control XL** | – | – | – | **L** | **N** | **L** | UNVERIFIED |
| **APC40 mkII** | – | – | – | **L** | **N** | **L** | UNVERIFIED |
| **APC64** | – | – | – | **L** | **N** | **L** | UNVERIFIED |
| **MPK mini** | – | – | – | **L** | **L** | **L** | UNVERIFIED |
| **Faderport** (2 / 8 / 16) | – | **L** — Mackie/HUI mode | – | **L** | **L** | – | UNVERIFIED |
| **X-Touch / X-Touch Compact** | **S** — via Companion | **L** — Mackie mode | – | **L** | **L** | – | UNVERIFIED |
| **Push 3** | – | – | – | – | **N** — Live only; standalone mode is not a control surface | – | UNVERIFIED |
| **nanoKONTROL2** | – | – | – | **L** | **N** | **L** | UNVERIFIED |
| **BeatStep** | – | – | – | **L** | **L** | **L** | UNVERIFIED |

**The binding layer that makes the cheap column work: Bitfocus Companion** — open source (the licence id was not on the page read; the page states "Free and open source!" and "Companion will always stay free", [6]), "brand agnostic", version UNVERIFIED, price free, Windows/macOS/Linux, 0 VRAM · all tiers · `fits`. It turns Stream Deck, Loupedeck, X-Touch and a browser into one button surface, and it ships a web-button page, so a phone or a tablet is a free extra panel. Its one architectural cost: it is a second application that must be running, with its own version to pin.

Two mechanical facts that decide layouts more than any spec sheet:

- **A Stream Deck key is a HID keystroke unless a plugin owns it.** Plugins are Node.js against Elgato's SDK, which is why every third-party integration is a small local server. That is why Stream Deck is **V** in OBS and **K** everywhere else — and why AHK (§7), not the Elgato app, is where the interesting bindings live.
- **AE has no live control-surface API.** ExtendScript runs a script and exits; a UXP panel can hold a socket open and set any property by match-name. Without that panel, every AE binding is a shortcut you could have pressed anyway.

---

## 7. Automation

| Tool | Licence | Binding it gives you | Use it for | Don't use it for |
|---|---|---|---|---|
| **AutoHotkey v2** | `GPL-2.0` | Global hotkeys, window control, `SendInput`, COM/UIA, local HTTP | The marker hotkey, one-key scene+app choreography, per-app autostart | Anything that must work while a game has raw input focus |
| **AutoIt** | `proprietary: freeware`, closed | Same class, older, `ControlClick` on Win32 controls | Only if you inherit scripts | New work — AHK v2 is the better-maintained of the two |
| **pyautogui** | `BSD-3-Clause` | Blind clicks at coordinates, screenshots | Smoke tests on your own UI | Demos: one moved window and it clicks the wrong thing |
| **pynput** | `LGPL-3.0` | Global input listeners with timestamps | The telemetry source for zoom-on-click and cursor smoothing | Anything latency-critical |
| **Playwright** | `Apache-2.0` | Real browser automation, built-in `recordVideo` | Web-app demos, deterministic and re-recordable | Desktop apps |
| **n8n** | `Sustainable Use License` (source-available, not OSI) | HTTP/webhook graphs | — | This pipeline: the runner in 09 already does it, with fewer moving parts |

The marker hotkey has to survive the case where the foreground app has keyboard focus and OBS does not. That is why it is an AHK global hotkey that posts to a local endpoint, not a Stream Deck key that depends on a profile being active:

```ahk
; marker.ahk — Ctrl+Alt+M. The bridge owns the OBS clock; AHK only says "now".
#Requires AutoHotkey v2.0
^!m:: {
    req := ComObject("WinHttp.WinHttpRequest.5.1")
    req.Open("POST", "http://127.0.0.1:9999/marker", false)
    req.Send("")
    ToolTip("marker " (req.Status = 204 ? "ok" : req.Status))
    SetTimer(() => ToolTip(), -800)
}
```

Not executed in this session (no Windows desktop and no OBS here); the JSON half of the chain is the part that was checked, in §9.

---

## 8. On-screen clarity

| Need | Free answer | Licence | Caveat |
|---|---|---|---|
| Pointer visibility | Windows Accessibility → pointer size 3, inverted colour; then OBS captures the cursor | OS setting | Do this before anything else; it fixes 60% of "I can't see where you're clicking" |
| Zoom and annotation | **ZoomIt** (Sysinternals) | `proprietary: Microsoft freeware` | It zooms the *live desktop*, so the recording sees it — which is what you want |
| Keystroke overlay | **Carnac** | `MIT` (UNVERIFIED) | .NET, Windows only, unmaintained but stable |
| Click ripple | ~40 lines of AHK v2 + a layered click-through window, fed by `pynput` | your code | No maintained free product does this on Windows; every polished option is paid |
| Zoom-pan on click | `pynput` log → keyframes in Resolve/Fusion | your code | The paid feature from §5, reproduced from telemetry |
| Step documentation | The marker system in §9 + `ffmpeg -ss <t_in> -frames:v 1` | free | Scribe and Tango are per-seat web services that produce numbered steps; `markers.json` already *is* the step list, and the still is one FFmpeg call |

The honest ordering: pointer size and ZoomIt first (ten minutes, zero risk), Carnac second, and the ripple overlay only if the channel's look depends on it.

---

## 9. The marker system: hotkey → JSON → Resolve markers → rough cut

Four moves, each one a file on disk:

1. **Hotkey** — Ctrl+Alt+M (AHK, §7) POSTs to `127.0.0.1:9999/marker`. A Python bridge holding an obs-websocket connection calls `GetRecordStatus` and takes `outputDuration`, which is milliseconds since recording started — the only clock guaranteed to match the file.
2. **Append JSONL** — one line per press, flushed immediately, so a crash loses at most one marker.
3. **Resolve to `markers.json`** — derive `t_out` from the next marker (or the file duration), convert to frames, sort, validate.
4. **Import** — `timeline.AddMarker(frameId, color, name, note, duration)` per marker (signature PROBABLE), then one OTIO timeline with a clip per step, trimmed on `t_in`/`t_out` with 0.5 s handles, for the EDIT stage (05).

```json
{
  "schema_version": "1.0",
  "generated_by": "obs-marker-bridge 0.1.0",
  "capture": {
    "file": "capture/2026-12-06_fl-sidechain.mkv",
    "fps": 60,
    "record_start_utc": "2026-12-06T14:02:11Z",
    "audio_tracks": { "1": "mic", "2": "voicemeeter_b1" }
  },
  "timeline": { "t_zero": 0.0, "start_frame": 0, "fps": 60 },
  "markers": [
    { "step_id": "s03", "t_in": 412.352, "t_out": 468.019, "frame_in": 24741, "frame_out": 28081,
      "title": "Sidechain: kick into compressor", "kind": "step", "app": "FL Studio",
      "scene": "FL-Full", "take": 2, "color": "Blue", "note": "cursor visible, keep",
      "source": "obs-websocket.GetRecordStatus.outputDuration" },
    { "step_id": "s04", "t_in": 468.019, "t_out": 529.877, "frame_in": 28081, "frame_out": 31793,
      "title": "Ratio and attack", "kind": "step", "app": "FL Studio",
      "scene": "FL-Zoom", "take": 1, "color": "Green", "note": "",
      "source": "obs-websocket.GetRecordStatus.outputDuration" }
  ]
}
```

Rules that keep it honest: `t_zero` names the capture time that maps to timeline frame 0, so `frame = start_frame + round((t - t_zero) * fps)` is unambiguous when the edit starts somewhere other than 00:00; `t_out` is derived, never typed; duration is `round(t_out - t_in, 3)` and never accumulated (float noise: 55.66700000000003).

One free upgrade worth taking: Advanced Scene Switcher 1.33.1 added "the option to add a new recording chapter" ([3]), which writes chapters into the MKV itself. `ffprobe -show_chapters` then reads them back, so the DELIVER stage (05) gets its YouTube chapter list from the recording rather than from a second pass over `markers.json`.

**Check run in this session** (Python 3.13.15, a 14-line script piped to `python -`): built three markers, derived `t_out` from the next `t_in`, converted at 60 fps, re-parsed the JSON, and asserted `t_out > t_in` and integer frames. Output: `OK roundtrip+monotonic+int-frames`, with frames 24741 / 28081 / 31793 / 36600. The Resolve call itself was **not** run — no Resolve in this session — so the `AddMarker` signature and the eight colour names stay PROBABLE.

---

## 10. Alternatives considered and rejected

| Tool | Licence / price | Why not |
|---|---|---|
| **VokoscreenNG** | `GPL-3.0` (UNVERIFIED), free | Linux-first (X11/Wayland/PipeWire); no plugin ABI, no multi-track audio, no scene model. On Windows it is a worse ShareX. |
| **Aitum Vertical Canvas** | proprietary, price UNVERIFIED | A second OBS scene collection at 1080×1920 does the same with zero plugin risk; the plugin only wins if you refuse to switch collections mid-take. |
| **Camtasia** | proprietary, price UNVERIFIED | §5: no scripting, no headless render, a project format nothing else reads. |
| **ScreenFlow** | proprietary, macOS only | Does not run on this machine. |
| **Two OBS instances** | free | Two NVENC sessions, two audio engines, one GPU — the second instance is what turns rendering lag into dropped frames. One canvas per session, reframe in the edit. |

---

## Sources read this run (2026-12-06)

| # | URL | What it established |
|---|---|---|
| [1] | https://obsproject.com/download | OBS Studio **33.0.3**, released 29 October (year not printed; footer reads 2026); Windows 10/11 |
| [2] | https://github.com/obsproject/obs-websocket/releases | protocol 5 is not 4.x; default port 4455; bundled from OBS 28 |
| [3] | https://github.com/WarmUpTill/SceneSwitcher/releases | Advanced Scene Switcher **1.36.1**; "The minimum supported OBS version is OBS 31.1.1"; 1.33.1 added "a new recording chapter" |
| [4] | https://www.elgato.com/us/en/p/stream-deck-mk2-black | 15 LCD keys; OBS among the integrated apps; no price anywhere in the page text |
| [5] | https://www.sweetwater.com/store/detail/StreamDeckMK2--elgato-stream-deck-mk2 | MK.2 **$119.99**, XL **$199.00**, Neo **$99.99**, + XL **$349.99** |
| [6] | https://bitfocus.io/companion | "Free and open source!", "Companion will always stay free", "brand agnostic"; triggers via OSC/TCP/UDP/HTTP/WebSocket/ArtNet; built-in web buttons |
| [7] | https://vb-audio.com/Voicemeeter/banana.htm | Banana **2.1.3.0** (SEP 2026); donationware, "free to use with all functions available (except optional features)", licence invited after 30 days; 3 physical + 2 virtual I/O, 5 buses; virtual ASIO "configuration is given by Main Output A1" |

Attempted and failed: `https://www.elgato.com/us/en/shop/stream-deck` returned no content (client-rendered); no figure in this file comes from it. Confidence per row above follows §6: the rows citing [1], [2], [3], [5], [7] are VERIFIED for the specific fact quoted; every row whose `watchout` says UNVERIFIED has that in place of a `confidence` field, and the `last_release`/`maintained` pair is compressed into the same cell.

---

## Unverified

1. Move Transition — current version and maintenance.
2. Source Record — current version and OBS 33 compatibility.
3. DistroAV — version, and whether the installer bundles the NDI runtime.
4. Downstream Keyer — version and maintenance.
5. FFmpeg — exact version, and the `ddagrab` option names.
6. ShareX — current version.
7. VB-Cable — its own licence text (donationware inferred from VB-Audio's model, not from the cable's page).
8. ASIO4ALL — version and licence terms.
9. VokoscreenNG — version and code licence; Carnac — licence and maintenance.
10. Stream Deck Studio — price and availability.
11. Loupedeck / Logitech MX Creative Console — whether Loupedeck-branded hardware is still sold, and the price.
12. Controller prices for TourBox, ShuttlePRO v2, SpaceMouse, Monogram, Launchpad, Launch Control XL, APC40 mkII, APC64, MPK mini, Faderport, X-Touch, Push 3, nanoKONTROL2, BeatStep — one group, none read this run.
13. Camtasia and ScreenFlow — price and current version.
14. Aitum Vertical — price and licence.
15. §4 working-set figures — PROBABLE inference from vendor behaviour, **not measured on this machine**.
16. Controller matrix cells marked as first-party (**V**) for Loupedeck, TourBox, Monogram and ShuttlePRO — assumed from their published preset lists, not re-read.
17. Whether Advanced Scene Switcher 1.36.1 and the other 31-era plugins load unchanged into OBS 33.0.3.

---

## Verdict

**The version contradiction, one line, as the brief requires it here:** the ask says OBS 31, the vendor page read this run says 33.0.3 ([1]); 31.1.1 is only Advanced Scene Switcher's floor ([3]).

**CAPTURE: OBS Studio 33.0.3 + obs-websocket 5 + Advanced Scene Switcher, with VoiceMeeter Banana 2.1.3.0 on the audio path.** Free, GPL throughout except Banana's donationware, and the only combination that keeps six audio tracks, a scene model and a scriptable clock in one process. FFmpeg is the headless fallback, not the recorder; ShareX is for stills. The audio rule that matters more than any tool choice: one clock domain, and the DAW's multitrack recorded separately from the capture.

**CONTROL: the cheapest setup that pays for itself is a Stream Deck MK.2 at US$119.99 ([5]) plus Bitfocus Companion (free, [6]) plus AutoHotkey v2 (free).** Fifteen keys buy OBS natively, Resolve through Companion's scripting bridge, and everything else through keystrokes — and it replaces the second person who would otherwise call scenes, punch markers and mute the mic while you talk. One saved re-record of a 12-minute take is roughly 40 minutes of studio time, which is the whole purchase price.

**The upgrade, and only this one:** Stream Deck XL at US$199.00 ([5]) once 15 keys force profile-switching mid-sentence, plus one MIDI fader surface — Launch Control XL for an Ableton-first episode, Faderport or X-Touch for Mackie/HUI across FL and Resolve — when a fader ride has to be performed on camera rather than drawn. Nothing above that: Stream Deck Studio, Loupedeck, TourBox and Monogram each add a dial or a footprint, but none of them adds a binding path that Stream Deck + Companion does not already have, and the money is better spent on the second NVMe that makes the record path safe.

**The one thing I would drop:** Downstream Keyer on the master. Burned step chips look like a solution to "where am I in the video" and become an unremovable layer in every vertical reframe; keep it on the review proxy.

**Biggest risk:** the plugin-to-OBS version chain. Five of the eleven stack rows are third-party binaries built against a particular OBS major, the ask's own "OBS 31" is already two majors behind the download page, and a plugin that fails to load is discovered on the day of a record, not before it. Pin OBS, export every Advanced Scene Switcher macro, and rehearse the full stack once per upgrade — that rehearsal is the only check that matters here and it was not run in this session.

**T0 disposition across the file:** every CAPTURE row is `fits` at 0 GB VRAM; CONTROLS are `fits`; the §4 scheduling rule exists precisely because the 8 GB card is the binding constraint, not the software. On CPX, OBS, ShareX, Banana and `gdigrab` survive at 1080p30 and the TD/Blender episodes do not.

Unverified: 17 claims — plugin versions 1–4, 6, 9; FFmpeg 5; VB-Cable/ASIO4ALL licences 7–8; Stream Deck Studio 10; Loupedeck status 11; 14 controller prices 12; Camtasia/ScreenFlow 13; Aitum 14; VRAM working sets 15; vendor-profile cells 16; 33.0.3 plugin load 17.
