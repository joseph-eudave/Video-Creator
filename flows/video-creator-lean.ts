// Lean continuation: finish 4 missing research topics, then build the skill + pipeline.
// Reuses research/00-brief.md .. research/06-assets.md already on disk.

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
}
interface ResearchOut {
  topicId: string;
  file: string;
  picks: number;
  unverified: number;
  verdict: string;
  gaps: string[];
}
interface Correction {
  item: string;
  field: string;
  claim: string;
  correction: string;
  sourceUrl: string;
}
interface VerifyOut {
  file: string;
  corrections: Correction[];
  checked: number;
  blocked: string[];
  summary: string;
}
interface ArchOut { file: string; stages: string[]; tierNotes: string[]; risks: string[]; summary: string }
interface BuildOut { files: string[]; summary: string; caveats: string[] }
interface Issue { file: string; problem: string; fix: string; severity: string }
interface ReviewOut { pass: boolean; issues: Issue[]; summary: string }
interface FinalOut { file: string; summary: string; highlights: string[] }

const FIXED = `Fixed context, do not re-derive: one user, Windows, RTX 3070 with 8 GB VRAM today, must scale by config to 16/24/32 GB (RTX 5090 class) and degrade to CPU-only. Free and open-source core; paid only where it clearly wins and named with its price. The user already owns After Effects, Premiere, DaVinci Resolve + Fusion, Blender, FL Studio, Ableton Live + Max, TouchDesigner and OBS. Output is educational video about music, audio engineering, video and realtime graphics, published commercially to YouTube plus Shorts/Reels/TikTok.`; 

const CONTRACT = `research/00-brief.md is the shared contract. Read it before writing anything and obey it exactly: the fourteen slot names, the T0/T1/T2/T3/CPX ladder, the required entry shape, the VERIFIED/PROBABLE/UNVERIFIED labels, and the rule that social publishing is commercial use so CC-BY-NC, CPML, community and research licences are hard fails. Do not redefine its vocabulary and do not survey another file's topics.`;

// ---------------- phase 1 ----------------
phase("补齐四个研究领域");
log("Four researchers filling the missing domains: edit/delivery, FX, capture/controllers, skill packaging.");

