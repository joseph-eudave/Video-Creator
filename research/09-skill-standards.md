# 09 — Skill standards: one package, five runtimes, one executable gate

**Scope:** the ORCHESTRATION seat, plus the SCRIPT handoff that 04 owns jointly. This file answers one question — what package format lets one skill run under Claude Code, Cursor, Codex, Gemini CLI and a bare shell agent, with machine-checkable stage manifests and a licence gate that fails closed. Slot names, tier labels and the commercial-use test come from `research/00-brief.md` and are used verbatim, not redefined.

**The rule that decides every row below:** the package is a *contract*, not a prompt. Anything an agent must not be able to skip — the tier ladder, the eleven stage names, the licence deny-list — lives in a JSON Schema or an exit code, never in prose the model may paraphrase. Prose is for navigation; the gate is code.

---

## 1. What the package has to survive

| Host | What it actually reads | Always-on context cost | Where our package plugs in |
|---|---|---|---|
| Claude Code | `<dir>/.claude/skills/<name>/SKILL.md`; body loads only on trigger | `name` + `description` only | junction from `.claude/skills/` |
| claude.ai upload / Skills API | the packaged zip, validated against the spec | same | frontmatter restricted to six spec fields |
| Cursor | `.cursor/rules/*.mdc` (frontmatter `description`, `globs`, `alwaysApply`); AGENTS.md also supported | per rule type: always, globbed, described, manual | generated `.mdc` pointer |
| Codex | an AGENTS.md chain, capped at `project_doc_max_bytes` (32 KiB default) | the whole chain, every run | generated AGENTS.md block |
| Gemini CLI | `gemini-extension.json` at the extension root, plus `skills/<name>/SKILL.md` | the `contextFileName` file | package root *is* the extension |
| Bare shell agent | whatever Markdown path you hand it | all of it | SKILL.md + `scripts/vp.py` |

Two consequences follow. First, no file is loaded the same way twice: a skill body is lazy everywhere except in AGENTS.md and `contextFileName`, so the procedure must live in SKILL.md and only a pointer may live in the eager files. Second, every host that wants to *be told* something wants a different container — but all of them accept a directory tree, and only Gemini prescribes a manifest at the root. That asymmetry is what the layout in §4 exploits.

---

## 2. Five public formats, read this run

