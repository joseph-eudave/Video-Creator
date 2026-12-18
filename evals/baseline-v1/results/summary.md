# Baseline v1 — Bionic (LM Studio, qwen3.5-9b) vs Claude (claude-cli, sonnet)

Run 2026-12-14 on Firebat. Working tree: branch fix/local-brain-visuals at 5131246, 113 uncommitted paths
(`git status --short`). Runner: `evals/baseline-v1/run.py` (uncommitted). Deviation from run-plan.md: the local
model is the owner's LM Studio model (Bionic), not Ollama, as the owner asked. Same variation pick per brief for
both models. A planner that returned more than one lesson had only its first lesson written.

Rows: 12 briefs, 15 brief × language. Bionic's compound-interest and EV-vs-gas briefs failed (the model looped
past the 4,000-token reply cap twice), recorded and not retried.

## Level 1 — hard gates (of 15)

| Gate | Bionic | Claude |
|---|---|---|
| All gates | **0** | 5 |
| Validator clean after revise loop | 0 | 15 |
| Fact-check: nothing left flagged | 5 | 6 |
| Length inside the format window | 0 | 13 |
| Math recomputes | 12 | 15 |
| No off-field music/sound words | 13 | 14 (telegraph: "rhythm", Morse — likely a false positive of the word list) |
| Planned exactly 1 lesson when asked | 2 of 12 briefs | 12 of 12 |

Parity rule (100 % for both) is not met by either model; Claude's misses are mostly reviewer flags still open
after its single revision round, and one lesson 10 s under 180 s.

## Level 2 — measured (means per row)

| Measure | Bionic | Claude |
|---|---|---|
| Wall time per brief | 838 s | 421 s |
| Model calls | 14.1 | 7.2 |
| Revision rounds | 10.8 | 2.1 |
| Distinct visual beat types | 4.4 | 10.9 |
| Share of "statement" beats | 0.39 | 0.04 |
| Readability (Flesch / Fernández-Huerta) | 68.8 | 73.5 |
| Total run time (all briefs) | 161 min | 80 min |

## Level 3 — blind pairwise (Claude judge, both orders; 13 pairs)

| Question | Bionic win or tie |
|---|---|
| 1 First-time viewer understands | 0 % |
| 2 Hook keeps watching | 15 % (wins: compressor and inflation Shorts) |
| 3 One idea, ends on a takeaway | 0 % |
| 4 Analogies and visuals fit the topic | 0 % |
| 5 Beats match the narration | 15 % (2 ties) |

Parity rule (≥ 45 %) is not met on any question.

## Where Bionic loses most

1. **The revise loop shrinks the script.** Each revision returns fewer segments; every script used all its
   rounds and ended far too short (8–40 s against 60 s or 240 s). Example: history-short-printing ended as one
   sentence twice ("Before 1440, books were rare luxury items."), ~6 s.
2. **It ignores "plan exactly 1 lesson"** (2–7 lessons on 10 of 12 briefs).
3. **Reply loops**: 2 of 12 briefs failed outright when a reply ran past 4,000 tokens twice.

Also: far fewer visual types and many "statement" cards; more facts left flagged.

## Level 4 — rendered (2026-12-15)

Built from the level 1-3 scripts with the same pipeline (Drama 3 voice, Manim/Blender visuals). Every build
finished; QA covers loudness, true peak, ASR match of the voice against the script, and stills. No render
flagged text overflow (the visuals stage shrinks text that would overflow and reports no failures).

| Video | Model | Built | Length | Target | LUFS | True peak | QA | ASR mean (min) |
|---|---|---|---|---|---|---|---|---|
| Bitcoin Short EN | Claude | yes | 65.4 s | Short | -14.2 | -1.5 | pass | 1.00 (1.00) |
| Bitcoin Short ES | Claude | yes | 63.6 s | Short | -14.1 | -1.5 | pass | 0.99 (0.92) |
| Bitcoin Short EN | Bionic | yes (2nd try) | 34.1 s | Short | -14.2 | -1.4 | pass | 1.00 (1.00) |
| Bitcoin Short ES | Bionic | yes (2nd try) | 25.2 s | Short | -14.1 | -1.5 | pass | 0.93 (0.82) |
| Investment cycle ES | Claude | yes | 258.7 s | lesson | -14.0 | -1.4 | fail: 3 lines mis-voiced | 0.96 (0.50) |
| Investment cycle ES | Bionic | yes | 42.3 s | lesson | -14.0 | -1.4 | pass | 0.99 (0.86) |

- Both models' scripts render cleanly; the gap is in the writing, not the build. Bionic's videos are far shorter
  than the brief (the bitcoin Short ES is 25 s, under every Shorts/Reels/TikTok minimum; the lesson is 42 s
  against a multi-minute brief), which matches its duration-gate failures at level 2.
- Claude's one QA failure is the voice engine: Drama 3 mis-read three lines of the long Spanish lesson (ASR 0.5 on
  the worst). A retake of those lines (`vc retake`) fixes it; it is not a script problem.
- Bionic's first bitcoin render failed only because of a queue bug on my side (the language list was stored
  as a string); the second try built.
- Build time is not comparable across rows (the GPU was shared with other jobs).
