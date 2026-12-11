"""Hardware report for a monitored test run (TEST RUN (MONITORED).bat).

Joins the monitor's samples (tools/hwmon.ps1 -> hw.csv) with the stage timings the build appends to
data/metrics.jsonl, and writes summary.json + summary.md next to hw.csv: per stage its duration, GPU load,
peak VRAM, peak GPU temperature and power, CPU load and peak RAM, plus warnings that point at the likely cause
of a crash or a slow run (heat, VRAM or RAM close to full, power or thermal throttling).

    python pipeline/core/hwreport.py <run dir> [--since 2026-12-11T13:00:00]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import config  # noqa: E402

# Limits for the warnings. The RTX 3070 (desktop and laptop) slows itself down around 83-87 C and shuts the
# work down well above that; 8 GB of VRAM is the hard ceiling for Drama 3 + ACE-Step on these PCs.
GPU_HOT_C = 83
VRAM_FULL = 0.95
RAM_FULL = 0.90
# NVML throttle-reason bits that mean the GPU slowed itself down (idle/app-clock bits are left out).
THROTTLE_BITS = {0x4: "power cap", 0x20: "thermal (software)", 0x40: "thermal (hardware)",
                 0x80: "power brake (hardware)", 0x8: "hardware slowdown"}


def _num(v: str):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def read_samples(path: Path) -> list[dict]:
    """hw.csv rows as dicts with a datetime and numbers (None where the monitor had no value, e.g. [N/A])."""
    rows = []
    with path.open(encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            try:
                t = datetime.fromisoformat(r["time"])
            except (KeyError, ValueError):
                continue
            row = {"t": t}
            for k, v in r.items():
                if k == "time":
                    continue
                if k == "throttle":
                    v = (v or "").strip()
                    try:
                        row[k] = int(v, 16) if v.lower().startswith("0x") else int(v or 0)
                    except ValueError:
                        row[k] = 0
                else:
                    row[k] = _num(v)
            rows.append(row)
    return rows


def read_stages(metrics: Path, since: datetime | None, until: datetime | None) -> list[dict]:
    """Stage timings from data/metrics.jsonl inside the run's window: start = end time - seconds."""
    out = []
    if not metrics.exists():
        return out
    for line in metrics.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            m = json.loads(line)
            end = datetime.fromisoformat(m["t"])
        except (ValueError, KeyError, TypeError):
            continue
        if m.get("kind") != "stage" or (since and end < since) or (until and end > until + timedelta(seconds=5)):
            continue
        secs = float(m.get("seconds") or 0)
        out.append({"stage": m.get("stage"), "lesson": m.get("lesson"), "lang": m.get("lang"),
                    "start": end - timedelta(seconds=secs), "end": end, "seconds": secs})
    return out


def _stats(rows: list[dict]) -> dict:
    def col(k):
        return [r[k] for r in rows if r.get(k) is not None]

    def avg(k):
        v = col(k)
        return round(sum(v) / len(v), 1) if v else None

    def peak(k):
        v = col(k)
        return round(max(v), 1) if v else None

    throttle = 0
    for r in rows:
        throttle |= r.get("throttle") or 0
    return {"samples": len(rows), "gpu_util_avg": avg("gpu_util"), "gpu_util_max": peak("gpu_util"),
            "vram_max_mib": peak("vram_used_mib"), "vram_total_mib": peak("vram_total_mib"),
            "gpu_temp_max_c": peak("gpu_temp_c"), "gpu_power_max_w": peak("gpu_power_w"),
            "cpu_util_avg": avg("cpu_util"), "cpu_util_max": peak("cpu_util"),
            "ram_max_gb": peak("ram_used_gb"), "ram_total_gb": peak("ram_total_gb"),
            "throttle": sorted(name for bit, name in THROTTLE_BITS.items() if throttle & bit)}


