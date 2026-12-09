// ============================================================
// video creator : exhaustive local-first toolchain survey
// -> architecture -> portable skill + runnable pipeline
// ============================================================

interface Pick {
  name: string;
  slot: string;
  licence: string;
  cost: string;
  platforms: string;
  vramGb: number;
  tiers: string;
  why: string;
  watchouts: string;
  sourceUrl: string;
}
interface ResearchOut {
  topicId: string;
  file: string;
  topPicks: Pick[];
  fallbacks: string[];
  gaps: string[];
  unverified: number;
}
interface Correction {
  topicId: string;
  item: string;
  field: string;
  claim: string;
  correction: string;
  sourceUrl: string;
}
interface VerifyOut {
  group: string;
  file: string;
  corrections: Correction[];
  confirmed: number;
  unverified: string[];
  summary: string;
}
interface BriefOut { file: string; slots: string[]; tiers: string[]; summary: string }
interface ArchOut { file: string; stages: string[]; decisions: string[]; risks: string[]; summary: string }
interface BuildOut { files: string[]; summary: string; caveats: string[] }
interface Issue { file: string; problem: string; fix: string; severity: string }
interface ReviewOut { pass: boolean; issues: Issue[]; summary: string }
interface FinalOut { file: string; summary: string; highlights: string[] }

const USER = {
  gpu: "Reference machine: RTX 3070, 8 GB VRAM, Windows. The design must scale unchanged to 16 GB, 24 GB and 32 GB cards (RTX 5090 class) with only config changes, and must state a CPU-only path too.",
  budget: "Free / open-source core. Paid tools only where they clearly win and are named with price. The user already owns After Effects + Premiere, DaVinci Resolve (+ Fusion), Blender, FL Studio, Ableton Live (+ Max), TouchDesigner and OBS Studio.",
  goal: "General educational videos, personal focus on music, audio engineering, video and realtime-graphics tutorials, published to YouTube long form plus Shorts / Reels / TikTok. Tutorials must be able to show real software being driven (DAW, Blender, TouchDesigner, Resolve) with guided on-screen control.",
  stack: "Anchors in daily use: DaVinci Resolve/Fusion, After Effects/Premiere, Blender, FL Studio, Ableton/Max, TouchDesigner, OBS.",
};

const PREAMBLE = `You are one specialist in a 20-agent build: an exhaustive, licence-accurate survey of the tools, local models, free asset libraries, FX packs and physical controllers needed to produce educational music / audio-engineering / video / realtime-graphics videos end to end on a Windows machine.

CONTEXT
${USER.gpu}
${USER.budget}
${USER.goal}
${USER.stack}

TIER LADDER (use these exact labels everywhere)
T0 = 8 GB VRAM + 32 GB RAM (the machine we own today, RTX 3070)
T1 = 12-16 GB VRAM
T2 = 24 GB VRAM
T3 = 32 GB+ VRAM (RTX 5090 class) or cloud burst
CPX = CPU-only / integrated graphics, no discrete GPU

SLOT NAMES (assign each recommendation to the pipeline slots it serves)
SCRIPT, VOICE, MUSIC, ANALYSIS, VISUALS, CAPTURE, FX, EDIT, MIX, CAPTIONS, DELIVER, ASSETS, ORCHESTRATION, CONTROL (hardware)

HARD RULES
- Windows-first. Mention macOS/Linux differences only where they change the recommendation.
- Licence accuracy is the highest-stakes output. Always separate: code licence, model-weights licence, asset licence, plugin licence. Anything non-commercial (CC-BY-NC, CPML, Stability community licence, custom research licences, "free tier for personal use") MUST be flagged, because social videos are commercial use.
- Never invent a version, a price or a licence. If you could not confirm it live, put the marker UNVERIFIED in watchouts and count it in your unverified total.
- Prefer what actually installs and runs today over what looks good on a landing page. Note last release date and whether the project is maintained.
- Be concrete about the 8 GB reality: state what fits, what needs quantisation/offload/tiling, and what is simply not possible on T0.`;

