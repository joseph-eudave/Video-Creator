# Agent portability

The package is a **CLI plus a manifest**, and every agent surface is a pointer to that. Nothing is maintained twice.

```
skill/video-creator/
  SKILL.md                 ← the only description anyone writes
  manifest.json            ← stages, required binaries, licence gate as data
  install.py               ← generates every pointer below
  references/*.md          ← progressive disclosure
pipeline/
  orchestrate.py           ← `vp`: the only entry point that matters
```

## 1. What each host wants

| Host | Mechanism | What install.py writes |
|---|---|---|
| Claude Code | `~/.claude/skills/<name>/` directory (or a junction) | a directory link to this folder |
| Cursor | `.cursor/rules/<name>.mdc` with frontmatter | a short `.mdc` pointing at `SKILL.md` |
| Codex | `AGENTS.md` at repo root | a delimited block, regenerated, never hand-edited |
| Gemini CLI | extension manifest + `skills/<name>/SKILL.md` | `gemini-extension.json` referencing the skill |
| opencode / others | `AGENTS.md` or a rules directory | the same delimited block |
| Bare shell agent | nothing — it reads `SKILL.md` and runs `python pipeline/orchestrate.py` | nothing needed |

**Frontmatter rule.** The Agent Skills spec defines six fields and has no `version`. A seventh top-level field can hard-fail packaging, so the version lives under `metadata.version`. Keep the description under 1,536 characters — it is the trigger budget, and eleven stage descriptions competing for it is why this ships as one skill with eleven manifests instead of eleven skills.

**Eager-file rule.** `AGENTS.md` and `contextFileName` are loaded on every turn (Codex caps at 32 KiB). If someone pastes `references/` into them, the tier rules silently truncate. CI must diff the generated block against its source and fail on hand edits.

## 2. Two invocation styles, one behaviour

**A — shell agent.**
```bash
python pipeline/orchestrate.py run --project ep14 --tier T0 --from script --to analysis
# {"stage":"analysis","cache":"miss","ok":true}            exit 0
python pipeline/orchestrate.py run --project ep14 --tier T0
# {"error":"SCHEMA_INVALID","detail":["segments[3].id duplicate"],"attempts":2}  exit 4
python pipeline/orchestrate.py licence check --project ep14 --all
# {"records":37,"fail":1,"denied":[{"path":"assets/lut.cube","licence":"CC-BY-NC-4.0"}]}  exit 3
```
The agent's whole protocol: parse stdout, branch on the exit code, stop at 3 and name the file to the human.

**B — MCP host, same package.** Six tools — `vp_capabilities`, `vp_stage_run`, `vp_status`, `vp_validate`, `vp_licence_check`, `vp_artefact_read` — wrapping the same CLI. Exit codes survive in `structuredContent`. The cache key is computed from inputs, config and tool version, not from transport, so the two styles produce byte-identical manifests. That is what makes "agent-agnostic" testable rather than aspirational: run both, diff the manifests, expect exactly one difference (a `transport` field outside the key).

Ships with the MCP server **disabled** — 120 lines of facade that buys only the hosted-GUI case.

## 3. When the agent is limited

| Limitation | Behaviour |
|---|---|
| No shell | The skill can only advise: read `references/`, produce a plan and the exact commands for a human. Say so explicitly. |
| No filesystem writes | `--dry-run` works; real runs do not. Detect, report, stop. |
| No GPU | `--tier CPX`; Kokoro/Piper, Manim, FFmpeg. No local video generation. |
| No vision | Skip the visual QC step; state that thumbnails and frame checks were not reviewed. |
| No network | Everything except stock-asset download works; `ASSETS` falls back to a local catalogue. |

Never claim a stage ran when it was skipped. A structured `{"skipped":"tool missing","tool":"blender"}` is a correct answer; a fabricated success is not.

## 4. Porting checklist

1. Copy `skill/video-creator/` and `pipeline/` into the host's workspace.
2. `python skill/video-creator/install.py --target <repo> --host all --dry-run`, read the plan.
3. Run it for real; it writes only pointer files and one link.
4. `python pipeline/orchestrate.py capabilities` — confirm the tier and adapters.
5. `python pipeline/orchestrate.py run --dry-run --project examples/demo` — must exit 0.
6. Only then run a real stage.
