# Tools by slot — condensed map

Prices and versions as read on 2026-12-05. `Owned` = the user holds a seat. Tier = lowest tier where it runs.

## SCRIPT
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| Ollama + Qwen3-8B Q4_K_M | MIT / Apache-2.0 | free | T0 | JSON-schema output + repair loop; the default |
| llama.cpp | MIT | free | CPX | Same models, more knobs, slower to wire |
| Template fallback | — | — | CPX | A `script.json` skeleton a human fills; always available |

## VOICE
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| Piper | MIT | free | CPX | Fast, robotic; good enough for drafts and captions timing |
| Kokoro-82M | Apache-2.0 | free | T0 | Draft voice with the best quality-per-watt |
| GPT-SoVITS | MIT | free | T0 | Final read, short reference; the workhorse |
| CosyVoice2 | Apache-2.0 | free | T1 | Instruction-controlled; licence-safe alternative |
| Chatterbox | MIT | free | T1 | Expressive; CPU realtime claim from vendor |
| ~~XTTS-v2~~ | CPML | — | — | **Non-commercial. Comparison demos only, outside the render config.** |
| ~~F5-TTS / Fish / OpenAudio~~ | NC variants | — | — | **Blocked for monetised output.** |

## MUSIC
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| FL Studio | owned | — | T0 | Production and the teaching surface; **no unattended render** |
| Ableton Live + Max | owned | — | T0 | Sound design; not the render path |
| Reaper | US$60 | — | T0 | `-renderproject` is the only unattended audio render here — the audio bus |
| ACE-Step v1 | Apache-2.0 | free | T0/T1 | Generated cues and transitions |
| MusicGen | weights CC-BY-NC | — | — | **Blocked commercially.** |

## ANALYSIS
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| librosa 0.11 | ISC | free | CPX | Envelopes, bands, onsets, chroma |
| Beat This! 1.1 | MIT | free | CPX | Tempo, beat grid, downbeats |
| BeatNet 1.2 | CC BY 4.0 | free | T0 | Realtime tracker; commercial-safe |
| Sonic Visualiser + qm-vamp | GPL-2.0 | free | CPX | The debugger — prove the grid before blaming the render |
| pyloudnorm | MIT | free | CPX | Measurement |
| FFmpeg `ebur128`/`loudnorm` | LGPL/GPL build | free | CPX | Correction and verification |
| ~~madmom~~ | — | — | — | 2017 Cython, Python-version hostile, NC models in the tree |

## VISUALS / FX
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| Blender 5.2.3 LTS | GPL-2.0+ (binary); **renders are yours** | free | T0 | `-b -P`, Geometry Nodes as parameters |
| Manim CE 0.22 | MIT | free | CPX | Diagrams, EQ curves, signal flow |
| DaVinci Resolve/Fusion 21 | proprietary, free tier | free / US$295 Studio | T0 | Fusion macros for card systems |
| After Effects 26.3 | Adobe CC | owned | T0 | `aerender` only; template compatibility |
| TouchDesigner | proprietary | free NC (1280 cap) / US$600 Commercial | T0 | Realtime, recorded not rendered |
| FFmpeg 8.1.1 → 9.1 | LGPL/GPL | free | CPX | The assembly and encode backbone |
| glslViewer | BSD-3 | free | T0 | Headless shader rendering, PNG sequences |
| ISF standard shaders | MIT | free | T0 | The only shader pack that passes the licence test unread |
| ~~Cavalry Starter~~ | EULA, 1080p cap | free | — | **Rejected: no headless drive below Enterprise** |
| ~~Houdini Apprentice / Notch Indie~~ | non-commercial | — | — | **Rejected for monetised output** |

## EDIT / DELIVER
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| Resolve Studio 21 | proprietary | US$295 | T1 | Buy it: the free build's `resolve` module is unconfirmed |
| FFmpeg 9.1 | LGPL/GPL | free | CPX | Encode ladder, loudnorm, subtitles, thumbnails |
| OpenTimelineIO 0.18.1 | Apache-2.0 | free | CPX | The spine; **vendor it**, it is 13 months stale |
| MoviePy 2.2.1 | MIT | free | CPX | Composition only, never encoding |
| auto-editor 29.3.1 | Unlicense | free | CPX | First-pass silence cut, `--export resolve` |
| ~~Premiere / Media Encoder~~ | Adobe CC | owned | — | Removed from the automated path: dialogs, not exit codes |

## CAPTURE / CONTROL
| Tool | Licence | Cost | Tier | Note |
|---|---|---|---|---|
| OBS Studio 33.0.3 | GPL-2.0 | free | T0 | + obs-websocket 5, Advanced Scene Switcher |
| VoiceMeeter Banana | donationware | free | T0 | The audio routing that makes DAW capture clean |
| Stream Deck MK.2 | hardware | US$119.99 | T0 | + Bitfocus Companion (free) + AutoHotkey v2 |
| Stream Deck XL | hardware | US$199 | — | Only when 15 keys force profile switching |
| Launch Control XL / Faderport | hardware | varies | — | Only when a fader must be performed on camera |
| FFmpeg `ddagrab`/`gdigrab` | LGPL/GPL | free | CPX | The headless capture fallback |

## ASSETS
Pexels + Pixabay (rails) · Wikimedia Commons + Openverse (labelled long tail) · Smithsonian, Met, NASA, Internet Archive (archive layer) · Freesound CC0-filtered (SFX) · Poly Haven + ambientCG (CC0 textures/HDRIs) · Google Fonts OFL + Lucide/Tabler (type, icons) · Incompetech (music, credit required). Drop the Unsplash API — its hotlinking contract is for apps that display images, not pipelines that bin them.