const TOPICS = [
  {
    id: "motion",
    title: "Motion graphics, procedural animation and code-driven video",
    file: "research/01-motion.md",
    cover: `After Effects as the owned anchor (UXP/ExtendScript scripting, Bodymovin/Lottie, aerender CLI, expression libraries, plugin surface). Blender 4.x (Geometry Nodes, Grease Pencil, VSE, bpy scripting, headless "blender -b -P", render farm/queue). Fusion inside Resolve (macros, Lua/Python, standalone Fusion) and Natron as free compositors. Cavalry, HitFilm, Houdini Apprentice/Indie. Manim Community and ManimGL for math/audio-reactive explainers. Motion Canvas, Remotion (React), Rive, p5.js, Three.js / react-three-fiber, Processing, openFrameworks, Cables.gl, vvvv gamma, Notch. TouchDesigner as the owned realtime anchor (CHOP/TOP/SOP/DAT, Python, OSC/MIDI, movie recording, perform mode) plus Resolume, VDMX, Synesthesia, Magic Music Visuals. FFmpeg and GLSL/ISF/Shadertoy/glslViewer/Shader Park as animation engines. Export paths with alpha (ProRes 4444, WebM/VP9, PNG sequence) and interchange into the NLE (OpenTimelineIO, AAF, FCPXML, EDL). For each: how an agent can drive it headlessly or via scripting, and what cannot be automated.`,
  },
  {
    id: "audio-analysis",
    title: "Audio analysis, beat detection and music-reactive driving",
    file: "research/02-audio-analysis.md",
    cover: `librosa, Essentia plus its pretrained models (MusiCNN, TempoCNN, EffNet), aubio, madmom (and its Python-version pain), BeatNet, beat_this, allin1 for structure, demucs for stems, basic-pitch, mir_eval, Vamp plugins with Sonic Annotator and Sonic Visualiser, Praat/parselmouth, sox, rubberband for time-stretch and pitch, pyloudnorm and FFmpeg ebur128/loudnorm with per-platform LUFS targets. Real-time bridging: python-osc, mido/python-rtmidi, Spout/Syphon, NDI, Ableton Link, TouchDesigner CHOP audio, Resolume FFT, Max/MSP as owned. Design the contract we actually need: analyse once, emit one normalised feature JSON (tempo, beat grid with confidence, onsets, RMS/peak envelope, spectral bands, sections, key), then drive any visual engine from it frame-accurately. Cover beat-grid drift, latency/offset calibration, and which libraries are realtime-safe versus offline-only.`,
  },
  {
    id: "daw",
    title: "DAWs, music production and mastering for tutorial audio",
    file: "research/03-daw.md",
    cover: `FL Studio and Ableton Live + Max as owned anchors (FL's Python MIDI scripting API, Patcher, Edison; Ableton's Max for Live, AbletonOSC, AbletonJS; what can and cannot be automated headlessly). Reaper as the automation king at 60 USD (ReaScript Lua/EEL/Python, ReaPack, jsfx, headless "reaper -renderproject", portable install) and whether it earns a place next to FL. Bitwig's Java controller API, Ardour's Lua scripting and headless render, Audacity/Tenacity, and where Pro Tools/Logic/Audition still matter. Free instrument and effect must-haves for audio-engineering teaching (Vital, Surge XT, Cardinal, VCV Rack, Dexed, TDR Nova, Valhalla Supermassive, Kilohearts Essentials, Airwindows, iZotope free, Youlean, SPAN). Automated mastering: Matchering, Spotify pedalboard, two-pass FFmpeg loudnorm. CC0 loop and sample sourcing. And the tutorial-specific part: session templates, macros, keybindings and MIDI-mapped controllers so a recording session is repeatable and demoable on camera.`,
  },
  {
    id: "local-models",
    title: "Local AI models: TTS, voice cloning, music, stems, ASR, image, video, lip-sync, upscale",
    file: "research/04-local-models.md",
    cover: `TTS and cloning: XTTS-v2, F5-TTS, Fish/OpenAudio, CosyVoice2, GPT-SoVITS, Chatterbox, Kokoro, Piper, StyleTTS2, OpenVoice, RVC, Applio - with weights licences called out (several are non-commercial and that decides everything). Music generation: MusicGen, Stable Audio Open, ACE-Step, YuE, Riffusion, AudioLDM2, MAGNeT. Stems and restoration: Demucs v4, MDX/BS-RoFormer, UVR5, DeepFilterNet, Resemble Enhance, AudioSR. ASR and alignment: faster-whisper, WhisperX, NVIDIA Parakeet/NeMo, stable-ts, forced alignment for captions. LLM scripting: Ollama and llama.cpp with Qwen, Llama, Mistral, Gemma - and the prompt-plus-JSON-schema pattern per stage. Image: SDXL/Illustrious/Pony, FLUX.1 schnell and dev, SD3.5, ComfyUI graphs, LoRA for channel-style consistency. Video: Wan 2.1/2.2, LTX-Video, CogVideoX, HunyuanVideo, AnimateDiff, SVD. Lip-sync and talking head: LatentSync, Wav2Lip, SadTalker, Hallo. Upscale and interpolation: Real-ESRGAN, SwinIR, RIFE, FILM. Runtimes: ComfyUI, diffusers, Pinokio, Stability Matrix, LM Studio. Deliver a VRAM/quantisation matrix across T0-T3 with realistic time expectations and an explicit "what is impossible on 8 GB" list.`,
  },
  {
    id: "edit-finish",
    title: "Editing, compositing, delivery and social specs",
    file: "research/05-edit-finish.md",
    cover: `DaVinci Resolve free versus Studio: Fusion page, Fairlight, the Python/Lua scripting API and the resolve module, render queue automation, DCTL, smart reframe, subtitle tracks. Kdenlive, Shotcut, Blender VSE, Natron. Premiere and After Effects as owned anchors: ExtendScript/UXP automation, the various Premiere scripting bridges, Media Encoder watch folders. FFmpeg as the deterministic backbone: filter graphs, NVENC/QSV/AMF versus x264/x265/SVT-AV1, loudnorm, subtitle burn-in, drawtext with fonts, showspectrum/showwaves visualisers, vidstab, minterpolate, alpha WebM and ProRes 4444, HDR. MoviePy 2.x, auto-editor, lossless-cut, VapourSynth. OpenTimelineIO as the interchange spine. Then the delivery matrix for YouTube long form, Shorts, TikTok, IG Reels, LinkedIn and X: resolution, fps, bitrate ladder, H.264 versus H.265 versus AV1, duration caps, caption formats SRT/VTT/ASS, safe areas, thumbnails, chapters, loudness targets, and archive/publish automation.`,
  },
  {
    id: "assets",
    title: "Free and CC asset libraries with programmatic access",
    file: "research/06-assets.md",
    cover: `Images: Unsplash, Pexels, Pixabay, Openverse, Wikimedia Commons, Smithsonian Open Access, Met, Rijksmuseum, NASA, Library of Congress, Rawpixel. Video and b-roll: Pexels, Pixabay, Coverr, Mixkit, Videvo, Mazwai, Internet Archive and Prepper/Prelinger footage, NASA, ESA. Audio SFX: Freesound API, BBC Sound Effects licence caveat, Internet Archive, Wikimedia audio, Pixabay audio, Mixkit SFX, ZapSplat free tier. Music: Free Music Archive, ccMixter, Jamendo API, Pixabay music, Uppbeat free-tier caveats, YouTube Audio Library, Incompetech CC-BY. Fonts: Google Fonts, Fontshare, OFL obligations. 3D, textures, HDRIs: Poly Haven CC0, ambientCG, Sketchfab CC0 filter, Quaternius, Kenney. Icons: Lucide, Tabler, Phosphor. LUTs and motion templates. Then the engineering half: a licence matrix (CC0, public domain, CC-BY, CC-BY-SA, CC-BY-NC, royalty-free ToS), attribution automation, API keys and rate limits, local catalog with content-hash dedup, provenance sidecar JSON. And how to avoid the default-AI look: style references, LoRA, grain, curated palettes, real footage over generated.`,
  },
  {
    id: "fx",
    title: "Audio and video FX libraries, shader packs and free plugin bundles",
    file: "research/07-fx.md",
    cover: `Video: reusable FFmpeg filter recipes, ISF/ShaderToy packs with glslViewer and Shader Park, Blender addons (cell fracture, animation nodes, flip fluids, ocean, ivy gen), Natron gizmos, free After Effects templates and presets (Video Copilot Saber and Optical Flares demo, free overlay packs), free grain, light-leak and dust overlays, free LUT packs, datamosh and glitch via ffmpeg and ffglitch, particles in Blender/Cavalry/TouchDesigner, text animation. Audio: free VST3/AU/LV2 bundles, Spotify pedalboard as a scriptable FX chain, sox effects, convolution with free IRs (OpenAIR, EchoThief), tape and console emulation via Airwindows and ChowTape, mastering chain recipes. Then the practical part: a reusable signature FX stack per channel (what the "look" and "sound" of the channel is made of), CPU cost per realtime layer on T0, and which effects must be baked rather than previewed live.`,
  },
  {
    id: "capture",
    title: "Screen capture, tutorial recording and guided hardware control",
    file: "research/08-capture.md",
    cover: `OBS 31 with websocket v5, Advanced Scene Switcher, Move Transition, source record, NDI, Downstream Keyer, vertical canvas. Screen-capture APIs: Windows Graphics Capture, DXGI duplication, macOS ScreenCaptureKit. FFmpeg gdigrab/ddagrab/avfoundation, ShareX, VokoscreenNG, and where Camtasia or ScreenFlow still beat the free stack. Audio routing: VoiceMeeter Banana, VB-Cable, ASIO4ALL, macOS BlackHole/Loopback. Recording a DAW, Blender and TouchDesigner simultaneously with clean audio and no dropped frames. Hardware controllers and what each can actually bind to in AE, Resolve, FL, Ableton, TouchDesigner and OBS: Elgato Stream Deck (SDK, plugins, Stream Deck Studio, Bitfocus Companion), Loupedeck, TourBox, Contour ShuttlePRO v2, 3Dconnexion SpaceMouse, Monogram, and MIDI surfaces (Launchpad, Launch Control XL, APC40 mkII/APC64, MPK mini, Faderport, X-Touch, Push 3, nanoKONTROL2, Beatstep, Intech Grid, monome). Automation: AutoHotkey v2, AutoIt, pyautogui, pynput, Playwright for web-app demos, Hammerspoon, Keyboard Maestro, n8n. On-screen clarity: pointer highlight and click ripples, keystroke overlay (KeyCastr, Cursorful/QuickCursor, Screen Studio), zoom-pan-on-click, annotation (Epic Pen, Pointofix, OpenBoard), step capture alternatives to Scribe/Tango. Finally the marker system: hotkey sets a timestamp, timestamps become JSON, JSON becomes Resolve markers and an auto-assembled rough cut.`,
  },
  {
    id: "skill-standards",
    title: "Agent-agnostic skill packaging and orchestration contract",
    file: "research/09-skill-standards.md",
    cover: `How to ship one skill that any agent can run: SKILL.md conventions (YAML frontmatter with name/description/version/licence, progressive disclosure, references/, scripts/, assets/), portability across AGENTS.md, CLAUDE.md, .cursor/rules, Codex and Gemini CLI conventions, MCP servers versus plain CLI adapters, JSON Schema stage manifests, idempotent stages with content-hash caching, deterministic seeds, one prompt template per stage with structured JSON output and repair-on-invalid loops. Capability detection and a degradation ladder: when a GPU, tool or model is missing, what the agent falls back to and how it says so. Evaluation harness with golden outputs and human checkpoints. Licence-compliance as an executable gate rather than prose. A reference directory layout for a portable skill, plus two worked invocation styles: an agent with shell only, and an agent with MCP tools. Study at least three real public skill/prompt-package formats and say what this one should copy.`,
  },
];