const filled = (await Promise.all([
  agent("researcher-edit-finish").ask<ResearchOut>(
    `${CONTRACT}
${FIXED}

TOPIC 05 - Editing, compositing, delivery and social specs. Write research/05-edit-finish.md.

COVER: DaVinci Resolve free vs Studio, the Python/Lua scripting API and the resolve module, render queue automation, Fusion page, smart reframe, subtitle tracks, DCTL; Premiere and After Effects automation from the owned side (ExtendScript/UXP, the Premiere scripting bridges, Media Encoder watch folders); Kdenlive, Shotcut, Blender VSE, Natron as free fallbacks; FFmpeg as the deterministic backbone (filter graphs, NVENC/QSV/AMF vs x264/x265/SVT-AV1, loudnorm, subtitle burn-in, drawtext, showspectrum, vidstab, minterpolate, alpha WebM and ProRes 4444); MoviePy 2.x, auto-editor, lossless-cut, VapourSynth; OpenTimelineIO as the interchange spine and what each NLE can actually import; the delivery matrix for YouTube long form, Shorts, TikTok, Reels, LinkedIn and X (resolution, fps, bitrate ladder, codec, duration caps, caption format SRT/VTT/ASS, safe areas, thumbnails, chapters, loudness targets); and archive/publish automation.

BUDGET: at most 8 live web lookups, all on load-bearing facts (licence, price, current version). Everything else from knowledge, marked PROBABLE. Cap the file at 320 lines, at most 12 entries in the main table.

Return picks count, unverified count, your one-paragraph verdict (the exact install-first recommendation), and gaps. Write only research/05-edit-finish.md.`
  ),
  agent("researcher-fx").ask<ResearchOut>(
    `${CONTRACT}
${FIXED}

TOPIC 07 - Audio and video FX, shader packs and free plugin bundles. Write research/07-fx.md.

COVER: video - reusable FFmpeg filter recipes, ISF/ShaderToy packs with glslViewer and Shader Park, Blender addons worth installing (cell fracture, animation nodes, flip fluids, ocean, ivy gen), Natron gizmos, free AE templates and presets (Video Copilot Saber, Optical Flares demo, overlay packs), free grain/light-leak/dust overlays, free LUT packs, datamosh and glitch via ffmpeg and ffglitch, particles, text animation; audio - free VST3/AU/LV2 bundles for the teaching stack, Spotify pedalboard as a scriptable FX chain, sox effects, convolution with free IRs (OpenAIR, EchoThief), tape and console emulation (Airwindows, ChowTape), a mastering chain recipe; then the channel-specific part: a named signature look-and-sound stack (which effects, in which order, with settings), which of those must be baked on 8 GB rather than previewed live, CPU cost per realtime layer, and a "free but personal-use only" trap list.

BUDGET: at most 8 live web lookups. Mark unverified prices and versions. Cap the file at 320 lines, at most 12 entries in the main table.

Return picks count, unverified count, the verdict (the exact FX chain to build first), and gaps. Write only research/07-fx.md.`
  ),
  agent("researcher-capture").ask<ResearchOut>(
    `${CONTRACT}
${FIXED}

TOPIC 08 - Screen capture, tutorial recording and guided hardware control. Write research/08-capture.md.

COVER: OBS 31 with websocket v5, Advanced Scene Switcher, Move Transition, source record, NDI, Downstream Keyer, vertical canvas; screen-capture APIs (Windows Graphics Capture, DXGI duplication, ScreenCaptureKit) and FFmpeg gdigrab/ddagrab/avfoundation, ShareX, VokoscreenNG, and where Camtasia/ScreenFlow still beat free; audio routing for a DAW demo (VoiceMeeter Banana, VB-Cable, ASIO4ALL) with clean loopback and no drift; recording a DAW, Blender and TouchDesigner in one session without dropped frames, including the 8 GB contention problem; hardware controllers with the exact bindings each can hold in AE, Resolve, FL, Ableton, TouchDesigner and OBS - Stream Deck (SDK, plugins, Stream Deck Studio, Bitfocus Companion), Loupedeck, TourBox, ShuttlePRO v2, SpaceMouse, Monogram, and MIDI surfaces (Launchpad, Launch Control XL, APC40 mkII/APC64, MPK mini, Faderport, X-Touch, Push 3, nanoKONTROL2, Beatstep); automation (AutoHotkey v2, AutoIt, pyautogui, pynput, Playwright for web demos, n8n); on-screen clarity (pointer highlight, click ripple, keystroke overlay, zoom-pan-on-click, annotation tools, step-capture alternatives to Scribe/Tango); and the marker system - hotkey to timestamp to JSON to Resolve markers to an auto-assembled rough cut, with the exact JSON shape.

BUDGET: at most 8 live web lookups, focused on prices and licences of controllers and OBS plugin compatibility. Cap the file at 340 lines, at most 12 entries in the main table.

Return picks count, unverified count, the verdict (the cheapest controller setup that pays for itself, then the upgrade), and gaps. Write only research/08-capture.md.`
  ),
  agent("researcher-skill-standards").ask<ResearchOut>(
    `${CONTRACT}
${FIXED}

TOPIC 09 - Agent-agnostic skill packaging and orchestration contract. Write research/09-skill-standards.md.

COVER: how to ship one skill any agent can run - SKILL.md conventions (YAML frontmatter with name/description/version/licence, progressive disclosure, references/, scripts/, assets/); portability across AGENTS.md, CLAUDE.md, .cursor/rules, Codex and Gemini CLI conventions; MCP servers versus plain CLI adapters and when each is right; JSON Schema stage manifests; idempotent stages with content-hash caching; deterministic seeds; one prompt template per stage with structured JSON output and a repair-on-invalid loop; capability detection and a degradation ladder that fails loudly rather than silently producing garbage; an evaluation harness with golden outputs and human checkpoints; licence compliance as an executable gate rather than prose; a reference directory layout; and two worked invocations - an agent with shell only, and an agent with MCP tools.

Study at least three real public formats (Anthropic Agent Skills, AGENTS.md, and one of Cursor rules / Codex / Gemini CLI extensions) and say precisely what our package should copy and what it should avoid.

BUDGET: at most 8 live web lookups. Cap the file at 300 lines.

Return picks count, unverified count, the verdict (the exact package layout to use, in one paragraph plus a tree), and gaps. Write only research/09-skill-standards.md.`
  ),
])).filter((r) => r !== null);
log(`Research complete for ${filled.length} of 4 remaining topics.`);

