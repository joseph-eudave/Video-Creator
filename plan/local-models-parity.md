# Local models at Claude quality: what is missing (2026-12-18)

Question from the owner: what is left before a local model (LM Studio: qwen3.5-9b, NeoHorse-1-9B, Nanbeige4.3-3B)
makes animated videos as good as Claude's? Do they need skills, a RAG system, an agent infrastructure?

Short answer: not an agent. The local model already sits inside a fixed pipeline (plan, write, check, review,
build) and that suits small models better than an open tool loop. What costs the most quality today is how the
script is **written and revised**: whole-script rewrites that shrink the script, and one long reply per call.
Next come examples of good work (retrieved, not a knowledge RAG) and a look at the rendered video.

## What each side gets today

| Step | Claude (Claude Code, skill `make-animated-video`) | Local model (pipeline brain, LM Studio) |
|---|---|---|
| Rules | CLAUDE.md, the skill, references/craft.md, all step cards over MCP (`vc-review`) | Scripting guidelines, topic guide, the style's beats and one example in each prompt (PR #12) |
| Calls | Agent loop with tools: runs `vc`, reads logs, edits scripts, re-renders | One JSON reply per step (schema-constrained by llama.cpp grammar), no tools by design |
| Checks | Rule checks + reviewer + it reads the errors and fixes them | Same rule checks + deterministic repairs (`visuals/beats.py`, PR #12) + revise rounds |
| Sources | Web search and fetch when it wants | None in the pipeline before today; now `vc new --research` (pages fenced into the prompt, quotes checked) |
| Looks at the result | `vc review prepare` contact sheets, scores every criterion, retakes, re-renders | Nothing after the build |
| Bespoke animation | Writes a custom `scene.py`, Blender specs, tests them | Beat DSL only (the skill says small models should stay there) |

## Baseline evidence (evals/baseline-v1)

Dec 14 (12 briefs, qwen3.5-9b "Bionic" vs Claude): all hard gates 0/15 vs 5/15; length inside the window
0/15 vs 13/15; 10.8 vs 2.1 revision rounds; 4.4 vs 10.9 beat types; 0 % blind wins on understanding.

Dec 18, one Spanish lesson brief (`econ-lesson-circulo`, 240 s target), today's code (PR #12 visual repairs):

| Model | Result | Time | Calls | Revisions | Est. length | Beat types | Statement share | Facts left flagged |
|---|---|---|---|---|---|---|---|---|
| Claude (Dec 14) | written | 813 s | 10 | 3 | 210 s | 14 | 0.04 | 2 |
| qwen3.5-9b (Dec 14) | written | 1587 s | 20 | 14 | 39 s | 3 | 0.70 | 0 |
| qwen3.5-9b | failed: a writer reply ran past 600 s | 896 s | 2 | - | - | - | - | - |
| NeoHorse-1-9B (Qwen3.5 fine-tune) | failed: the 1st ES revision ran past 600 s | 1469 s | 13 | 7 | - | - | - | - |
| Nanbeige4.3-3B | written | 494 s | 21 | 14 | 22 s | 3 | 0.00 | 3 |

- PR #12 worked on pictures: Nanbeige wrote scene/equation/bars beats, no text slides (statement share 0.70 -> 0).
- Length did not move: every local script still ends at 9-16 % of the target. Each revision returns fewer and
  shorter segments (Nanbeige: 6 one-sentence segments). This is the same failure as Dec 14.
- Both 9B models time out on a single long reply: normal replies take 60-100 s, then one revision runs past
  600 s without reaching the 4,000-token cap. Likely the constrained JSON (the big script schema as a grammar)
  slowing down a runaway reply; not proven yet.
- Spanish from the 3B model has non-words ("reinvierde"). Claude: 1 run of each, so these are signals, not rates.

## Gaps, ranked by quality cost

1. **How the script is written and revised (highest cost).** Today: one call writes the whole script, each
   revision rewrites the whole script. Small models shorten on every rewrite and sometimes run away.
   Fix: code owns the structure. (a) Outline with a word budget per segment (code computes it from the
   target). (b) The model writes 2-3 segments per call. (c) A revision returns only the failing segments, code
   merges them. (d) Under the budget: "expand s03, s05 with one example each", never a full rewrite.
   (e) Keep the best valid version, not the last. This fixes the length gate and the timeouts, and cuts calls.
2. **Per-model profiles (like Game-Anything's settings file).** `config/model-profiles.json` per model key:
   guidance level (full / short step cards), segments per call, temperature, max tokens, timeout, thinking,
   context, examples to include, and which roles stay local (e.g. reviewer on a bigger model). Today every
   model gets the same prompt and limits. Small, and item 1 needs it.
3. **Examples of good work, retrieved (a small RAG over our own scripts, not a knowledge base).** Index the
   approved Claude-written segments (evals/results/claude-cli, topics) with the embedding model LM Studio
   already has (nomic-embed-text v1.5) and put the 2-3 closest good segments for each beat type in the
   prompt. Targets beat variety (3 vs 14 types) and tone. Facts come from the web step instead.
4. **Sources (done today).** `vc new --research` gives any model web pages, fenced and numbered, with quotes
   checked. Next: the fact-check step should cite these pages instead of relying on what the model remembers.
5. **Spanish quality.** A grammar/spelling pass (LanguageTool, LGPL, local server) on ES scripts, and a
   minimum of ~9B for Spanish writing. The 3B model is fine for checks, not for ES narration.
6. **Looking at the result.** Claude reviews contact sheets (REVIEW_STEP_CARD). qwen3.5-9b ships a vision
   projector (mmproj in its LM Studio folder), so a local review of stills is possible. Worth it only after
   1-3: the writing gap is larger than the picture gap.
7. **Agent loop and tool schemas: not needed in the pipeline.** A fixed, code-driven sequence with small JSON
   steps suits 3-9B models better than an open tool loop, and the brain stays tool-less (prompt-injection
   rule). For interactive use, LM Studio now has web search over MCP; the `vc-review` step-card server can be
   added to the same `mcp.json`.

Skills / step guides already exist (step cards over MCP); local models need them shorter and per step,
which is item 2's guidance level.
