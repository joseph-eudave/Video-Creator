"""Monitored test runs: hw.csv samples + metrics.jsonl stage timings -> per-stage hardware summary."""
import json
from datetime import datetime

from core import hwreport

CSV = """time,gpu_util,vram_used_mib,vram_total_mib,gpu_temp_c,gpu_power_w,sm_clock_mhz,throttle,cpu_util,ram_used_gb,ram_total_gb
2026-12-11T13:00:00,5,500,8192,45,[N/A],300,0x0000000000000000,10,12.0,39.7
2026-12-11T13:00:03,98,7900,8192,86,115.2,1800,0x0000000000000020,60,20.5,39.7
2026-12-11T13:00:06,97,7950,8192,84,110.0,1750,0x0000000000000004,55,21.0,39.7
2026-12-11T13:00:09,20,900,8192,60,40.0,900,0x0000000000000000,30,15.0,39.7
"""


def _run(tmp_path, stages):
    run = tmp_path / "run1"
    run.mkdir()
    (run / "hw.csv").write_text(CSV, encoding="utf-8")
    m = tmp_path / "metrics.jsonl"
    m.write_text("\n".join(json.dumps(s) for s in stages) + "\n", encoding="utf-8")
    return run, m


def test_stage_windows_pick_their_samples_and_flag_heat_vram_and_throttling(tmp_path):
    run, m = _run(tmp_path, [
        {"t": "2026-12-11T13:00:07", "kind": "stage", "stage": "voice", "lesson": "a", "lang": "en", "seconds": 5},
        {"t": "2026-12-11T13:00:09", "kind": "stage", "stage": "visuals", "lesson": "a", "lang": "en", "seconds": 1},
        {"t": "2026-12-10T10:00:00", "kind": "stage", "stage": "old", "lesson": "x", "lang": "en", "seconds": 3},
        {"t": "2026-12-11T13:00:05", "kind": "build", "seconds": 9},
    ])
    rep = hwreport.summarize(run, metrics=m)
    assert [s["stage"] for s in rep["stages"]] == ["voice", "visuals"]            # old run and non-stage lines ignored
    voice = rep["stages"][0]
    assert voice["samples"] == 2 and voice["gpu_temp_max_c"] == 86 and voice["vram_max_mib"] == 7950
    assert set(voice["throttle"]) == {"thermal (software)", "power cap"}
    assert rep["stages"][1]["gpu_temp_max_c"] == 60
    w = " | ".join(rep["warnings"])
    assert "86 C" in w and "VRAM nearly full" in w and "throttled" in w
    assert not any(x.split(": ", 1)[1].startswith("RAM") for x in rep["warnings"])
    assert rep["overall"]["gpu_power_max_w"] == 115.2                             # [N/A] power is skipped
    assert rep["minutes"] == 0.1


def test_markdown_lists_the_slowest_stage_first(tmp_path):
    run, m = _run(tmp_path, [
        {"t": "2026-12-11T13:00:04", "kind": "stage", "stage": "music", "lesson": "a", "lang": "en", "seconds": 1},
        {"t": "2026-12-11T13:00:09", "kind": "stage", "stage": "voice", "lesson": "a", "lang": "en", "seconds": 6},
    ])
    md = hwreport.to_markdown(hwreport.summarize(run, metrics=m))
    assert md.index("| voice |") < md.index("| music |")


def test_main_writes_summary_files(tmp_path, monkeypatch):
    run, m = _run(tmp_path, [])
    monkeypatch.setattr(hwreport.config, "ROOT", tmp_path / "root")
    assert hwreport.main([str(run), "--since", datetime(2026, 12, 11, 13, 0).isoformat()]) == 0
    assert (run / "summary.md").exists() and json.loads((run / "summary.json").read_text())["stages"] == []


def test_an_empty_monitor_file_still_gives_a_report(tmp_path):
    run = tmp_path / "r"
    run.mkdir()
    (run / "hw.csv").write_text(CSV.splitlines()[0] + "\n", encoding="utf-8")
    rep = hwreport.summarize(run, metrics=tmp_path / "none.jsonl")
    assert rep["overall"]["samples"] == 0 and rep["warnings"] == []