// ---------------- phase 2 ----------------
phase("核验关键许可");
const verify = await agent("verifier-lean").ask<VerifyOut>(
  `You are the adversarial licence checker. The survey is written; your job is to stop a monetised channel from shipping something it may not ship.

READ: research/00-brief.md, then research/04-local-models.md, research/06-assets.md, research/07-fx.md, research/05-edit-finish.md and research/08-capture.md.

CHECK exactly 30 load-bearing claims - the items that would actually be installed, not every row. For each: does the licence permit commercial YouTube/TikTok use, is the price right today, is the version current, and is the project maintained. Separate code licence from weights licence from asset licence every time. Use web_search and fetch_content on primary sources only (repo, LICENCE file, official pricing page, release page).

Write research/90-verify-lean.md: a corrections table (item, field, claim, correction, source URL), then "load-bearing claims I could not verify", then a short "commercial blocks" list with the passing substitute for each.

Write only that file. Return checked count, the corrections, the blocked list, and a two-sentence summary naming the single worst trap you found.`
);
log(`Verifier checked ${verify.checked} claims, found ${verify.corrections.length} corrections.`);

// ---------------- phase 3 ----------------
phase("设计分层流水线");
const arch = await agent("architect").ask<ArchOut>(
  `You are the systems architect. Nine survey files and a licence audit exist; turn them into one buildable design that works on an 8 GB RTX 3070 today and scales to a 5090 by configuration.

READ: research/00-brief.md, research/01-motion.md, 02-audio-analysis.md, 03-daw.md, 04-local-models.md, 05-edit-finish.md, 06-assets.md, 07-fx.md, 08-capture.md, 09-skill-standards.md, and research/90-verify-lean.md. Where the verifier contradicts a survey, the verifier wins.

${FIXED}

WRITE plan/architecture.md, at most 450 lines, with these sections:
1. Six design principles, one sentence each: local-first, deterministic, licence-gated, tiered, agent-drivable, human-checkpointed.
2. The stage graph - Mermaid diagram plus a table: stage, input artefact, primary tool, fallback tool, output artefact and format, tier, failure mode. Stages: script, voice, music, analysis, visuals, capture, edit, captions, mix, deliver, archive.
3. Data contracts - real JSON shapes with field names and types for script.json, voice/manifest.json, analysis/features.json (with a worked beat-grid example), markers.json, and the deliver manifest.
4. Tier matrix - one table per tier T0, T1, T2, T3, CPX: what runs, what degrades, wall-clock estimate for a 5-minute video, and the config key that selects it. One config file switches tier; nothing else changes.
5. Capture and control - the actual tutorial recording setup: OBS scene set, audio routing chain, controller-to-action map, hotkey marker flow, and how markers become an OTIO timeline with per-step chapters. Be honest about running a DAW, Blender and OBS together on 8 GB.
6. Look and sound kit - the reusable FX and mastering stack, baked versus live.
7. Paid anchors - where AE, Premiere, FL, Ableton, TouchDesigner and Resolve win, where they are replaced, and the exact handoff files.
8. Risk register - ten risks with likelihood, impact, mitigation, including licence traps and the AI-looking-output problem.
9. Build order - week 1, week 2, week 3-4, then 60 and 90 days, each with a demoable output.
10. Open decisions - only what genuinely needs the user, each with a recommendation.

Name one primary choice per stage, never a menu. Do not invent tools absent from the surveys. Write only plan/architecture.md. Return the stage list, tier notes, top risks and a summary.`
);
log(`Architecture written to ${arch.file}`);