// ---------------- phase 1 ----------------
phase("编写研究提要");
log("Writing the shared research brief that all nine researchers will follow.");
const brief = await agent("brief-writer").ask<BriefOut>(
  `${PREAMBLE}

YOUR TASK
Write research/00-brief.md. You are not surveying tools; you are writing the contract that nine parallel researchers and three verifiers will follow, so that their files can be merged without translation. Base it on the context above; you may read the workspace first (it is probably empty).

research/00-brief.md must contain, in this order:
1. Objective and audience, in three sentences: who the finished pipeline serves and what a finished video looks like.
2. The nine research topics with their exact output filenames (research/01-motion.md through research/09-skill-standards.md) and one line each on the question that topic must answer.
3. The slot table: every slot from SCRIPT to CONTROL, what artefact enters and leaves that stage, and which kinds of tool fill it. This is the shared vocabulary.
4. The T0-T3 and CPX tier ladder with concrete hardware, and the rule that every recommendation must state its minimum tier and its quantisation/fallback for T0.
5. The required entry shape for a tool: name, slot, licence class (code / weights / asset / plugin), price today, platform, minimum VRAM, tiers supported, one reason to pick, one watchout, source URL. Give a filled example row for After Effects and one for Piper.
6. Confidence labels: VERIFIED, PROBABLE, UNVERIFIED, and the instruction that anything not confirmed live is UNVERIFIED and counted.
7. The commercial-use test: social publishing is commercial, so list the licence classes that fail it and the ones that pass with attribution.
8. The end-to-end stage list of the pipeline we will build (script, voice, music, analysis, visuals, capture, edit, captions, mix/master, deliver, archive) with the artefact each stage hands to the next and the format it uses (JSON manifests, OTIO, WAV/FLAC, ProRes/PNG/WebM alpha, SRT/VTT/ASS, MP4).
9. Writing rules: headed sections, comparison tables, no filler, verdict paragraph at the end of every topic file, under 900 lines.

Do not survey any tool beyond the two example rows. Write only research/00-brief.md. Return the slot list, the tier list and a two-sentence summary.`
);
log(`Brief written to ${brief.file}`);

