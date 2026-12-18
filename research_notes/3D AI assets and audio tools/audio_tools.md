# Free, scriptable audio tools for a Windows narrated-lesson pipeline (Dec 2026)

Method note: licence, last push and latest release data for GitHub projects came from the GitHub REST API (`/repos/{owner}/{repo}` and `/releases/latest`), queried 2026-12-13. Each row cites the repo URL; "pushed" = last commit push to any branch, "release" = latest GitHub Release (some projects only tag, or release elsewhere). Star counts are approximate signals of adoption. Where the API returned `NOASSERTION`, GitHub could not auto-detect a single SPDX licence (usually multi-licence or custom text), so the licence is noted from other sources or listed as a gap.

Pipeline context assumed: the channel publishes rendered audio/video; it does not distribute the pipeline software. This matters a lot for GPL (see Q1).

## Q1. Licensing: commercial use and GPL implications (CLI call vs library import)

### Takeaway
Rendered audio produced by GPL tools is not itself GPL-covered, and GPL obligations attach to distributing the software, so a private pipeline that only publishes videos can import GPL Python libraries (pedalboard, DawDreamer, Matchering) and call GPL CLIs without licensing its own code under GPL. The GPL "linking" question only becomes real if the pipeline code is ever shipped or sold. Then importing a GPL library would likely make a combined work, while calling a CLI via subprocess would usually not.