// ---------------- phase 4 ----------------
phase("构建技能包与流水线");
const builders = await Promise.all([
  agent("skill-author").ask<BuildOut>(
    `Write the portable skill package - the artefact the user installs into any agent.

READ: plan/architecture.md first. Then research/04-local-models.md, 06-assets.md, 07-fx.md, 08-capture.md, 09-skill-standards.md and research/90-verify-lean.md as needed.

WRITE only under skill/video-creator/:
1. SKILL.md (under 300 lines): YAML frontmatter name/description/version/license/requires; when to use and when not; the pipeline as one table; decision rules (tier detection, engine choice, what to do at 8 GB); the quality gates before delivery; the licence gate as a hard stop naming the failing classes; the degradation ladder; what to tell the user at each checkpoint.
2. references/tools.md - tool map by slot with tier, licence and price, condensed from the surveys, verifier corrections applied.
3. references/models-and-licences.md - the local model table (VRAM, quantisation, licence, commercial yes/no) AND the licence matrix: one row per load-bearing item, commercial verdict, attribution text, and a short blocked-with-substitute list. This file replaces a separate matrix deliverable, so it must be complete enough to audit.
4. references/capture-and-control.md - OBS setup, audio routing, controller bindings with exact actions, marker-to-timeline system, tutorial recording checklist.
5. references/delivery-specs.md - per-platform encode and loudness matrix, captions, thumbnails, chapters.
6. references/agent-portability.md - how to load this skill in Claude Code, Cursor, Codex, Gemini CLI and a bare shell agent; what to do with no shell, only MCP, or no vision.
7. manifest.json - name, version, stages with script path and required binaries, references index, licence gate rules as data.
8. README.md - one page install and first run.

RULES: no vendor-specific names on the required path; everything through CLI stages plus optional MCP adapters; progressive disclosure (SKILL.md short, references deep); every non-commercial model or asset named as such and blocked; stage and script names must match plan/architecture.md exactly. Do not write under research/, plan/ or pipeline/.

Return the file list, a summary, and the caveats a user must know.`
  ),
  agent("pipeline-author").ask<BuildOut>(
    `Write the runnable automation that turns one topic into one published video. Be compact: target 700-1000 lines total across all Python files.

READ: plan/architecture.md (the stage graph and data contracts are authoritative), then research/05-edit-finish.md and research/09-skill-standards.md.

WRITE only under pipeline/:
1. orchestrate.py - stage registry, run manifest with timings and exit codes, content-hash cache under .cache/, flags --dry-run --from --to --tier --project, and a dry-run that resolves and prints the whole command graph and exits 0 using only the Python standard library.
2. stage modules named exactly as the architecture names them (script, voice, music, analysis, visuals, capture, captions, mix, deliver). Each exposes build_argv(project, cfg) and a run() that returns a structured result including "skipped: tool missing".
3. adapters/ - detect() plus build_argv() for: ffmpeg, ollama, piper, xtts, ace_step or musicgen, librosa analysis, manim, blender, moviepy, davinci resolve (resolve module), obs-websocket, faster-whisper. Detection must be real (shutil.which, importlib.util.find_spec, localhost HTTP probe) and must never raise.
4. manifests/ - JSON Schema for script.json, features.json, markers.json, run manifest and project config, matching the architecture contracts.
5. config/tiers.json - the tier ladder as data: enabled adapters, model, quantisation, resolution, expected minutes per 5-minute video. Changing tier changes only this file.
6. examples/demo/ - a tiny valid project (script.json plus config) so --dry-run resolves something real.
7. README.md - install, first run, run with no GPU, run one stage by hand, debug a missing tool.

RULES: Python 3.11+, standard library only on the dry-run path, third-party imports lazy and guarded; Windows-first with pathlib, no shell=True, no bash-isms, UTF-8; no network by default and no secrets; never delete user files; output into a project directory the runner creates. Do not write under research/, plan/ or skill/.

Return the file list, what runs today versus what needs installs, and caveats.`
  ),
]);
const skillBuilt = builders[0];
const pipelineBuilt = builders[1];
log("Skill package and pipeline scripts written.");

// ---------------- phase 5 ----------------
phase("实际检查与独立审阅");
const compileCheck = await world.run("python", ["-m", "compileall", "-q", "pipeline"], { output: { tail: 5000 } });
const dryRun = await world.run("python", ["pipeline/orchestrate.py", "--dry-run"], { output: { tail: 5000 } });
log(`compileall exit ${compileCheck.exitCode}, dry-run exit ${dryRun.exitCode}`);

if (compileCheck.exitCode !== 0 || dryRun.exitCode !== 0) {
  const repair = await agent("pipeline-fixer").ask<BuildOut>(
    `Your pipeline failed two real checks. Fix the code; do not weaken the checks or stub out the stage graph.

python -m compileall -q pipeline -> exit ${compileCheck.exitCode}
${compileCheck.stdout}
${compileCheck.stderr}

python pipeline/orchestrate.py --dry-run -> exit ${dryRun.exitCode}
${dryRun.stdout}
${dryRun.stderr}

Read pipeline/ and plan/architecture.md, repair every syntax and runtime error, keep stage names matching the architecture, keep the stdlib-only dry-run rule, and make the dry-run print a resolved plan and exit 0. Write only under pipeline/. Return changed files and what was broken.`
  );
  log(`Repair: ${repair.summary}`);
  const recompile = await world.run("python", ["-m", "compileall", "-q", "pipeline"], { output: { tail: 3000 } });
  const redry = await world.run("python", ["pipeline/orchestrate.py", "--dry-run"], { output: { tail: 3000 } });
  log(`after repair: compileall ${recompile.exitCode}, dry-run ${redry.exitCode}`);
  if (recompile.exitCode !== 0 || redry.exitCode !== 0) {
    throw new Error(`pipeline still failing after repair: compileall ${recompile.exitCode}, dry-run ${redry.exitCode}`);
  }
}

