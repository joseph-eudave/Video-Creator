#!/usr/bin/env python3
"""vp — one topic in, one published cut out.

    vp run --project ep14 --tier T0 --dry-run
    vp run --project ep14 --from analysis --to mix
    vp licence check --project ep14 --all
    vp capabilities
    vp validate --project ep14

Exit codes: 0 ok · 2 usage · 3 licence denied · 4 schema invalid ·
            5 required tool missing · 6 repair budget exhausted.

The dry-run path is standard library only and never writes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import adapters  # noqa: E402
import licence  # noqa: E402
import schema  # noqa: E402
import stages  # noqa: E402

EXIT_OK, EXIT_USAGE, EXIT_LICENCE, EXIT_SCHEMA, EXIT_MISSING, EXIT_REPAIR = 0, 2, 3, 4, 5, 6
EXIT_STAGE = 1


def _load_project(project: Path) -> dict:
    cfg = project / "project.json"
    if not cfg.exists():
        return {}
    try:
        return json.loads(cfg.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        return {}


def _hash_file(path: Path) -> str:
    if not path.exists():
        return "absent"
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()[:16]


def _cache_key(stage: dict, project: Path, cfg: dict, tier: str) -> str:
    parts = [stage["name"], tier, json.dumps(cfg, sort_keys=True)]
    for rel in stage.get("inputs", []):
        parts.append(f"{rel}:{_hash_file(project / rel)}")
    h = hashlib.sha256("|".join(parts).encode("utf-8"))
    return h.hexdigest()[:12]


def _check_schema(stage: dict, project: Path) -> int:
    rel = stage.get("schema")
    if not rel:
        return EXIT_OK
    for out in stage.get("outputs", []):
        doc = project / out
        if doc.exists():
            errors = schema.validate_file(str(doc), str(ROOT / rel))
            if errors:
                print(json.dumps({"stage": stage["name"], "error": "SCHEMA_INVALID",
                                  "detail": errors}, ensure_ascii=False))
                return EXIT_SCHEMA
    return EXIT_OK


def _select(all_stages: list[dict], frm: str | None, to: str | None) -> list[dict]:
    names = [s["name"] for s in all_stages]
    start = names.index(frm) if frm in names else 0
    end = names.index(to) + 1 if to in names else len(names)
    return all_stages[start:end]


def cmd_run(args) -> int:
    project = Path(args.project).resolve()
    if not project.exists():
        print(json.dumps({"error": "project not found", "project": str(project)}))
        return EXIT_USAGE
    manifest = stages.load_manifest()
    cfg = stages.load_tier(args.tier)
    snap = adapters.snapshot()
    selected = _select(manifest, args.frm, args.to)
    cache_dir = project / ".cache"
    rc = EXIT_OK
    results = []

    for stage in selected:
        key = _cache_key(stage, project, cfg, args.tier)
        plan_d = stages.plan(stage, project, cfg, snap, args.tier)
        cached = (cache_dir / f"{stage['name']}.json")
        hit = False
        if cached.exists() and not args.force:
            try:
                stored = json.loads(cached.read_text(encoding="utf-8-sig"))
                outputs_present = all((project / o).exists() for o in stage.get("outputs", []))
                hit = (stored.get("key") == key
                       and stored.get("result", {}).get("ok") is True
                       and outputs_present)
            except json.JSONDecodeError:
                hit = False

        if args.dry_run:
            row = {"stage": stage["name"], "mode": plan_d["mode"],
                   "available": plan_d["available"], "cache": "hit" if hit else "miss",
                   "argv": plan_d["argv"], "note": plan_d["note"], "key": key}
            results.append(row)
            if args.json:
                print(json.dumps(row, ensure_ascii=False))
            else:
                status = "ok" if plan_d["available"] else "MISSING"
                head = f"{stage['name']:<9} {plan_d['mode']:<10} {status:<8} {'hit' if hit else 'miss':<4}"
                cmd = " ".join(plan_d["argv"]) if plan_d["argv"] else (plan_d["note"] or "")
                print(f"{head} {cmd[:110]}")
            continue

        if hit:
            print(json.dumps({"stage": stage["name"], "cache": "hit"}))
            results.append({"stage": stage["name"], "cached": True})
            continue

        if stage["name"] == "deliver":
            lic = licence.check(str(project))
            if lic["exit_code"] != 0:
                print(json.dumps({"error": "LICENCE_DENIED", "denied": lic["denied"]},
                                 ensure_ascii=False, indent=2))
                return EXIT_LICENCE

        res = stages.execute(stage, plan_d, project)
        results.append(res)
        print(json.dumps(res, ensure_ascii=False))
        if res.get("ok") and not res.get("stopped"):
            cache_dir.mkdir(exist_ok=True)
            (cache_dir / f"{stage['name']}.json").write_text(
                json.dumps({"key": key, "at": int(time.time()), "result": res}), encoding="utf-8")

        if res.get("stopped"):
            rc = EXIT_OK
            break
        if not res.get("ok"):
            exit_seen = res.get("exit")
            if res.get("missing") or exit_seen == 5:
                rc = EXIT_MISSING
            elif exit_seen == 6:
                rc = EXIT_REPAIR
            elif exit_seen == 3:
                rc = EXIT_LICENCE
            else:
                rc = EXIT_STAGE
            break
        code = _check_schema(stage, project)
        if code != EXIT_OK:
            return code

    if args.dry_run:
        print(json.dumps({"dry_run": True, "stages": len(results), "tier": args.tier,
                          "gpu": snap["gpu"].get("name"), "free_mb": snap["gpu"].get("free_mb")},
                         ensure_ascii=False))
    return rc


def cmd_capabilities(args) -> int:
    snap = adapters.snapshot()
    payload = {"tier_suggested": snap["tier_suggested"], "gpu": snap["gpu"],
               "binaries": {k: v["present"] for k, v in snap["binaries"].items()},
               "modules": snap["modules"],
               "tiers_available": list(json.loads(
                   (ROOT / "config" / "tiers.json").read_text(encoding="utf-8"))["tiers"].keys())}
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return EXIT_OK


def cmd_licence(args) -> int:
    project = Path(args.project).resolve()
    if args.all:
        return licence.gate(str(project), None)
    return licence.gate(str(project), args.platform)


def cmd_validate(args) -> int:
    project = Path(args.project).resolve()
    manifest = stages.load_manifest()
    failures = 0
    for stage in manifest:
        if not stage.get("schema"):
            continue
        for out in stage.get("outputs", []):
            doc = project / out
            if doc.exists():
                errors = schema.validate_file(str(doc), str(ROOT / stage["schema"]))
                if errors:
                    failures += len(errors)
                    print(json.dumps({"file": out, "errors": errors}, ensure_ascii=False))
    print(json.dumps({"valid": failures == 0, "failures": failures}))
    return EXIT_OK if failures == 0 else EXIT_SCHEMA


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vp", description="local-first educational video pipeline")
    sub = p.add_subparsers(dest="command")

    run = sub.add_parser("run", help="run stages in order")
    run.add_argument("--project", default=".")
    run.add_argument("--tier", default="T0", choices=["T0", "T1", "T2", "T3", "CPX"])
    run.add_argument("--from", dest="frm", default=None)
    run.add_argument("--to", dest="to", default=None)
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--force", action="store_true")
    run.add_argument("--json", action="store_true")

    lic = sub.add_parser("licence", help="licence gate")
    lic_sub = lic.add_subparsers(dest="licence_command")
    check = lic_sub.add_parser("check", help="check the project's records")
    check.add_argument("--project", default=".")
    check.add_argument("--all", action="store_true")
    check.add_argument("--platform", default=None)

    cap = sub.add_parser("capabilities", help="what this machine can do")
    cap.add_argument("--json", action="store_true")

    val = sub.add_parser("validate", help="validate existing artefacts")
    val.add_argument("--project", default=".")

    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    known = {"run", "licence", "capabilities", "validate"}
    if not argv:
        argv = ["run", "--dry-run"]
    elif argv[0] not in known:
        argv = ["run"] + argv
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in ("run", None):
        return cmd_run(args)
    if args.command == "capabilities":
        return cmd_capabilities(args)
    if args.command == "validate":
        return cmd_validate(args)
    if args.command == "licence":
        if getattr(args, "licence_command", None) != "check":
            parser.parse_args(["licence", "check", "--help"])
        return cmd_licence(args)
    parser.print_help()
    return EXIT_USAGE


if __name__ == "__main__":
    raise SystemExit(main())