### Cited Findings
- GPL FAQ: "The output of a program is not, in general, covered by the copyright on the code of the program"; the exception is when the program copies substantial text or art of its own into the output. — [GNU GPL FAQ #WhatCaseIsOutputGPL / #GPLOutput](https://www.gnu.org/licenses/gpl-faq.html#GPLOutput)
- GPL FAQ: pipes, sockets and command-line arguments are the mechanisms normally used between two separate programs (aggregate). Modules in the same executable are "definitely combined in one program". — [GNU GPL FAQ #MereAggregation](https://www.gnu.org/licenses/gpl-faq.html#MereAggregation)
- GPL FAQ: fork/exec with simple communication means the plug-in is a separate program. Dynamic linking with function calls and shared data is believed to form "a single combined program". For interpreted languages, using GPL-covered modules means the program must be released in a GPL-compatible way. — [GNU GPL FAQ #GPLPlugins, #IfInterpreterIsGPL](https://www.gnu.org/licenses/gpl-faq.html#GPLPlugins)
- pedalboard is GPLv3 and statically bundles JUCE (GPLv3/commercial dual), the Steinberg VST3 SDK (GPLv3), Rubber Band (GPLv2+/commercial), FFTW (GPLv2+), and LAME (LGPL upgraded to GPLv3). — [spotify/pedalboard README](https://github.com/spotify/pedalboard)
- DawDreamer is GPLv3 "to make it easier to comply with all of the dependent projects" (JUCE, Rubber Band, VST SDK, FAUST, libsamplerate, nanobind). — [DBraun/DawDreamer](https://github.com/DBraun/DawDreamer)
- Rubber Band Library is GPL-2.0 with a separately sold commercial licence. — [breakfastquay/rubberband](https://github.com/breakfastquay/rubberband); [pedalboard README licence section](https://github.com/spotify/pedalboard)
- SignalFlow uses a dual licence. Use from a Python interpreter, script or notebook is MIT. Use outside Python (for example, embedded in a binary) needs a separate agreement with the author. — [ideoforms/signalflow LICENSE](https://github.com/ideoforms/signalflow/blob/master/LICENSE)
- REAPER is not free. A discounted licence costs $60 and covers commercial users with gross revenue of USD 20,000 a year or less. A commercial licence costs $225. Both include upgrades through v8.99, and the free evaluation lasts 60 days. — [reaper.fm/purchase.php](https://www.reaper.fm/purchase.php)

### Inferences
- For this pipeline (internal tooling that outputs YouTube videos), GPL v2/v3 tools are fine to use either as an `import` or as a CLI. Neither choice triggers source-release obligations, because nothing is conveyed (distributed). (Inference from the GPL FAQ's output and aggregation guidance. The rule that obligations attach to conveying is standard GPL reading, but I did not fetch the specific FAQ anchor.) AGPL is different: it also triggers on network use. That matters only if a tool such as an AGPL Strudel MCP were exposed as a public service.
- To keep the core repo licence-clean (e.g. in case it is open-sourced or sold later), wrap GPL libraries (pedalboard, DawDreamer, Matchering, Rubber Band) behind a subprocess worker script with a JSON in/out contract. This matches the "brain writes JSON, code runs tools" design and fits the FAQ's separate-program pattern.
- Content licences are separate from code licences and matter more for monetisation: SoundFont, SFZ library, Muse Sounds and preset licences, and AI-model weight licences (Demucs and UVR models). Each sample set must be checked on its own.

### Gaps
- Muse Sounds (MuseScore's sample library) licence terms for monetised rendered audio were not checked.
- SoundFont licences (e.g. FluidR3_GM, GeneralUser GS) were not verified.
- Licences of the UVR/Roformer model weights used by audio-separator were not found. The README does not address them.

## Q2. Python libraries (effects, I/O, analysis, synthesis)

### Takeaway
Top picks: pedalboard (fast effects plus VST3 hosting on Windows), soundfile, pyloudnorm, librosa and scipy.signal as the dependable core. Add DawDreamer when MIDI-driven VST instruments, parameter automation or Faust are needed. Everything listed is maintained in 2026 except pyrubberband (last release 2024; it is a thin wrapper, and pedalboard already includes Rubber Band).

### Cited Findings
| Tool | Licence | Latest release / activity | Notes / what it adds | Source |
|---|---|---|---|---|
| **pedalboard** (Spotify) | GPL-3.0 | v0.9.26, 2026-10-07; pushed 2026-11-09; ~6.5k stars | Read/write/resample audio files. Built-in effects. Hosts VST3 instruments and effects on macOS, Windows and Linux (AU on macOS only). PitchShift and time_stretch via Rubber Band. MP3Compressor and GSM effects. | [GitHub](https://github.com/spotify/pedalboard) |
| **DawDreamer** | GPL-3.0 | v0.9.0, 2026-08-12; pushed 2026-11-01 | "Headless DAW": graphs of multichannel processors, VST instruments and effects with state save/load, FAUST effects and polyphonic instruments (Box/Signal APIs, transpile to JAX/Flax), time-stretch and warp markers, audio-rate or PPQN automation, MIDI playback and export, multiprocessing. Python 3.11–3.14, Windows x86_64. `pip install dawdreamer`. Must be imported before JAX/LLVM libraries to avoid segfaults. | [GitHub](https://github.com/DBraun/DawDreamer) |
| **librosa** | ISC | 1.0.1, 2026-11-12; pushed 2026-12-12; ~10k stars | Analysis (STFT, CQT, chroma, onset/beat, pitch tracking), plus effects such as time_stretch and pitch_shift | [GitHub](https://github.com/librosa/librosa) |
| **python-soundfile** | BSD-3-Clause | 0.14.0, 2026-06-06 | libsndfile I/O (WAV, FLAC, OGG, MP3 via libsndfile) | [GitHub](https://github.com/bastibe/python-soundfile) |
| **pyrubberband** | ISC | 0.4.0, 2024-09-30 (no activity since) | Wrapper that shells out to the Rubber Band CLI | [GitHub](https://github.com/bmcfee/pyrubberband) |
| **Rubber Band** (lib + CLI) | GPL-2.0 / commercial | pushed 2026-12-09 (no GitHub Releases; ships from breakfastquay.com) | High-quality time-stretch and pitch-shift | [GitHub](https://github.com/breakfastquay/rubberband) |
| **pyloudnorm** | MIT | v0.2.0, 2026-01-04 | ITU-R BS.1770 / LUFS measurement and normalisation (e.g. a YouTube-style -14 LUFS target) | [GitHub](https://github.com/csteinmetz1/pyloudnorm) |
| **audiomentations** | MIT | v0.43.1, 2025-09-13; pushed 2026-04-13 | Randomised augmentation effects (room sim, noise, EQ, clipping). Aimed at ML, useful for "variation" demos. | [GitHub](https://github.com/iver56/audiomentations) |
| **torchaudio** | BSD-2-Clause | v2.11.1, 2026-10-28 | GPU transforms (spectrograms, resample, filters), I/O, pretrained pipelines | [GitHub](https://github.com/pytorch/audio) |
| **pyo** | LGPL-3.0 | pushed 2026-10-26 (no GitHub Releases) | Full DSP/synth engine in Python (C core), with an offline render mode | [GitHub](https://github.com/belangeo/pyo) |
| **python-sounddevice** | MIT | 0.5.6, 2026-08-17 | PortAudio playback and recording, useful for live visualizers | [GitHub](https://github.com/spatialaudio/python-sounddevice) |
| **SignalFlow** | MIT within Python / separate agreement otherwise | v0.6.1, 2026-12-09 | Node-graph synthesis engine (oscillators, envelopes, filters, granular) with offline rendering | [GitHub](https://github.com/ideoforms/signalflow); [LICENSE](https://github.com/ideoforms/signalflow/blob/master/LICENSE) |
| **pippi** | Unclear: author called it "public domain" in 2019; third-party scanner says non-SPDX | GitHub `luvsound/pippi` returns 404; source appears to live at git.sr.ht/~hecanjog/pippi | Python computer-music library (granular, waveset ops) | [linux-audio-user post](https://lists.linuxaudio.org/archives/linux-audio-user/2019-May/111919.html); [PyPI](https://pypi.org/project/pippi/) |
| **scipy.signal** | BSD (SciPy) | (part of SciPy) | Filter design (butter, cheby, sosfilt), freqz plots for filter-response visuals | (not separately checked) |

- In the pedalboard README, the VST3 example loads `.vst3` files from disk with `load_plugin`. Windows is listed as a supported platform. — [spotify/pedalboard](https://github.com/spotify/pedalboard)

### Inferences
- **pedalboard vs DawDreamer:** pedalboard has the simpler API, is much more widely adopted (about 6.5k vs about 1.4k stars) and suits "apply an effect chain to a numpy buffer or file". It is a strong candidate to replace or augment the hand-rolled numpy effects for compressor, limiter, chorus, phaser, delay, reverb, ladder filter, bitcrush and distortion. DawDreamer suits "render MIDI through a VST synth with automated parameters" (e.g. sweeping Surge XT cutoff across a lesson) and Faust prototyping. Both are GPLv3, so they carry the same licence position.
- The existing numpy recipes should be kept as the "explainable" reference implementations, since they are good for teaching what the DSP does. pedalboard/VST3 can supply "real-world plugin" A/B comparisons.
- pyrubberband adds little given pedalboard's built-in Rubber Band and ffmpeg's `rubberband` filter.
- SignalFlow and pyo overlap with the existing numpy synthesis. They are only worth adding if real-time, graph-based patches become a teaching need.

### Gaps
- The scipy and pippi licence and release status were not verified from primary sources.
- I found no benchmark comparing pedalboard and DawDreamer.

## Q3. Synthesis engines, languages, synths, samplers and VST3 effects

### Takeaway
For headless offline rendering on Windows, the strongest options are Csound 7 (LGPL, ctcsound, renders straight to file), FluidSynth (LGPL, MIDI+SF2 to WAV) and sfizz (BSD, SFZ), plus open-source VST3s (Surge XT, Dexed, Odin2, Airwindows, LSP, Dragonfly, Chow) hosted by pedalboard or DawDreamer. SuperCollider (non-realtime scores), Faust (DSP compiled for DawDreamer) and ChucK/Pd are good for niche "language" demos. Helm is archived and Vital/Vitalium is effectively frozen.

### Cited Findings
| Tool | Licence | Activity (GitHub API) | Notes | Source |
|---|---|---|---|---|
| **Csound** (+ ctcsound Python API) | LGPL-2.1 | 7.0.0 released 2026-10-21; pushed 2026-12-12 | Mature synthesis language; renders offline to file | [GitHub](https://github.com/csound/csound) |
| **SuperCollider** | GPL-3.0 | Version-3.14.1, 2025-11-24; pushed 2026-12-12; ~6.9k stars | sclang/scsynth; supports non-realtime (NRT) score rendering | [GitHub](https://github.com/supercollider/supercollider) |
| **Faust** | GPL with exception (COPYING header shows GRAME copyright, "free software… redistribute and/or modify"). The API returned NOASSERTION. | 2.95.5, 2026-11-28; compiler header says v2.96.1 | Functional DSP language that compiles to C++, wasm and more. Runs inside DawDreamer. | [GitHub](https://github.com/grame-cncm/faust) |
| **ChucK** | GPL-2.0 | pushed 2026-11-06; tag chuck-1.5.5.9 | Strongly-timed language with a `--silent` / write-to-file mode | [GitHub](https://github.com/ccrma/chuck) |
| **Pure Data** | NOASSERTION (Pd is BSD-style) | pushed 2026-12-07; tag 0.57-1test1 | Can run headless (`-nogui`, `-batch`) | [GitHub](https://github.com/pure-data/pure-data) |
| **Surge XT** | GPL-3.0 | Site lists Surge XT 1.3.4. Repo pushed 2026-12-12; the GitHub "latest release" is a 2024 Nightly tag. | VST3/CLAP on Windows 10+ (x86/ARM). The repo contains `src/surge-python` (surgepy.cpp, pyproject.toml) for Python bindings. | [Surge XT page](https://surge-synth-team.org/surge-xt/); [GitHub](https://github.com/surge-synthesizer/surge); [surge-python dir](https://github.com/surge-synthesizer/surge/tree/main/src/surge-python) |
| **Dexed** (DX7 FM) | GPL-3.0 | v1.1.1, 2026-11-27 | Classic FM teaching synth (VST3) | [GitHub](https://github.com/asb2m10/dexed) |
| **Odin2** | API: NOASSERTION | tag v2.4.1; pushed 2026-12-11 | Analog-style VST3 synth | [GitHub](https://github.com/TheWaveWarden/odin2) |
| **Vital** (source) | GPL-3.0 | last push 2023-05-25 | Wavetable synth source. The official binary is distributed separately by Vital Audio. | [GitHub](https://github.com/mtytel/vital) |
| **Vitalium** (DISTRHO-Ports) | GPL (DISTRHO-Ports) | DISTRHO-Ports last release 2021-03-15; pushed 2025-09-14 | Open build of Vital; effectively stale | [GitHub](https://github.com/DISTRHO/DISTRHO-Ports) |
| **Helm** | GPL-3.0 | **archived**, last push 2022 | Avoid | [GitHub](https://github.com/mtytel/helm) |
| **sfizz** | BSD-2-Clause | release 1.2.3 (2024-01-14); pushed 2026-12-12 | SFZ sampler library, plugin and CLI renderer | [GitHub](https://github.com/sfztools/sfizz) |
| **FluidSynth** | LGPL-2.1 | v2.6.3, 2026-11-22 | SoundFont synth; CLI fast-render of MIDI to WAV (`-F out.wav`) | [GitHub](https://github.com/FluidSynth/fluidsynth) |
| **Airwindows** | MIT | pushed 2026-12-13 (continuous; no GitHub Releases) | Hundreds of small effects with VST3 builds; free for commercial use | [GitHub](https://github.com/airwindows/airwindows) |
| **Dragonfly Reverb** | GPL-3.0 | 3.2.10 (2023-04-23); pushed 2026-11-14 | Hall, room, plate and early-reflection reverbs (VST3) | [GitHub](https://github.com/michaelwillis/dragonfly-reverb) |
| **LSP Plugins** | LGPL-3.0 | 1.2.37, 2026-11-01 | Large suite of EQs, compressors, analyzers; Windows VST3 builds in the 1.2.x line | [GitHub](https://github.com/lsp-plugins/lsp-plugins) |
| **ChowDSP** (e.g. ChowMultiTool) | GPL-3.0 | ChowMultiTool v1.1.0 (2024-02-13); pushed 2026-08-12. The `ChowTapeModel` repo path returned 404 (possibly renamed). | Tape and analog-model effects | [GitHub](https://github.com/Chowdhury-DSP/ChowMultiTool) |

### Inferences
- Highest-value additions for lessons: **Surge XT** (one free synth that demonstrates subtractive, wavetable, FM and many filter models), **Dexed** (FM lessons with authentic DX7 patches) and **FluidSynth plus a permissively-licensed GM SoundFont** (instant harmony and chord demos from MIDI generated by music21). All are drivable headlessly via pedalboard/DawDreamer or the CLI.
- Faust inside DawDreamer gives a compact, readable DSP code snippet that is also the actual audio. That is good for on-screen "here's the code" segments.
- Plugin binaries (Surge, Dexed, LSP) are used as separate files loaded at runtime, so GPL concerns again only matter for redistribution.
- surgepy is not on PyPI as far as I found and would need building from source with CMake. Driving Surge XT VST3 through pedalboard/DawDreamer is the easier route.

### Gaps
- Odin2's exact licence was not verified (GitHub shows NOASSERTION).
- The release date of Surge XT 1.3.4 and whether a prebuilt surgepy wheel exists were not confirmed.
- Whether LSP's Windows VST3 builds load in pedalboard was not tested or verified.

## Q4. Editors/DAWs with scripting and notation tools

### Takeaway
For notation visuals, the MuseScore 4 CLI (`MuseScore4.exe -o` to PNG/SVG/PDF/WAV/MP3, batch jobs via `-j` JSON) is the key find. With music21 (BSD) generating MusicXML and Verovio (LGPL) rendering SVG without a GUI, it covers the harmony-lesson visuals. Audacity 4 appears to have dropped mod-script-pipe, so Audacity is a weak automation target. REAPER is scriptable but paid. LMMS and Ardour are not worth integrating.

### Cited Findings
- **MuseScore** (licence: API NOASSERTION; MuseScore is GPL-3.0): v4.7.8 released 2026-12-03 ([GitHub](https://github.com/musescore/MuseScore)). The CLI's `-o/--export-to` infers the format from the extension (pdf, png, svg, mp3, wav, flac, mid, musicxml, mxl) and runs without a GUI. `-r` sets PNG DPI (default 300) and `-T` trims margins. `-b` sets the MP3 bitrate. `--sound-profile` chooses "MuseScore Basic" or "Muse Sounds". `-j job.json` runs batches (`in`/`out`/`plugin`). `--score-media` and `--score-meta` print JSON. The Windows executable is `MuseScore4.exe`. — [MuseScore handbook: command line usage](https://handbook.musescore.org/appendix/command-line-usage)
- **music21**: BSD-3-Clause, v10.5.2 (2026-10-28), v11 betas tagged. — [GitHub](https://github.com/cuthbertLab/music21)
- **Verovio**: LGPL-3.0, version 6.4.1 (2026-11-03); engraves MEI/MusicXML/Humdrum to SVG. — [GitHub](https://github.com/rism-digital/verovio)
- **LilyPond**: GPL (API NOASSERTION), v2.26.0 stable (2026-04-21), 2.27.x dev tags. — [GitHub](https://github.com/lilypond/lilypond)
- **Audacity**: Audacity-4.0.2 released 2026-11-02 ([GitHub](https://github.com/audacity/audacity)). Wikipedia states the 4.0 release omits the Macro Manager and the scripting pipe (mod-script-pipe), as well as LADSPA and Vamp support ([Wikipedia](https://en.wikipedia.org/wiki/Audacity_(audio_editor))). In 3.x, mod-script-pipe ships with Audacity on Windows and is enabled in Modules preferences ([Audacity manual: Scripting](https://manual.audacityteam.org/man/scripting.html)).
- **Tenacity** (Audacity fork): tag v1.4-alpha1; pushed 2026-12-05; documents scripting. — [GitHub](https://github.com/tenacityteam/tenacity); [Tenacity scripting docs](https://tenacityaudio.org/docs/_content/Scripting.html)
- **REAPER**: $60 discounted or $225 commercial; 60-day evaluation. — [reaper.fm](https://www.reaper.fm/purchase.php)
- **Ardour**: pushed 2026-12-12; GitHub carries no Releases (it ships from ardour.org). — [GitHub](https://github.com/Ardour/ardour)
- **LMMS**: GPL-2.0. The last stable release is v1.2.2 (2020-07-04); 1.3.0-alpha tags exist. — [GitHub](https://github.com/LMMS/lmms)

### Inferences
- Suggested notation pipeline: the brain's JSON produces chord/voicing data. music21 builds the score and exports MusicXML. Verovio (Python `verovio` package) renders SVG for animated overlays, or `MuseScore4.exe -o x.png -T 0 -r 300` gives a cropped PNG plus a matching WAV/MP3 render. The two outputs are guaranteed to match.
- Audacity: stay on 3.x if mod-script-pipe is needed, or prefer Tenacity. In practice ffmpeg and pedalboard cover everything Audacity scripting would do.
- REAPER fits the "≤$20k revenue = $60" tier for a young channel, but it is not free, so it is excluded from the "free" constraint unless the user accepts a cost.

### Gaps
- The Audacity 4 omission of mod-script-pipe rests on Wikipedia only. The official release notes were not checked.
- Whether the MuseScore CLI runs fully headless on Windows with Muse Sounds (which needs MuseHub) was not verified.
- The status of Ardour Windows builds and Lua scripting, and the LMMS `--render` CLI, were not researched in depth.

## Q5. CLI tools (SoX, ffmpeg filters, codecs, separation, mastering, transcription)

### Takeaway
ffmpeg remains the workhorse (loudnorm EBU R128, afftdn/arnndn denoise, rubberband filter). SoX upstream is dormant but the **sox_ng** fork is active (14.8.x in 2026). Demucs moved from the archived facebookresearch repo to **adefossez/demucs** (MIT, v4.1.0). **audio-separator** (MIT, active, CUDA) is the easiest stem-separation CLI. **auto-editor** (Unlicense) is useful for trimming narration silences. Matchering (GPL-3) works but has had no release since 2022. **basic-pitch** (Apache-2.0) provides audio-to-MIDI.

### Cited Findings
- **ffmpeg filters**: `loudnorm` does EBU R128 loudness normalisation. `afftdn` is an FFT denoiser. `arnndn` is an RNN speech denoiser (needs a model file). `rubberband` does time-stretch and pitch-shift via librubberband, so it only exists in builds compiled with it. — [ffmpeg filter docs mirror (7.1)](https://ayosec.github.io/ffmpeg-filters-docs/7.1/Filters/Audio); [FFmpeg Filters Documentation](https://www.ffmpeg.org/ffmpeg-filters.html)
- **SoX / sox_ng**: sox_ng is a hard fork of sox 14.4.2, first released September 2024. A 14.6.1 interim build (Oct 2025) added EBU R128 loudness to `stat`. Debian shipped 14.7.x builds in Jan–May 2026, and a 14.8.0.1 upstream version was noted in July 2026. The canonical repo is on Codeberg. — [Codeberg sox_ng](https://codeberg.org/gbcox/sox_ng); [Debian tracker sox-ng](https://tracker.debian.org/pkg/sox-ng); [Debian libsox-dev](https://tracker.debian.org/pkg/libsox-dev)
- **Demucs**: `facebookresearch/demucs` (MIT) is **archived** (last push 2024-04-24, v4.0.1). The maintained fork `adefossez/demucs` (MIT) has tag v4.1.0 and was pushed 2026-10-26. — [facebookresearch/demucs](https://github.com/facebookresearch/demucs); [adefossez/demucs](https://github.com/adefossez/demucs)
- **audio-separator**: MIT, v0.49.1 (2026-12-01). Supports UVR model families MDX-Net, VR Arch, Demucs and MDXC/Roformer (PTH/ONNX). Offers CUDA via `pip install "audio-separator[gpu]"` and experimental DirectML on Windows. The CLI is `audio-separator in.wav --model_filename ...`. The Python API has `Separator().load_model().separate()` and `separate_numpy()`. It asks users to credit UVR and does not state model-weight licences. — [GitHub](https://github.com/nomadkaraoke/python-audio-separator)
- **Matchering**: GPL-3.0, latest release 2.0.6 (2022-10-19), with repo pushes as recent as 2026-12-12. — [GitHub](https://github.com/sergree/matchering)
- **basic-pitch** (Spotify): Apache-2.0, v0.4.0 (2024-08-16), last push 2025-11-13. — [GitHub](https://github.com/spotify/basic-pitch)
- **auto-editor**: Unlicense, 31.12.0 (2026-12-07), very active. — [GitHub](https://github.com/WyattBlue/auto-editor)

### Inferences
- The existing ffmpeg covers export (libmp3lame, libopus, AAC), loudness and denoise. The useful additions are: (a) a two-pass `loudnorm` to hit about -14 LUFS for YouTube, cross-checked with pyloudnorm; (b) `arnndn` or `afftdn` on TTS and voice tracks if noise is present; (c) checking that the ffmpeg build on PATH includes `--enable-librubberband` (memory notes that TouchDesigner's cut-down ffmpeg is on PATH, so this check matters).
- Stem separation enables lessons like "isolate the bass line and show its spectrum" on ACE-Step output (which the channel owns). Avoid separating copyrighted commercial tracks for monetised videos.
- basic-pitch turns ACE-Step audio into MIDI and then into notation via music21/MuseScore. That gives a strong "what chords is this AI track using" lesson format. It is stable but slow-moving.
- Matchering (reference-based mastering) could give generated music a consistent loudness and tone. It is GPL, but internal use is fine.

### Gaps
- Separate lame and opus-tools CLIs were not researched (ffmpeg already covers them).
- The current Rubber Band CLI Windows binary version was not checked.
- Whether a prebuilt Windows binary of sox_ng exists was not confirmed.

## Q6. MCP servers for audio/music (development-time agents only)

### Takeaway
There is a large, young ecosystem in late 2026: REAPER, Ableton, MuseScore, Audacity, SuperCollider, Strudel, Sonic Pi, MIDI and ffmpeg MCPs, mostly MIT/Apache with a few AGPL. Most are single-maintainer projects with tens to a few hundred stars. Only ableton-mcp is clearly mature (~3.5k stars). Since the production brain never gets tools, these are useful only for developer agents prototyping recipes. The highest-value candidates are mcp-musescore, an ffmpeg MCP and a SuperCollider MCP. All should be run sandboxed, because they execute code or commands in DAWs and shells.

### Cited Findings (GitHub search API, 2026-12-13; stars approximate)
| Server | Licence | Stars | Last push | Note | Source |
|---|---|---|---|---|---|
| ahujasid/ableton-mcp | MIT | ~3,561 | 2026-11-28 | Ableton Live control (Ableton is paid) | [GitHub](https://github.com/ahujasid/ableton-mcp) |
| bonfire-systems/reaper-mcp | MIT | ~212 | 2026-10-25 | Full REAPER project creation | [GitHub](https://github.com/bonfire-systems/reaper-mcp) |
| xDarkzx/Reaper-MCP | Apache-2.0 | ~153 | 2026-12-12 | Claims 181 tools | [GitHub](https://github.com/xDarkzx/Reaper-MCP) |
| dschuler36/reaper-mcp-server | MIT | ~139 | 2026-10-31 | Reads REAPER projects | [GitHub](https://github.com/dschuler36/reaper-mcp-server) |
| xDarkzx/Audacity-MCP | Apache-2.0 | ~170 | 2026-10-31 | Uses Audacity scripting (3.x pipe) | [GitHub](https://github.com/xDarkzx/Audacity-MCP) |
| xDarkzx/Audacity4-MCP | Apache-2.0 | ~7 | 2026-10-14 | "early alpha" for Audacity 4 | [GitHub](https://github.com/xDarkzx/Audacity4-MCP) |
| ghchen99/mcp-musescore | MIT | ~172 | 2026-12-10 | Programmatic MuseScore control | [GitHub](https://github.com/ghchen99/mcp-musescore) |
| tskovlund/mcp-score | MIT | ~37 | 2026-12-13 | Natural language to notation | [GitHub](https://github.com/tskovlund/mcp-score) |
| jeremyruppel/claude-collider | MIT | ~65 | 2026-12-08 | SuperCollider MCP plus live-coding suite | [GitHub](https://github.com/jeremyruppel/claude-collider) |
| Tok/SuperColliderMCP | MIT | ~30 | 2026-11-06 | SuperCollider over OSC | [GitHub](https://github.com/Tok/SuperColliderMCP) |
| williamzujkowski/live-coding-music-mcp | **AGPL-3.0** | ~256 | 2026-12-09 | Controls Strudel.cc | [GitHub](https://github.com/williamzujkowski/live-coding-music-mcp) |
| linxule/mcp-music-studio | **AGPL-3.0** | ~82 | 2026-12-09 | ABC notation plus Strudel | [GitHub](https://github.com/linxule/mcp-music-studio) |
| benedict/tidal-cycles-mcp-server | MIT | ~19 | 2026-11-28 | TidalCycles | [GitHub](https://github.com/benedict/tidal-cycles-mcp-server) |
| abhishekjairath/sonic-pi-mcp | MIT | ~19 | 2026-03-22 | Sonic Pi via OSC | [GitHub](https://github.com/abhishekjairath/sonic-pi-mcp) |
| tubone24/midi-mcp-server | MIT | ~66 | 2026-04-12 | Creates MIDI files | [GitHub](https://github.com/tubone24/midi-mcp-server) |
| video-creator/ffmpeg-mcp | MIT | ~159 | 2026-05-20 | ffmpeg command wrapper | [GitHub](https://github.com/video-creator/ffmpeg-mcp) |
| kevinwatt/ffmpeg-mcp-lite | MIT | ~29 | 2026-05-08 | Convert, trim, extract audio | [GitHub](https://github.com/kevinwatt/ffmpeg-mcp-lite) |
| erno-szabados/musmcp | MIT | ~3 | 2026-02-19 | Csound-powered sample synthesis | [GitHub](https://github.com/erno-szabados/musmcp) |
| userchang/fluidsynth-mcp | MIT | 0 | 2026-12-12 | Multi-track MIDI plus SF2 render; brand new | [GitHub](https://github.com/userchang/fluidsynth-mcp) |
| bingo-tango/sox-mcp | MIT | 0 | 2026-06-29 | SoX wrapper; negligible adoption | [GitHub](https://github.com/bingo-tango/sox-mcp) |

- The search for a "pedalboard MCP" found no audio-effects MCP for Spotify pedalboard, only guitar-gear shopping tools. — [GitHub search results](https://github.com/search?q=pedalboard+mcp&type=repositories)

### Inferences
- Maturity: apart from ableton-mcp, treat all of these as prototypes. Pin commits, read the source, and run them with a scoped working directory. Several (SuperCollider, Strudel, ffmpeg wrappers) can effectively execute arbitrary code or commands.
- AGPL Strudel MCPs are fine to run locally. Hosting them as a network service would trigger AGPL source obligations.
- Writing a small in-house MCP over the existing recipe engine plus pedalboard is likely more useful and safer than adopting a third-party one. It would expose only the existing JSON recipe schema, so dev-time agents and the production brain share one contract.

### Gaps
- No official modelcontextprotocol/servers listing for audio was checked, and the mcp.so and glama.ai registries were not queried directly. The list above comes from GitHub search only.
- No security audits of these servers were found.

## Q7. Live-coding and web helpers for on-screen examples (Strudel, Tone.js)

### Takeaway
Tone.js (MIT, active) supports offline rendering via the Web Audio OfflineAudioContext. It can be driven headlessly in a browser (Playwright) to produce WAV plus synchronized visuals, but this adds a browser dependency for little audio gain over numpy/pedalboard. Strudel's value is visual, showing pattern code on screen. Its own GitHub repo moved and its licence is AGPL (per the MCP ecosystem built on it), so use it for display, not as a core renderer.

### Cited Findings
- Tone.js: MIT, latest release 15.1.22 (2026-07-12), pushed 2026-12-05, ~15k stars. — [GitHub](https://github.com/Tonejs/Tone.js)
- The `tidalcycles/strudel` GitHub repo returned no data via the API (it hit the rate limit and was not re-queried). Strudel-controlling MCP servers are AGPL-3.0 and drive Strudel.cc. — [live-coding-music-mcp](https://github.com/williamzujkowski/live-coding-music-mcp)

### Inferences
- If the channel wants "code scrolling alongside sound" segments, capturing Strudel or Tone.js in a headless browser can supply the visual, while audio is rendered offline by the existing engine.

### Gaps
- Strudel's current repository location (believed to be Codeberg), its licence and its offline render support were not verified.
- `Tone.Offline` behaviour in headless Chromium was not verified.

## Ranked shortlist (synthesis of the above)

1. **pedalboard** (GPLv3, Win, pip): effects plus VST3 hosting. Replaces or augments the numpy effects and lets lessons use real plugins.
2. **MuseScore 4 CLI + music21 + Verovio** (GPL CLI / BSD / LGPL): notation images and matching audio for harmony lessons.
3. **pyloudnorm + ffmpeg loudnorm** (MIT / LGPL-GPL build): consistent loudness at export.
4. **Surge XT, Dexed, Airwindows, LSP, Dragonfly** VST3s loaded via pedalboard or DawDreamer: authentic synth and effect demos.
5. **DawDreamer** (GPLv3): MIDI-driven VST rendering with automation, plus Faust.
6. **FluidSynth** (LGPL) / **sfizz** (BSD): fast MIDI-to-audio for chord and progression examples (check SoundFont licences).
7. **audio-separator / Demucs (adefossez fork)** (MIT): stem isolation of the channel's own ACE-Step music.
8. **basic-pitch** (Apache-2.0): audio to MIDI to notation.
9. **librosa / torchaudio / soundfile / scipy.signal**: analysis and visual data (already the norm).
10. **Csound 7 / SuperCollider NRT / Faust**: optional "language" demos.
11. **auto-editor** (Unlicense): narration silence trimming.
12. **sox_ng**: optional; ffmpeg already covers most of it.
13. Dev-time only: **mcp-musescore, an ffmpeg MCP, SuperCollider MCP**, or a custom MCP over the recipe JSON.

Avoid or deprioritise: Helm (archived), Vitalium (stale), facebookresearch/demucs (archived; use the fork), pyrubberband (stale, redundant), Audacity 4 scripting (pipe reportedly removed), LMMS (no stable release since 2020), REAPER (paid).