// ---------------- phase 2 ----------------
phase("并行调研九个技术领域");
log("Nine researchers running in parallel across motion, analysis, DAW, models, edit, assets, FX, capture and skill packaging.");

const research = (await Promise.all(
  TOPICS.map(async (t) => {
    try {
      return await agent(`researcher-${t.id}`).ask<ResearchOut>(
        `${PREAMBLE}

Read research/00-brief.md first. Follow its slot names, entry shape and confidence labels exactly.

TOPIC ${t.id} - ${t.title}

MUST COVER (a floor, not a ceiling; add anything that beats these):
${t.cover}

DELIVERABLE
Write the full survey to ${t.file}:
- a short "what this stage has to do" opener
- comparison tables using the brief's entry shape
- per-entry notes only where a table cell cannot carry the nuance
- a "what I would actually install first on an 8 GB 3070" verdict
- a "what only becomes possible at 24-32 GB" paragraph
- a sources list with real URLs you actually opened or that you are confident of, each marked VERIFIED or PROBABLE

RETURN
- topPicks: at most 14 entries, the ones that matter, using the exact shape (vramGb is 0 when not applicable; tiers holds values like "T0,T1,T2,T3" or "T1,T2").
- fallbacks: names only.
- gaps: what you could not settle.
- unverified: how many claims you marked UNVERIFIED.

You may read the workspace and write ONLY ${t.file}. Do not edit any other file. Never invent versions, prices or licences to fill a cell.`
      );
    } catch {
      return null;
    }
  })
)).filter((r) => r !== null);
log(`Research complete for ${research.length} of 9 topics.`);

// ---------------- phase 3 ----------------
phase("交叉核验许可与版本");
const GROUPS = [
  { id: "a", topics: "motion, audio-analysis, edit-finish", files: "research/01-motion.md, research/02-audio-analysis.md, research/05-edit-finish.md" },
  { id: "b", topics: "daw, local-models, fx", files: "research/03-daw.md, research/04-local-models.md, research/07-fx.md" },
  { id: "c", topics: "assets, capture, skill-standards", files: "research/06-assets.md, research/08-capture.md, research/09-skill-standards.md" },
];
log("Three adversarial verifiers checking licences, prices, versions and maintenance status against live sources.");