| Format | What it fixes | Copy | Avoid |
|---|---|---|---|
| **Anthropic Agent Skills** — [docs](https://code.claude.com/docs/en/skills), [engineering post](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) | three-level progressive disclosure; `SKILL.md` + `references/` + `scripts/` + `assets/`; a metadata level the host keeps resident | the three-level split; scripts executable *without* entering context; `description` as the trigger; <500-line body | Claude-only fields in the shipped file; a body that narrates instead of instructing |
| **AGENTS.md** — [agents.md](https://agents.md/) | "README for agents"; no required fields; closest file to the edited file wins; chat prompt overrides all | plain Markdown, zero schema; nesting for subprojects; "living documentation" | putting procedure here — it is always loaded and every line is a recurring cost |
| **Cursor rules** — [cursor.com/docs/context/rules](https://cursor.com/docs/context/rules) | `.mdc` frontmatter `description` / `globs` / `alwaysApply`; four activation types; keep rules under 500 lines | description-driven activation; glob scoping; "reference files instead of copying their contents" | relying on it alone — a plain `.md` in `.cursor/rules` is *ignored*, so a `.mdc`-only copy is a one-host copy |
| **Gemini CLI extensions** — [reference](https://github.com/google-gemini/gemini-cli/blob/main/docs/extensions/reference.md) | `gemini-extension.json`: `name`, `version`, `description`, `mcpServers`, `contextFileName`, `excludeTools`, `settings[]`; `skills/<name>/SKILL.md`; `${extensionPath}` for relocatability | one JSON manifest at the package root; `${extensionPath}`-relative references; `settings[]` keeping secrets in `.env`/keychain, not the manifest | absolute paths; `allow`/`yolo` policies — Gemini CLI ignores extension-contributed approvals on purpose |
| **Codex** — [developers.openai.com/codex/guides/agents-md](https://developers.openai.com/codex/guides/agents-md) | precedence: `~/.codex/AGENTS.md` → walk root→cwd, `AGENTS.override.md` first, one file per directory, concatenated root-down | the override-file idiom for one-off behaviour; awareness of the 32 KiB cap | a root AGENTS.md that duplicates the skill body and then truncates |

**Four facts worth quoting rather than paraphrasing.** The Agent Skills spec has exactly six frontmatter fields — "`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`" — and anything else "fails with a hard error instead of ignoring the field": `Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name` (Claude Code docs, read 2026-12-06). The combined `description` + `when_to_use` text is "truncated at 1,536 characters in the skill listing". Both vendors state the same budget in almost the same words — Anthropic: "Keep `SKILL.md` under 500 lines"; Cursor: "Keep rules under 500 lines" — so treat 500 as the ceiling, not a suggestion. And Anthropic's post names the failure mode we must design against: skills carry code, so "malicious skills may introduce vulnerabilities" — which is why §7 hashes and §10 gates rather than trusting.

---

## 3. The picks

| # | Pick | Replaces | Why it wins |
|---|---|---|---|
| 1 | One package root shaped as a Gemini CLI extension, skill nested at `skills/video-pipeline/` | five parallel copies of one procedure | every host's expected path already exists inside one tree |
| 2 | Frontmatter = the six Agent Skills spec fields only | Claude-flavoured frontmatter | a spec-clean file loads in Claude Code *and* survives packaging |
| 3 | `version` under `metadata.version`, never at the top level | `version:` as a root key | `version` is not a spec field; packaging hard-fails on unknown keys |
| 4 | Adapters generated from SKILL.md by `install.py` | hand-maintained `.mdc` / AGENTS.md bridges | drift between runtimes is the failure that kills portability |
| 5 | JSON Schema 2020-12 stage manifest with `additionalProperties: false` | prose stage contracts | a typo becomes exit 4, not a plausible-looking video |
| 6 | Cache key = hash(inputs) + hash(config incl. seed) + tool version + schema version | mtime, "already ran" flags | idempotency you can test; mtime lies after checkout or copy |
| 7 | One prompt template per stage, validate → repair ×2 → exit 6 | free-form agent improvisation | bounds the loop and keeps the raw attempts for forensics |
| 8 | `vp capabilities --json` probe feeding ladder selection, substitution recorded | "should work on 8 GB" | the degradation is visible in the run manifest, not inferred |
| 9 | Licence gate as policy file + exit 3, deny by default | licence prose inside SKILL.md | prose cannot stop a render; an exit code can |
| 10 | MCP server as a six-tool facade over the same CLI | MCP-first orchestration | shell agents and CI keep working; no second implementation |

---

## 4. The layout

```
video-pipeline/                      # package root = a Gemini CLI extension directory
├── gemini-extension.json            # name, version, description, mcpServers, contextFileName
├── install.py                       # --target claude|cursor|codex|gemini|generic --root <project>
├── adapters/{cursor.mdc,agents.block.md,claude.block.md}   # templates, never hand-edited
├── skills/video-pipeline/           # the Agent Skills unit; junctioned into .claude/skills/
│   ├── SKILL.md                     # frontmatter + router, <=500 lines
│   ├── references/{stages,tiers,licences,runtimes,troubleshooting}.md
│   ├── schemas/{stage-manifest,script,features,provenance}.schema.json
│   ├── prompts/{script,voice,visuals,edit,captions}.md   # one per LLM-bearing stage
│   ├── policies/{licences.deny.json,licences.allow.json,capabilities.json}
│   ├── scripts/{vp.py,manifest.py,cache.py,licence_gate.py,capabilities.py,mcp_server.py}
│   ├── evals/{goldens/<stage>/,rubric.md,run_evals.py}
│   └── assets/brand/{logo.svg,lower_third.json,font_license.txt}
└── runs/<project>/                  # gitignored: manifests, cache, artefacts
```

`references/` holds the eleven stage contracts one section each, the tier ladder, the licence test with quoted clauses, the per-host quirks, and one section per exit code. `scripts/vp.py` is the only entry point an agent needs: `vp capabilities`, `vp stage run <stage>`, `vp validate`, `vp licence check`, `vp status`. Each subcommand prints one JSON object on stdout and diagnostics on stderr, so a shell-only agent can parse it and an MCP wrapper can forward it unchanged.

---

## 5. SKILL.md: what the frontmatter may contain

```yaml
---
name: video-pipeline
description: Build a 5-20 min YouTube cut plus 3-5 vertical Shorts from one
  timeline. Use when the task is to script, voice, capture, edit, caption,
  master or deliver an educational video about music, audio or realtime
  graphics, or to check a run's licences and tiers.
license: MIT
compatibility: Windows 10/11 x64, Python 3.11+, FFmpeg on PATH
metadata:
  version: 1.0.0
  slots: SCRIPT,VOICE,MUSIC,ANALYSIS,VISUALS,CAPTURE,FX,EDIT,MIX,CAPTIONS,DELIVER,ASSETS,ORCHESTRATION,CONTROL
  tiers: T0,T1,T2,T3,CPX
allowed-tools: Read Grep Bash(python scripts/vp.py *),Bash(ffmpeg *)
---
```

Three rules govern that block. (a) `license` is the spec's spelling and an SPDX id — MIT here, covering the gate, the schemas and the installer; the *tools the package drives* keep their own four licence fields per brief §5 and are not relicensed by this file. (b) `metadata` is a free-form map the host does not act on, which is exactly why `version`, `slots` and `tiers` belong there: the host ignores them, our tooling reads them. (c) `allowed-tools` stays because it is a spec field and it lets a Claude Code user pre-approve `vp.py` and `ffmpeg` instead of clicking through every render; it is advisory on every other host, so SKILL.md must never *depend* on it.

The body is a router, not a manual: a one-paragraph contract, the eleven stage names each pointing at `references/stages.md#<stage>`, the exit-code table, and the rule that a stage either runs, skips with a structured record, or fails — never emits a half-artefact (brief §8, interface rule 4).

---

## 6. Stage manifests as JSON Schema

Every stage writes one manifest; the manifest is what the next stage reads and what the cache keys on. Draft 2020-12, `additionalProperties: false` on every object we author ourselves:

```json
{ "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://channel.local/schemas/stage-manifest.schema.json",
  "type":"object", "additionalProperties":false,
  "required":["schema_version","stage","run_id","generated_by","inputs","outputs",
              "cache_key","tier","t0_disposition","determinism","licence_verdict"],
  "properties":{
    "schema_version":{"type":"string","pattern":"^[0-9]+\\.[0-9]+$"},
    "stage":{"enum":["script","voice","music","analysis","visuals","capture","edit","captions","mix","deliver","archive"]},
    "tier":{"enum":["T0","T1","T2","T3","CPX"]},
    "t0_disposition":{"type":"string","pattern":"^(fits|quantise:[a-z0-9_]+|offload/tile|cloud|impossible)$"},
    "generated_by":{"type":"object","additionalProperties":false,"required":["tool","version"],
                    "properties":{"tool":{"type":"string"},"version":{"type":"string"}}},
    "inputs":{"type":"array","minItems":1,"items":{"type":"object","required":["path","sha256"],
              "additionalProperties":false,"properties":{
                "path":{"type":"string","pattern":"^(?!/)(?!.*\\\\)[A-Za-z0-9._/-]+$"},
                "sha256":{"type":"string","pattern":"^[a-f0-9]{64}$"}}}},
    "outputs":{"type":"array","minItems":1,"items":{"type":"string"}},
    "cache_key":{"type":"string","pattern":"^[a-f0-9]{16,64}$"},
    "determinism":{"enum":["strict","seeded","none"]},
    "licence_verdict":{"enum":["pass","fail","not-applicable"]} } }
```

Two design notes. `additionalProperties: false` belongs only on objects *we* author; the prompt-facing schemas (`script.schema.json`) stay open at the top so a model adding a useful key is a warning in the repair loop, not a hard failure. And the eleven stage names plus five tier labels are copied into the schema as enums, so the brief's vocabulary is enforced by a validator rather than by review: renaming a stage breaks the build, which is the point.

**What I actually ran.** `python -V` → `3.13.15`; `git --version` → `2.54.0.windows.1`; `import jsonschema` → `ModuleNotFoundError`. No conforming validator is installed, so the check below is a dependency-free **stand-in** covering `required` / `type` / `enum` / `pattern` only — not a JSON Schema engine, and the schema above has not been through one.

---

## 7. Idempotency: the cache key and the seed

```
cache_key = sha256( stage, schema_version, {tool,version}, canonical(config incl. seed),
                    per input, path-sorted: sha256(bytes) ) [0:16]
```

Excluded on purpose: wall-clock, absolute paths, hostname, username, stdout order. Absolute paths would make a project unportable between the Windows box and a rented Linux GPU; a timestamp would make every rerun a miss. Canonical JSON means `sort_keys=True` and no spaces, so a key is stable across Python versions and hosts. A stage that cannot name its own version cannot compute a key, which is how brief §8's interface rule 1 enforces itself.

Seed discipline: `seed = int(sha256(project_id + "/" + stage + "/" + retry_index)[:8], 16)`, written into `config` *before* the key is computed, so a seed change is a cache miss and a seed is never re-rolled silently on retry. Each harness that consumes it sets its own RNG (`random.seed`, `np.random.default_rng`, `torch.manual_seed`); the manifest records `determinism: strict|seeded|none`, and 01 owns which engines can honestly claim `strict`.

**Measured on this machine** — `python "$env:TEMP\zwork-09-check.py"`:

```
T1   errs=0 gate=0 exit=0 key=aebdec825f59
T2   errs=0 gate=0 exit=0 key=aebdec825f59
T3   errs=0 gate=0 exit=0 key=ab6b0a09dea7
T4   errs=0 gate=1 exit=3 key=aebdec825f59 | ('visuals/lut.cube', 'denied licence cc-by-nc-4.0')
T5   errs=0 gate=1 exit=3 key=aebdec825f59 | ('visuals/font.ttf', 'no licence stated -> fail closed')
T6   errs=1 gate=0 exit=4 key=- | missing required property: schema_version
T7   errs=1 gate=0 exit=4 key=- | tier: 'T9' not one of the five tier labels
ALL MET: 7/7
```

T1/T2 are the same manifest re-validated (identical key — idempotent); T3 differs only in `seed` (key moves); T4/T5 are the commercial-use test failing closed; T6/T7 are the manifest contract rejecting drift.

---

## 8. One prompt template per stage, and the repair loop

`prompts/<stage>.md` holds exactly one template: a two-line system instruction, a `{{variables}}` block the runner fills from the input manifests, the absolute JSON Schema path, and the sentence "return only JSON matching the schema". No prose rules that duplicate the schema — duplicated rules drift.

The loop is fixed, not agentic: **generate → parse → validate → repair ×2 → fail**.

| Failure class | Example | Repairable by the model? | Action |
|---|---|---|---|
| syntax | trailing comma, prose before the JSON | yes | resend with the parser error, verbatim, attempt 2 |
| shape | missing `segments[].id`, wrong enum | yes | resend with the validator's error list, not "try again" |
| semantics | ids not unique, `sum(est_seconds)` off target by >20% | no | fail exit 5 and re-plan from the input manifest |
| policy | an asset with a denied licence | never | exit 3; an LLM may not argue with the gate |

Every attempt is written to `runs/<project>/attempts/<stage>.<n>.raw` before validation, so a failure is diagnosable without a rerun. The loop is capped at two repairs because a third costs more than a human glance at `script.md`, and because an unbounded loop on a five-minute TTS stage is an unbounded bill.

---

## 9. Capability detection and the degradation ladder

`vp capabilities --json` probes and writes `capabilities.json`:

| Probe | Command | Feeds |
|---|---|---|
| VRAM | `nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits` | tier recommendation |
| encoders | `ffmpeg -hide_banner -encoders` grep `nvenc` | DELIVER adapter choice |
| Python env | `python -c "import torch; print(torch.cuda.is_available())"` | generative slots |
| adapter versions | each adapter's `--version` | `generated_by.version`, without which no cache key |

Selection is a pure function of `capabilities.json` × the stage's declared `requires` × the ladder in brief §4: the runner takes the first adapter in the stage's `fallbacks` list whose requirements are met, and writes the substitution into the run manifest as `selected_adapter` plus `rejected[]` with reasons. A stage whose requirements cannot be met exits **7** (`STAGE_UNFULFILLABLE`) naming the missing capability. It does not silently emit a 720p placeholder and call it done.

| Exit | Meaning | Who reads it |
|---|---|---|
| 0 | artefact written, manifest valid, licence pass | next stage |
| 2 | usage / bad arguments | human |
| 3 | licence failure | human; blocks the run |
| 4 | manifest or JSON-schema violation | the agent, then the repair loop |
| 5 | semantic failure after repairs | human; re-plan |
| 6 | budget or attempt cap hit | human |
| 7 | capability missing at every rung | the ladder, then a human |

The one escape hatch: `--allow-degrade` lets a run proceed with a `quality: degraded` artefact and stamps `degraded: true` on the run manifest. Without the flag, degradation is an error — the difference between a pipeline that fails loudly and one that ships a video on the wrong beat grid.

---

## 10. Licence compliance as an executable gate

`policies/licences.deny.json` carries the brief §7 classes as data: `CC-BY-NC-*`, `CPML`, research-only, "free for personal use", editorial-only, platform-library-only, `no-licence-stated`. `licences.allow.json` carries the passes with their obligation string (the TASL string for CC BY, the NOTICE requirement for Apache-2.0). The gate walks `provenance.json` for every input the stage declares, evaluates the **field that governs the use** — code, weights, asset, plugin, per brief §5's separation rule — and returns pass/fail per record.

Three behaviours make it a gate rather than a lint. **Deny by default:** an id in neither list is a failure, not a warning (T5 above). **No empty pass:** a stage with zero provenance records fails when it declares external inputs, so "forgot to record it" cannot look like "nothing to check". **Re-checked at archive:** the `archive` stage re-runs the gate over the whole project, so an asset substituted at EDIT cannot ride in on a VISUALS pass.

The gate never asks a model anything. `vp licence check --explain <id>` prints the stored clause text and the URL it was read from; the decision is a lookup plus a hash, which is the only form of licence compliance that survives an agent that is confidently wrong.

---

## 11. Evaluation harness: goldens and human checkpoints

| Check | Catches | Runs when | Sign-off |
|---|---|---|---|
| golden byte-hash (schemas, installer, validator) | refactor drift in code we own | every commit | CI, exit 4 |
| golden semantic assert (`script.json`: N segments, ids unique; `features.json`: beat count within ±5% of tempo × duration) | model regressions that still validate | nightly, 3 fixture topics | CI, exit 5 |
| render smoke (15 s, 360p, one stage per slot) | broken FFmpeg/filter paths, missing fonts | nightly | CI |
| human checkpoint — script | a dull or wrong lesson | before VOICE spend | owner, blocks VOICE |
| human checkpoint — first 30 s of the rough cut | pacing, sync, caption legibility | before DELIVER | owner, blocks DELIVER |
| human checkpoint — new asset source | a licence the lists do not yet cover | first use of any new source | owner, blocks ASSETS |

Goldens are small and committed: schema fixtures as JSON, expected validator output as text, and one 5-second ProRes frame as PNG. Nothing in `evals/goldens/` is a model output — a golden that must be regenerated by a model is a flaky test, not a golden.

---

## 12. MCP servers versus plain CLI adapters

MCP is "an open protocol that enables seamless integration between LLM applications and external data sources and tools", JSON-RPC 2.0, stateful, with capability negotiation; servers expose resources, prompts and tools, and hosts "must obtain explicit user consent before invoking any tool" (spec revision 2025-06-18, read 2026-12-06). That is a transport for tools, not an orchestration model.

| Question | CLI adapter | MCP server |
|---|---|---|
| Host has no shell (GUI agent, hosted chat) | unusable | required |
| CI, cron, bare shell agent | first-class | overhead |
| Exit codes as the contract | native | mapped into tool errors — lossy |
| Long render (20+ min) | `&` + poll a status file | must be job-id + `vp_status`, never a blocking call |
| Secrets | env vars in the process | host keychain, per Gemini `settings[].sensitive` |
| Debuggability | rerun the exact command | replay the JSON-RPC pair |

So the CLI is the substrate and the contract; the MCP server is a **six-tool facade** — `vp_capabilities`, `vp_stage_run`, `vp_validate`, `vp_licence_check`, `vp_status`, `vp_artefact_read` — where every handler shells out to `vp.py` and returns its stdout JSON verbatim. No business logic in the server, no per-stage tool explosion (eleven tools with eleven schemas is eleven places to drift), and artefacts returned by path plus hash, never inline.

---

## 13. Two worked invocations

**A — shell-only agent.** Reads SKILL.md, then:

```
$ vp capabilities --json
{"tier":"T0","vram_gb":8,"encoders":["h264_nvenc"],"missing":[]}                # exit 0
$ vp stage run script --project ep14 --tier T0
{"stage":"script","cache":"miss","attempts":2,"outputs":["work/script.json"]}   # exit 0
$ vp stage run visuals --project ep14 --tier T0
{"error":"SCHEMA_INVALID","detail":["segments[3].id: duplicate"],"attempts":2,"repaired":false}  # exit 4
$ vp stage run visuals --project ep14 --tier T0 --repair-budget 4
{"attempts":2,"repaired":true,"cache_key":"ab6b0a09dea7"}                       # exit 0
$ vp stage run visuals --project ep14 --tier T0
{"stage":"visuals","cache":"hit","cache_key":"ab6b0a09dea7"}                    # exit 0, nothing re-rendered
$ vp licence check --project ep14 --all
{"records":37,"fail":1,"denied":[{"path":"assets/lut.cube","licence":"CC-BY-NC-4.0"}]}  # exit 3
```

**B — MCP host.** Same package, same manifests:

```
tools/list   -> vp_capabilities, vp_stage_run, vp_validate, vp_licence_check, vp_status, vp_artefact_read
vp_capabilities {"tier":"T0"}                      -> same JSON as A
vp_stage_run    {"stage":"script","project":"ep14","tier":"T0"} -> {"job":"j-7f21"}  (non-blocking)
vp_status       {"job":"j-7f21"}                   -> {"state":"done","cache":"miss"}
vp_licence_check {"project":"ep14"}                -> isError true, exit 3 preserved in structuredContent
```

The agent's whole protocol is: parse stdout, branch on the exit code, stop at 3 and name the file to the human. The cache key and manifest are byte-identical between A and B, because transport is not in the key — that is what makes "agent-agnostic" testable rather than aspirational: run both, diff the manifests, expect one difference (a `transport` field outside the key).

---

## 14. Alternatives considered and rejected

**Eleven skills, one per stage** — eleven descriptions competing for one 1,536-char trigger budget and eleven places for the tier table to rot; one skill plus eleven manifests instead. **A bespoke YAML DSL or a Makefile as orchestrator** — re-implements what the manifest already declares, gives no schema to validate against, and Make has no portable exit-code contract on Windows. **A Python library API as the public contract** — forces import, colliding with brief §7's GPL rule that copyleft tools stay behind a process boundary; the CLI is that boundary. **MCP-first, no CLI** — locks out shell agents and CI and flattens exit codes into tool errors. **One 900-line SKILL.md** — two vendors converge on <500 lines, and the body is re-read every turn. **ComfyUI graph as orchestrator** — a node graph is a UI artefact with no exit codes and no schema; it stays behind the `visuals` adapter, owned by 01 and 04.

---

## Verdict

Ship **one package, `video-pipeline/`, whose root is a Gemini CLI extension and whose `skills/video-pipeline/` child is a spec-clean Agent Skills unit**, with `install.py` generating the Claude junction, the Cursor `.mdc`, the Codex AGENTS.md block and the generic pointer from that single SKILL.md — nothing hand-maintained twice, and `version` under `metadata.version` because the spec's six fields have no `version` and a seventh field hard-fails packaging. The nine contracts in §3 rows 2–10 are the substance: a 2020-12 manifest schema with `additionalProperties: false` and the eleven stage names as an enum, a cache key over input hashes plus config plus tool version, one prompt per stage behind a validate/repair-twice/exit-6 loop, a capability probe feeding a recorded ladder substitution, and a deny-by-default licence gate that exits 3 and is re-run at archive. The one thing I would drop is the MCP server — 120 lines of facade that buys only the hosted-GUI case, so it ships disabled until a host needs it. The biggest risk is not the format but the **eager files**: AGENTS.md and `contextFileName` load on every turn under a 32 KiB Codex ceiling, so a contributor pasting `references/stages.md` into them silently truncates the tier rules — CI must diff those files against generated output and fail on hand edits. I did not build the package; I ran the licence gate, manifest checks and cache-key behaviour as a dependency-free stand-in (7/7 above), and the schema has not been through a conforming validator. Four claims remain unverified.

## Unverified

1. **Cursor page branding.** `cursor.com/docs/context/rules` rendered as "Grok Build" with `.grok/rules/` paths and x.ai asset URLs while documenting `.cursor/rules/*.mdc`. Cause unknown (rebrand, doc migration or mis-serve); the mechanics quoted are the page's own words. The design does not depend on it, because we ship a pointer.
2. **Schema conformance.** `import jsonschema` → `ModuleNotFoundError: No module named 'jsonschema'`. The excerpt in §6 was never validated by a conforming draft 2020-12 implementation; the 7/7 result covers a hand-written subset (`required`, `type`, `enum`, `pattern`).
3. **MCP revision currency.** The page served at `https://modelcontextprotocol.io/specification/2025-06-18` states "Version 2025-06-18"; I did not check whether a later revision exists.
4. **Gemini CLI version floor.** The extension reference shows `skills/<name>/SKILL.md` without stating which CLI release began loading it, so no version is claimed here.

Unverified: 4 claims — Cursor page branding anomaly; JSON Schema 2020-12 conformance of the manifest schema; whether 2025-06-18 is the newest MCP revision; the Gemini CLI version that first reads `skills/` inside an extension.