def warnings(s: dict, where: str) -> list[str]:
    w = []
    if (s.get("gpu_temp_max_c") or 0) >= GPU_HOT_C:
        w.append(f"{where}: GPU reached {s['gpu_temp_max_c']:.0f} C (hot; check cooling and dust)")
    if s.get("vram_max_mib") and s.get("vram_total_mib") and s["vram_max_mib"] >= VRAM_FULL * s["vram_total_mib"]:
        w.append(f"{where}: VRAM nearly full ({s['vram_max_mib']:.0f} of {s['vram_total_mib']:.0f} MiB)")
    if s.get("ram_max_gb") and s.get("ram_total_gb") and s["ram_max_gb"] >= RAM_FULL * s["ram_total_gb"]:
        w.append(f"{where}: RAM nearly full ({s['ram_max_gb']:.1f} of {s['ram_total_gb']:.1f} GB)")
    if s.get("throttle"):
        w.append(f"{where}: GPU throttled ({', '.join(s['throttle'])})")
    return w


def summarize(run_dir: Path, metrics: Path | None = None, since: datetime | None = None) -> dict:
    samples = read_samples(run_dir / "hw.csv")
    start = since or (samples[0]["t"] if samples else None)
    end = samples[-1]["t"] if samples else None
    stages = read_stages(metrics or (config.ROOT / "data" / "metrics.jsonl"), start, end)
    rep = {"run": run_dir.name, "start": start.isoformat() if start else None, "end": end.isoformat() if end else None,
           "minutes": round((end - start).total_seconds() / 60, 1) if start and end else None,
           "overall": _stats(samples), "stages": [], "by_stage": {}, "warnings": []}
    rep["warnings"] += warnings(rep["overall"], "overall")
    for st in stages:
        rows = [r for r in samples if st["start"] <= r["t"] <= st["end"]]
        s = _stats(rows)
        rep["stages"].append({"stage": st["stage"], "lesson": st["lesson"], "lang": st["lang"],
                              "seconds": st["seconds"], **s})
        agg = rep["by_stage"].setdefault(st["stage"], {"runs": 0, "seconds": 0.0})
        agg["runs"] += 1
        agg["seconds"] = round(agg["seconds"] + st["seconds"], 1)
        for k in ("gpu_temp_max_c", "vram_max_mib", "ram_max_gb", "gpu_power_max_w"):
            if s.get(k) is not None:
                agg[k] = max(agg.get(k) or 0, s[k])
        rep["warnings"] += warnings(s, f"{st['stage']} {st['lesson']} {st['lang']}")
    return rep


def to_markdown(rep: dict) -> str:
    o = rep["overall"]
    lines = [f"# Test run {rep['run']}", "",
             f"{rep['start']} to {rep['end']} ({rep['minutes']} min, {o['samples']} samples)", "",
             f"- GPU: load avg {o['gpu_util_avg']} % (max {o['gpu_util_max']} %), temp max {o['gpu_temp_max_c']} C, "
             f"power max {o['gpu_power_max_w']} W, VRAM max {o['vram_max_mib']} of {o['vram_total_mib']} MiB",
             f"- CPU: load avg {o['cpu_util_avg']} % (max {o['cpu_util_max']} %); RAM max {o['ram_max_gb']} of "
             f"{o['ram_total_gb']} GB",
             f"- Throttling: {', '.join(o['throttle']) or 'none'}", "",
             "## Warnings", ""]
    lines += [f"- {w}" for w in rep["warnings"]] or ["- none"]
    lines += ["", "## Time per stage (all lessons and languages)", "",
              "| stage | runs | seconds | GPU temp max | VRAM max MiB | RAM max GB |", "|---|---|---|---|---|---|"]
    for name, a in sorted(rep["by_stage"].items(), key=lambda kv: -kv[1]["seconds"]):
        lines.append(f"| {name} | {a['runs']} | {a['seconds']} | {a.get('gpu_temp_max_c', '')} | "
                     f"{a.get('vram_max_mib', '')} | {a.get('ram_max_gb', '')} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--since", help="ISO time the run started (default: first sample)")
    a = ap.parse_args(argv)
    run = Path(a.run_dir)
    rep = summarize(run, since=datetime.fromisoformat(a.since) if a.since else None)
    (run / "summary.json").write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    md = to_markdown(rep)
    (run / "summary.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