const verifications = (await Promise.all(
  GROUPS.map(async (g) => {
    try {
      return await agent(`verifier-${g.id}`).ask<VerifyOut>(
        `You are an adversarial fact-checker. Other agents wrote a tool survey and some of their licence, price and version claims will be wrong - that is exactly what you are here to find.

READ: ${g.files}

Your topics: ${g.topics}.

WHAT TO CHECK, in priority order
1. Commercial-use licence. For every recommendation: does the licence actually allow a monetised YouTube / TikTok / Reels video? Separate code licence from weights licence from asset licence. Flag CC-BY-NC, CPML, Stability AI community licences, "free for personal use" tiers, and research-only licences. This is the single most consequential thing you check.
2. Price today, and whether a free tier is real or crippled.
3. Current version and release date; is the project maintained, or abandoned with a dead repo.
4. Platform support claims (Windows in particular) and VRAM requirements - is 8 GB plausible.
5. Asset library terms: attribution required, redistribution allowed, API rate limits.

METHOD
Use web_search and fetch_content to open primary sources (project repo, licence file, official pricing page, release page). Verify the 10-14 highest-impact claims per topic rather than every cell. If a claim is right, do not restate it.

DELIVERABLE
Write research/90-verify-${g.id}.md: a table of corrections (item, field, claim, correction, source URL, VERIFIED), then a short list of "load-bearing claims I could not verify", then a "licence red flags that block commercial use" list.

Do not edit the researcher files. Write ONLY research/90-verify-${g.id}.md.

RETURN the corrections array (empty is a valid answer, but only if you truly checked), a confirmed count, the unverified list, and a two-sentence summary of the worst problem you found.`
      );
    } catch {
      return null;
    }
  })
)).filter((r) => r !== null);
const correctionCount = verifications.reduce((n, v) => n + v.corrections.length, 0);
log(`${correctionCount} corrections across ${verifications.length} verification groups.`);

// ---------------- phase 4 ----------------
phase("设计分层流水线架构");
log("Architect merging the nine surveys and the corrections into one staged, tiered pipeline.");

const arch = await agent("architect").ask<ArchOut>(
  `You are the systems architect for a local-first educational video factory. You have a complete tool survey and an independent licence audit; your job is to turn them into one buildable design that works on an 8 GB RTX 3070 today and scales to a 5090 without redesign.

READ: research/00-brief.md, then every file matching research/0*.md and research/90-verify-*.md. Where a verifier corrected a researcher, the verifier wins.

${USER.gpu}
${USER.budget}
${USER.goal}
${USER.stack}

WRITE plan/architecture.md with exactly these sections:
1. Design principles - six rules, each one sentence, that every later decision obeys (local-first, deterministic, licence-gated, tiered, agent-drivable, human-checkpointed).
2. The stage graph - Mermaid diagram plus a table: stage, input artefact, tool (primary / fallback), output artefact and format, tier requirement, failure mode. Cover: script, voice, music, analysis, visuals, capture, edit, captions, mix/master, deliver, archive.
3. Data contracts - the actual JSON shapes passed between stages (script.json, voice manifest, features.json, timeline.otio, deliver manifest). Give real field names and types, and one worked example of features.json with a real beat grid.
4. Tier matrix - one table per tier (T0, T1, T2, T3, CPX): what runs, what is degraded, expected wall-clock time for a 5-minute video, and the config flag that selects the tier. Scaling from T0 to T3 must be a single config change, not a rewrite.
5. The capture-and-control design - how a tutorial actually gets recorded: OBS scene set, audio routing, controller-to-action map, hotkey marker system, and how markers become an OTIO timeline with per-step chapters. Include the 8 GB constraint on running a DAW, Blender and OBS at once.
6. The look-and-sound kit - the channel's reusable FX and mastering stack, and which parts are baked versus previewed live.
7. Interaction with paid anchors - where After Effects, Premiere, FL Studio, Ableton, TouchDesigner and Resolve are the right tool, where they are replaced, and the exact handoff files between them and the automated pipeline.
8. Risk register - ten risks with likelihood, impact and a concrete mitigation, including licence traps, model drift, GPU limits and the "AI-looking output" problem.
9. Build order - what to install and wire first, second, third, for a working 5-minute video; and separately the 30/60/90 day plan.
10. Open decisions - the few choices that genuinely need the user, each with a recommendation.

Rules: name one primary choice per stage, not a menu. Every claim of capability must be checkable against a research file. Do not invent tools that no research file mentions. Write ONLY plan/architecture.md.

RETURN the stage list, your ten key decisions in one line each, the top risks, and a summary.`
);
log(`Architecture written to ${arch.file}`);

// ---------------- phase 5 ----------------
phase("构建技能包、流水线脚本与许可矩阵");
log("Three builders in parallel: portable skill package, runnable stage scripts, licence matrix.");

