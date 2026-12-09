#!/usr/bin/env python3
"""Generate the per-host pointer files for this skill.

    python install.py --target . --host all --dry-run
    python install.py --target . --host cursor

Writes only pointer files. Never copies references, never deletes anything,
never edits outside the target's rule files. Idempotent: the generated blocks
carry markers and are replaced in place.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

MARK_START = "<!-- video-creator:begin (generated, do not edit) -->"
MARK_END = "<!-- video-creator:end -->"

MDC = """---
description: Local-first educational video pipeline (script, voice, music, analysis, visuals, capture, edit, captions, mix, deliver)
globs: ["**/*.json", "**/*.py", "**/*.md"]
alwaysApply: false
---

Read `skill/video-creator/SKILL.md` before starting. Run
`python pipeline/orchestrate.py --dry-run --project <episode>` to see the plan,
`capabilities` to see what this machine can do, and `licence check` before any
delivery. A blocked licence (exit 3) stops the work: name the file, do not
substitute silently.
"""

AGENTS_BLOCK = f"""{MARK_START}
## video-creator

Educational video pipeline that runs locally. Before any video work read
`skill/video-creator/SKILL.md`; the stage graph, tier rules and licence gate
live there.

```bash
python pipeline/orchestrate.py capabilities
python pipeline/orchestrate.py --dry-run --project <episode>
python pipeline/orchestrate.py run --project <episode> --tier T0
python pipeline/orchestrate.py licence check --project <episode> --all
```

Exit codes: 0 ok, 1 stage failed, 2 usage, 3 licence denied, 4 schema invalid,
5 tool missing. On 3, stop and report the path — never swap the asset.
{MARK_END}
"""

GEMINI = {
    "name": "video-creator",
    "version": "1.0.0",
    "description": "Local-first educational video pipeline",
    "contextFileName": "AGENTS.md",
    "skills": ["skills/video-creator/SKILL.md"],
}


def plan(target: Path, hosts: list[str]) -> list[dict]:
    actions = []
    if "cursor" in hosts or "all" in hosts:
        actions.append({"host": "cursor", "path": ".cursor/rules/video-creator.mdc",
                        "mode": "write", "content": MDC})
    if "codex" in hosts or "all" in hosts:
        actions.append({"host": "codex", "path": "AGENTS.md", "mode": "block",
                        "content": AGENTS_BLOCK})
    if "gemini" in hosts or "all" in hosts:
        actions.append({"host": "gemini", "path": "gemini-extension.json", "mode": "json",
                        "content": json.dumps(GEMINI, indent=2)})
    if "claude" in hosts or "all" in hosts:
        actions.append({"host": "claude", "path": os.path.expanduser("~/.claude/skills/video-creator"),
                        "mode": "hint",
                        "content": "New-Item -ItemType Junction -Path $HOME\\.claude\\skills\\video-creator -Target <skill dir>"})
    return actions


def _write_block(path: Path, block: str) -> str:
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    if MARK_START in text and MARK_END in text:
        head = text.split(MARK_START)[0].rstrip()
        tail = text.split(MARK_END)[-1].lstrip("\n")
        new = (head + "\n\n" + block + ("\n\n" + tail if tail else ""))
        path.write_text(new, encoding="utf-8")
        return "replaced"
    path.write_text((text.rstrip() + "\n\n" + block + "\n") if text else block + "\n", encoding="utf-8")
    return "appended"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="install.py")
    ap.add_argument("--target", default=".")
    ap.add_argument("--host", default="all",
                    choices=["claude", "cursor", "codex", "gemini", "all"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv[1:])

    target = Path(args.target).resolve()
    actions = plan(target, [args.host])
    if args.dry_run:
        print(json.dumps({"target": str(target), "actions": [
            {"host": a["host"], "path": a["path"], "mode": a["mode"]} for a in actions]}, indent=2))
        return 0

    for action in actions:
        if action["mode"] == "hint":
            print(f"[{action['host']}] run: {action['content']}")
            continue
        dest = target / action["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if action["mode"] == "block":
            print(f"[{action['host']}] {_write_block(dest, action['content'])} {dest}")
        else:
            dest.write_text(action["content"] + "\n", encoding="utf-8")
            print(f"[{action['host']}] wrote {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
