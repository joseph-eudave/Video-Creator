# Capture and control

## 1. The stack

| Layer | Choice | Why |
|---|---|---|
| Recorder | OBS Studio 33.0.3 | Six audio tracks, scene model, scriptable clock in one process |
| Remote control | obs-websocket 5 | Every action below is a websocket call |
| Automation | Advanced Scene Switcher | Macros exported to `capture/macros/*.json`; version them |
| Audio routing | VoiceMeeter Banana | ASIO strip for the DAW, hardware in, virtual cable to OBS |
| Controller | Stream Deck MK.2 + Bitfocus Companion + AutoHotkey v2 | US$119.99 buys the whole binding surface |
| Fallback recorder | FFmpeg `ddagrab` (Win 8+) / `gdigrab` | Headless, no plugin chain to break |

Pin OBS. Five of the eleven stack components are third-party binaries built against a major version, and a plugin that fails to load is discovered on recording day. Rehearse the whole stack once per upgrade — that rehearsal is the only check that matters.

## 2. Audio routing

```
mic ─────────────► strip 1 ─┐
DAW (ASIO) ──────► strip 2 ─┼─► B1 (virtual cable) ─► OBS "Aux"
system ──────────► strip 3 ─┘
DAW master ──────► track 1 (recorded inside the DAW, 48k/24)
```

**One clock domain.** The DAW renders its own multitrack; OBS records the same performance through the virtual cable. Align them with a clap at the head of the take, then verify with the waveform. Never trust that two clocks started together.

**The 8 GB schedule.** Capture the demo with OBS and nothing else GPU-heavy open. Render procedural visuals afterwards. A Blender render during a TouchDesigner capture produces dropped frames that no amount of editing fixes.

## 3. Controller map

| Key | Action | Implementation |
|---|---|---|
| 1 | scene CAM | websocket `SetCurrentProgramScene` |
| 2 | scene DAW | same |
| 3 | scene BLENDER | same |
| 4 | scene TD | same |
| 5 | record start/stop | websocket `StartRecord` / `StopRecord` |
| 6 | **step marker** | AHK appends `{"t_s":…,"kind":"step","label":"…"}` |
| 7 | **retake marker** | same, `kind:"retake"` |
| 8 | mute mic | websocket `SetInputMute` |
| 9 | punch-in zoom | Companion page 2 → Resolve |
| 10 | save + version comp | keystroke to AE/Blender |
| 11 | DAW transport | MIDI CC or keystroke |
| 12 | screenshot still | OBS screenshot source |

**Buy order:** Stream Deck MK.2 (US$119.99) → Stream Deck XL (US$199) when 15 keys force profile switching → one fader surface (Launch Control XL for Ableton-first, Faderport/X-Touch for Mackie/HUI across FL and Resolve) only when a fader must be performed on camera. Loupedeck, TourBox, Monogram and Stream Deck Studio add footprint, not bindings.

## 4. Marker protocol

```json
{"version":"1.0","session":"2026-12-05-resolve","fps":60,
 "markers":[{"t_s":12.34,"kind":"step","label":"open Fairlight","scene":"daw"},
            {"t_s":45.10,"kind":"retake","label":"fumbled the click"}]}
```

- `step` → OTIO marker + chapter. Label becomes the chapter title, so chapters and steps are one list.
- `retake` → trims from that timestamp to the next `step`.
- `chapter` → forces a chapter boundary without a step.
- `highlight` → candidate for a Short.

The hotkey is the whole system. If marking costs more than a keypress, it will not happen.

## 5. Recording checklist

1. `vp capabilities` — confirm OBS, websocket port, free VRAM.
2. OBS: correct profile, six tracks, 1080p60 or 4K30 (never both), NVENC CQP 18.
3. VoiceMeeter: DAW on ASIO, mic live, virtual cable into OBS, levels peaking −12 dBFS.
4. Test 10 seconds, check all six tracks have signal, then delete the test.
5. Clap once. Say the episode number. Start.
6. Mark every step live; do not "remember it later".
7. Stop. Back up the raw take before touching anything.

## 6. On-screen clarity

- Pointer: enlarged cursor + click ripple (Companion/QuickCursor class of tool).
- Keys: keystroke overlay only for shortcuts being taught — constant overlay is noise.
- Zoom: punch in on the region of interest at 1.5–2×, ease in over 8 frames, hold, ease out.
- Annotation: a drawing layer for arrows and boxes; wipe it between steps.
- Step chips: burn them into the review proxy only. On the master they survive into every vertical reframe as an unremovable layer.