const builders = await Promise.all([
  agent("skill-author").ask<BuildOut>(
    `You are writing the portable skill package - the thing the user actually installs into any AI agent.

READ: plan/architecture.md first, then research/00-brief.md and whichever research files you need detail from.

WRITE, and only these paths, under skill/video-creator/:
1. SKILL.md. YAML frontmatter: name (video-creator), description (one paragraph, third person, says when to use it, mentions music / audio-engineering / video / realtime-graphics educational videos and local-first tooling), version, license, requires (a short capability list such as ffmpeg, python, optional GPU). Body: when to use and when not to; the pipeline in one table; the decision rules (tier detection, which engine for which job, what to do at 8 GB); the quality gates a video must pass before delivery; the licence gate as a hard stop with the failing classes named; the degradation ladder when a tool or model is missing; how to talk to the user at each checkpoint. Keep the body under 500 lines and push detail into references.
2. references/tools.md - the tool map by slot, with tier and licence, condensed from research, including the verifier corrections.
3. references/models.md - local model table with VRAM, quantisation, licence and a "do not use commercially" column.
4. references/assets-licences.md - the free asset libraries, API access, attribution automation, and the licence matrix with a commercial-use verdict per class.
5. references/fx-and-looks.md - the signature FX and mastering recipes, baked versus live.
6. references/capture-and-control.md - OBS setup, audio routing, controller bindings, the marker-to-timeline system, tutorial recording checklist.
7. references/delivery-specs.md - per-platform encode matrix and loudness targets, captions, thumbnails, chapters.
8. references/agent-portability.md - how to load this skill in Claude Code, Cursor, Codex, Gemini CLI, opencode and a bare shell agent; what to do when the agent has no shell, only MCP, or no vision; the two invocation styles from research/09.
9. manifest.json - machine-readable: name, version, stages with their script path and required binaries, references index, licence gate rules.
10. README.md - one page install and first-run.

HARD REQUIREMENTS
- Agent-agnostic: no vendor-specific tool names in the required path; everything through CLI stages plus optional MCP adapters.
- Progressive disclosure: SKILL.md stays short, references carry the depth, scripts carry the automation.
- Every non-commercial model or asset is named as such in the text and blocked in the licence gate.
- Copy the pipeline script names from plan/architecture.md exactly; if the architecture names a stage script, reference that name.
- Do not write under research/, plan/ or pipeline/.

RETURN the file list, a summary, and the caveats a user must know before relying on it.`
  ),
  agent("pipeline-author").ask<BuildOut>(
    `You are writing the runnable automation that turns one topic into one published video.

READ: plan/architecture.md (the stage graph and the data contracts are authoritative), then research/00-brief.md and research/05-edit-finish.md.

WRITE, only under pipeline/:
1. orchestrate.py - the runner: stage registry, "python pipeline/orchestrate.py --dry-run" (must plan every stage and print the resolved command graph without executing anything, using only the Python standard library), --from/--to, --tier T0|T1|T2|T3|CPX, --project <dir>, content-hash caching under .cache/ so a rerun skips unchanged stages, a run manifest with timings, and clear non-zero exit codes per failed stage.
2. stage modules, one per stage, named as plan/architecture.md names them: script, voice, music, analysis, visuals, capture, captions, mix, deliver. Each: a small pure function that builds an argv list, an adapter lookup, and a graceful "tool missing" path that returns a structured skip rather than crashing.
3. adapters/ - one module per external tool family with detect() and build_argv(): ffmpeg, ollama, piper, xtts, ace-step or musicgen, librosa analysis, manim, blender, moviepy, davinci resolve (via the resolve module), obs-websocket, faster-whisper, obs markers. Detection must be real (shutil.which, import check, HTTP probe on localhost) and must never raise.
4. manifests/ - JSON Schema for script.json, features.json, run manifest and project config, matching the architecture's contracts exactly.
5. config/tiers.json - the tier ladder as data: per tier, which adapter is enabled, which model, which quantisation, expected resolution. Switching tier must change only this file.
6. README.md - install, first run, how to run with no GPU, how to run one stage by hand, how to debug a missing tool.
7. A tiny fixture project under pipeline/examples/demo/ (script.json plus empty placeholders) so --dry-run has something real to resolve.

HARD REQUIREMENTS
- Python 3.11+, standard library only on the dry-run path; third-party imports must be lazy and guarded.
- Windows-first: forward slashes in paths via pathlib, no shell=True, no bash-isms, UTF-8 everywhere.
- No network calls by default and no secrets anywhere; anything network is behind an explicit flag.
- Never delete user files. Output goes to a project directory that the runner creates if missing.
- The stage graph in orchestrate.py must match plan/architecture.md stage names one to one.
- Do not write under research/, plan/ or skill/.

RETURN the file list, a summary of what actually runs today versus what needs installs, and the caveats.`
  ),
  agent("matrix-author").ask<BuildOut>(
    `You are building the licence matrix - the artefact that keeps this channel monetisable.

READ: research/00-brief.md, every research/0*.md survey and every research/90-verify-*.md correction, plus plan/architecture.md.

WRITE plan/licence-matrix.md:
1. One master table: every named tool, model, asset library, plugin and controller from the surveys. Columns: name, slot, category, licence identifier, licence type (code / weights / assets / plugin / hardware), commercial use on YouTube and TikTok (yes / yes-with-attribution / no / unclear), attribution text required, redistribution allowed, copyleft obligations that reach our output, tier, verdict.
2. A "blocked" section: everything that fails commercial use, with the exact replacement that passes. This list must be short and actionable - a substitute per blocked item, not a lecture.
3. A "yes with attribution" section with copy-paste credit lines.
4. The copyleft trap section: which licences (GPL, AGPL, CC-BY-SA) could reach the rendered output or the skill package, and the rule that keeps them at arm's length (process boundary, separate invocation, no linking). Be precise and practical, not alarmist.
5. An executable gate: a table of rules a script can check, with the JSON field it reads and the action (block / warn / require attribution).
6. A dated provenance note: prices and licences checked on the date of this run, with the instruction to re-verify before purchase.

Write ONLY plan/licence-matrix.md. Every "no" needs a verifier file or a research file behind it; where the evidence is thin, write unclear and say what to check.

RETURN the file path, counts (total items, blocked, attribution-required), and the top five licence traps in this specific stack.`
  ),
]);
const skillBuilt = builders[0];
const pipelineBuilt = builders[1];
const matrixBuilt = builders[2];
log("Skill package, pipeline scripts and licence matrix written.");

