# vc3d: reference-grounded 3D models for Video-Creator

Self-contained module: code (`vc3d/`), guide (`GUIDE.md`), step cards (`STEP_CARD.md` +
`step_card.yaml` for models, `STEP_CARD_EXPLAINER.md` + `step_card_explainer.yaml` for 3D
explainer clips), local-model eval (`evals/`, `tools/local_plans.py`), knowledge base (`kb/`), MCP server (`vc3d/mcp_server.py`), template
(`templates/object/`), examples (`examples/dynamic_mic`, `examples/woofer_6in5`) and tests.

Install: `pip install -r requirements.txt` (Python 3.11+, tested on 3.13 with sand3d 1.7.0).
Tests: `python -I -m pytest -q tests` (add `-m "not slow"` to skip the Blender builds).

## In the repo
This folder is `tools/vc3d/` in Video-Creator. Renders (`examples/*/out/`) are not in git: rebuild them
with `run.py`. Five dynamic-mic reference photos have an unknown licence (sent in chat, or from a forum), so
they are kept off the public GitHub repo and listed in `.gitignore`; the refsheet still validates without
them. To rebuild the dynamic mic with them, copy `examples/dynamic_mic/refs/` from Claude's shared cloud
folder (`video-creator-3d/`) into the same folder on the PC.
The `mcp` package for `vc3d/mcp_server.py` must be a version that has `mcp.server.mcpserver` (mcp 2.3 or newer; 2.5 named before was not on PyPI on 2026-12-18).

## Adding it to Video-Creator on Firebat (later step, done there)
Nothing here touches the repo. When Firebat is online:
1. Commit or stash the uncommitted Video-Creator work first, on its own branch.
2. Copy this folder into the repo (suggested: `tools/vc3d/`, keeping `examples/` as the
   object library) and add `requirements.txt` lines to the repo's requirements.
3. **3D assembly scene type:** where it now loads a Sand3D script or GLB, let it take an
   object name instead: run `run.py export examples/<name>` (or reuse the GLB in `out/`),
   load the GLB and drive the `explode_<part>` joints for the pull-apart animation; use
   `LABELS` for on-screen part names. Refuse an object whose `out/verify/report.json`
   does not say `"pass": true`.
4. **GUI:** an "Objects" list (from `list_objects`) showing verify status, with buttons
   Verify, Render views and Open report; the step queue can run `run_all` as a job.
5. **Agents:** register `python -I -m vc3d.mcp_server` as an MCP server for the GUI brain
   (Claude Code and the LM Studio model) and add `step_card.yaml` to the step engine.
6. **Script writer:** when a script names a size of a modelled object, take it from the
   object's `refsheet.json` facts (never from estimates) and cite the source.
7. **Explainer scenes:** a scene type "3D explainer" whose input is an object, a brief and
   the scene's audio. The script writer (or Bionic) writes a plan with `plan-prompt` +
   `plan-schema` (structured output), `plan-check` until ok, then `explain` with
   `"sound": "file"` pointing at the scene's narration/music. Add `step_card_explainer.yaml`
   to the step engine.
8. **Local-model test:** `python -I tools/local_plans.py --base-url http://localhost:1234/v1
   --model <LM Studio model>` (8 briefs, scored); compare with the same run on Claude.
9. Run the tests on Firebat, then render one example on the GPU to check speed (switch
   Cycles to the GPU there; frames are about 3.5 s each on CPU here).