let review = await agent("reviewer").ask<ReviewOut>(
  `You are the independent reviewer. You wrote none of this and owe it no loyalty.

READ: plan/architecture.md, skill/video-creator/ (all files), pipeline/ (all files), research/00-brief.md and research/90-verify-lean.md.

CHECK in this order:
1. Licence safety - does any default, example or template in the skill or pipeline point at a non-commercial model, asset or plugin? Blocking.
2. Consistency - stage names, script paths and JSON field names identical across architecture, SKILL.md, manifest.json and orchestrate.py. Quote mismatches.
3. Portability - could an agent with only a shell run this from SKILL.md plus references? Name every place it gets stuck.
4. Honesty - any capability claimed that no research file supports, or an 8 GB limitation hidden.
5. Specificity - is this genuinely about music, audio-engineering, video and realtime-graphics tutorials, or generic filler?
6. Script safety - no secrets, no shell=True, no destructive deletes, stdlib-only dry run.

Write nothing. Return pass (true only with no blocking issues), the issue list with file, problem, fix, severity, and a summary.`
);
log(`Review: ${review.pass ? "passed" : `${review.issues.length} issues`}`);

let fixRounds = 0;
let lastFix = "";
while (!review.pass && fixRounds < 1) {
  fixRounds++;
  const fixed = await agent(`fixer-${fixRounds}`).ask<BuildOut>(
    `Fix the reviewer's blocking findings. Change what is wrong; leave what is right.

FINDINGS
${JSON.stringify(review.issues)}

Only touch the files named in the findings plus any index or manifest that must stay consistent. Licence findings are blocking: replace the offending default, do not soften the wording. Keep stage names and JSON contracts aligned with plan/architecture.md. Do not delete research, plan or report files.

Return the files changed and one line per finding.`
  );
  lastFix = fixed.summary;
  review = await agent(`reviewer-2`).ask<ReviewOut>(
    `Re-review. You previously raised these findings:
${JSON.stringify(review.issues)}

Re-read the changed files, confirm each is genuinely fixed, and check the repair introduced no new inconsistency in stage names, paths, JSON fields or licence defaults. Return pass only if nothing blocking remains.`
  );
  log(`Re-review: ${review.pass ? "passed" : `${review.issues.length} remaining`}`);
}

// ---------------- phase 6 ----------------
phase("汇总报告");
const report = await agent("report-writer").ask<FinalOut>(
  `Write the master report the user reads first.

READ: plan/architecture.md, skill/video-creator/SKILL.md, skill/video-creator/references/models-and-licences.md, research/00-brief.md, the verdict section of each research/0*.md, and research/90-verify-lean.md.

WRITE REPORT.md, English, 400-600 dense lines, for a practitioner building this next week:
1. Executive summary - ten bullets, one verdict per domain, no hedging.
2. What actually works on an RTX 3070 8 GB today - one ordered install list with the installer or command for each and what breaks if you skip it.
3. The scale-up path - one table: at 16, 24 and 32 GB, what model, what quantisation, what resolution, what render time for a 5-minute video, and the single config key that changes.
4. Nine domain verdicts - motion, audio analysis, DAW, local models, edit and delivery, assets, FX, capture and controllers, skill packaging. Each: what wins, what loses, the trap, the one thing to install first. Point at the research file for detail.
5. Controllers - a price-ordered table of what pays for itself for music/audio/video/TouchDesigner teaching, with exact bindings, and the cheap first buy.
6. Free assets and FX - where the good material is, what needs attribution, what never to use commercially.
7. Licence red flags - the five to ten items in this specific stack that would have poisoned a monetised channel, with the substitute for each.
8. Effort and cost - build hours per stage, cash cost, monthly running cost at each tier.
9. Build order - week 1, week 2, week 3-4, then 60 and 90 days, each with a demoable output.
10. Open questions - only what needs the user, with a recommendation and the cost of guessing wrong.
11. Appendix - file map of everything produced, and a provenance note on what was verified live versus assumed.

Every tool named must appear in a research file; prices and licences must match references/models-and-licences.md, not the raw surveys. No padding. Write only REPORT.md. Return the path, a summary, and five highlights that change what the user does this week.`
);
log("Report written.");

return {
  newResearch: filled.map((f) => f.file),
  verifierCorrections: verify.corrections.length,
  blockedItems: verify.blocked.length,
  architecture: arch.file,
  skillFiles: skillBuilt.files.length,
  pipelineFiles: pipelineBuilt.files.length,
  dryRunExit: dryRun.exitCode,
  reviewPassed: review.pass,
  remainingIssues: review.issues.length,
  fixRounds,
  fixSummary: lastFix,
  report: report.file,
  highlights: report.highlights,
};