// ---------------- phase 6 ----------------
phase("实际检查脚本可运行");
const compileCheck = await world.run("python", ["-m", "compileall", "-q", "pipeline"], { output: { tail: 6000 } });
const dryRun = await world.run("python", ["pipeline/orchestrate.py", "--dry-run"], { output: { tail: 6000 } });
log(`compileall exit ${compileCheck.exitCode}, dry-run exit ${dryRun.exitCode}`);

let pipelineFix: BuildOut | null = null;
if (compileCheck.exitCode !== 0 || dryRun.exitCode !== 0) {
  pipelineFix = await agent("pipeline-fixer").ask<BuildOut>(
    `The pipeline you must repair failed two real checks. Fix the code, do not weaken the checks.

python -m compileall -q pipeline -> exit ${compileCheck.exitCode}
${compileCheck.stdout}
${compileCheck.stderr}

python pipeline/orchestrate.py --dry-run -> exit ${dryRun.exitCode}
${dryRun.stdout}
${dryRun.stderr}

Read pipeline/ and plan/architecture.md, repair every syntax and runtime error, keep the stage graph matching the architecture, keep the stdlib-only dry-run rule, and make the dry-run print a resolved plan and exit 0. Write only under pipeline/. Return the files you changed and what was broken.`
  );
  const recompile = await world.run("python", ["-m", "compileall", "-q", "pipeline"], { output: { tail: 3000 } });
  const redry = await world.run("python", ["pipeline/orchestrate.py", "--dry-run"], { output: { tail: 3000 } });
  log(`after repair: compileall ${recompile.exitCode}, dry-run ${redry.exitCode}`);
  if (recompile.exitCode !== 0 || redry.exitCode !== 0) {
    throw new Error(`pipeline still failing after repair: compileall ${recompile.exitCode}, dry-run ${redry.exitCode}`);
  }
}

// ---------------- phase 7 ----------------
phase("独立审阅与修复");
log("Independent reviewer checking the package against the brief and the corrections.");

let review = await agent("reviewer").ask<ReviewOut>(
  `You are the independent reviewer. You did not write any of this and you owe it no loyalty.

READ: plan/architecture.md, plan/licence-matrix.md, skill/video-creator/ (all files), pipeline/ (all files) including pipeline/README.md, research/00-brief.md and the research/90-verify-*.md corrections.

CHECK, in this order:
1. Licence safety: does any recommended default, prompt template or example in the skill or pipeline point at a non-commercial model or asset? Cross-check against plan/licence-matrix.md and the verifier files. This is a blocking failure.
2. Consistency: do stage names, file paths and JSON field names match between architecture, SKILL.md, manifest.json and orchestrate.py? Quote mismatches exactly.
3. Portability: could an agent with only a shell, given SKILL.md plus references, actually run this? Name every place it would get stuck.
4. Honesty: does anything claim a capability that no research file supports, or hide an 8 GB limitation?
5. Usefulness: is the file content specific to music / audio-engineering / video / realtime-graphics tutorials, or is it generic filler that would fit any topic?
6. Do the scripts respect the stated rules: no secrets, no shell=True, no destructive deletes, stdlib-only dry run.

Write nothing. RETURN pass (true only if there are no blocking issues), the issue list with file, problem, concrete fix and severity, and a summary. Be specific: a finding without a file and a fix is not a finding.`
);
log(`Review round 1: ${review.pass ? "pass" : `${review.issues.length} issues`}`);

let fixRounds = 0;
let fixNotes: string[] = [];
while (!review.pass && fixRounds < 2) {
  fixRounds++;
  const fixed = await agent(`fixer-${fixRounds}`).ask<BuildOut>(
    `Fix the reviewer's findings. Do not rewrite the whole package; change what is wrong and leave what is right.

FINDINGS
${JSON.stringify(review.issues)}

RULES
- Only touch the files named in the findings, plus an index or manifest that must stay consistent.
- Licence findings are blocking: replace the offending default or example, do not soften the wording.
- Keep the stage graph, slot names and JSON contracts aligned with plan/architecture.md.
- Do not delete research, plan or report files.
Return the files changed and a one-line note per finding.`
  );
  fixNotes.push(fixed.summary);
  review = await agent(`reviewer-r${fixRounds}`).ask<ReviewOut>(
    `Re-review after repairs round ${fixRounds}. You previously raised these findings:
${JSON.stringify(review.issues)}

Re-read the changed files and confirm each finding is genuinely fixed, then check that the repairs did not introduce new inconsistencies in stage names, paths, JSON fields or licence defaults. Return pass only if there are no blocking issues left.`
  );
  log(`Re-review ${fixRounds}: ${review.pass ? "pass" : `${review.issues.length} remaining`}`);
}

// ---------------- phase 8 ----------------
phase("汇总报告与交付包");
log("Writing the master report and packing the deliverables.");

const finals = await Promise.all([
  agent("report-writer").ask<FinalOut>(
    `Write the master report the user reads first.

READ: plan/architecture.md, plan/licence-matrix.md, research/00-brief.md, all research/0*.md and research/90-verify-*.md, skill/video-creator/SKILL.md, pipeline/README.md.

WRITE REPORT.md (English, Markdown, written for a practitioner who will build this next week):

1. Executive summary - ten bullets, the verdict on each domain, no hedging.
2. The stack that actually works on an RTX 3070 8 GB today - a single install list in order, with the command or installer for each, and what breaks if you skip it.
3. The scale-up path - exactly what changes at 16, 24 and 32 GB, in one table: model, quantisation, resolution, expected render time for a 5-minute video.
4. Domain verdicts - nine short sections (motion, analysis, DAW, local models, edit and delivery, assets, FX, capture and controllers, skill packaging). Each: what wins, what loses, what is a trap, and the one thing to install first. Cite the research file for detail.
5. The controller and tutorial-capture answer - which physical controls pay for themselves for music/audio/video/TouchDesigner teaching, in a price-ordered table, with the exact bindings, and the cheap first buy.
6. Free asset and FX map - where the good stuff actually is, what needs attribution, what to never use commercially.
7. Licence red flags - the five to ten items in this specific stack that would have poisoned a monetised channel, and the substitute for each.
8. Effort and cost - build hours per stage, cash cost, and the monthly running cost at each tier.
9. Build order - week 1, week 2, week 3-4, then 60 and 90 days, each with a demoable output.
10. Open questions - only what genuinely needs the user, each with a recommendation and the cost of guessing wrong.
11. Appendix - the file map of everything produced, and a provenance note on what was verified live versus assumed.

Rules: every tool named in the report must appear in a research file. Prices and licences must match plan/licence-matrix.md, not the raw surveys. Do not pad. Aim for 400-700 lines of dense prose and tables. Write ONLY REPORT.md.

RETURN the path, a summary, and five highlights that would change what the user does this week.`
  ),
  agent("packager").ask<FinalOut>(
    `Package the deliverables for handoff.

The workspace contains: research/ (surveys and verification), plan/ (architecture and licence matrix), skill/video-creator/ (the portable skill), pipeline/ (runnable stages), REPORT.md.

Do this:
1. Check every advertised path exists; list anything referenced by SKILL.md, manifest.json or pipeline/README.md that is missing.
2. Create dist/video-creator-skill.zip containing skill/video-creator/ with its directory structure intact (this is what another agent installs).
3. Create dist/video-creator-pipeline.zip containing pipeline/ and plan/architecture.md.
4. Write dist/MANIFEST.txt: what each archive contains, the version, the date, the exact install line for each of Claude Code, Cursor, Codex, Gemini CLI and a bare shell agent, and a one-line note that the licence matrix must be re-checked before purchase.
5. Do not modify anything outside dist/. Never delete source files.

Use PowerShell Compress-Archive (or python zipfile) for the archives; verify each archive opens and list its entry count.

RETURN the archive paths, a summary, and any missing-path findings.`
  ),
]);
const report = finals[0];
const pkg = finals[1];
log("Report written and deliverables packaged.");

return {
  researchTopics: research.length,
  corrections: correctionCount,
  architecture: arch.file,
  licenceMatrix: matrixBuilt.files[0],
  skillFiles: skillBuilt.files.length,
  pipelineFiles: pipelineBuilt.files.length,
  pipelineCompiles: compileCheck.exitCode === 0,
  dryRunExit: dryRun.exitCode,
  reviewPassed: review.pass,
  remainingIssues: review.issues.length,
  fixRounds,
  pipelineRepair: pipelineFix ? pipelineFix.summary : "not needed",
  report: report.file,
  package: pkg.file,
  highlights: report.highlights,
};
