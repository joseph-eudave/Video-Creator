"""Minimal client for a local ComfyUI server (its own HTTP API: /prompt, /history, /view).

We do not hand-build node graphs. You export a working workflow from ComfyUI with
"Export (API)" and save it under config/comfy/. In that file, type these markers where values
should be filled in; the client replaces them before queueing:

  {{prompt}}     positive prompt text          {{negative}}   negative prompt (may stay empty)
  {{width}}      {{height}}                    {{seed}}       written into seed / noise_seed fields
Any input named seed or noise_seed is also set, so a workflow without markers still varies per call.
"""

from __future__ import annotations

import copy
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


class ComfyError(RuntimeError):
    pass


def _http(base: str, path: str, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            ctype = r.headers.get("Content-Type", "")
            return json.loads(raw) if "json" in ctype or raw[:1] in (b"{", b"[") else raw
    except urllib.error.URLError as e:
        raise ComfyError(f"ComfyUI not reachable at {base} ({e}); start ComfyUI first") from e


def alive(base: str) -> bool:
    try:
        _http(base, "/system_stats", timeout=5)
        return True
    except ComfyError:
        return False


def fill(workflow: dict, values: dict) -> dict:
    wf = copy.deepcopy(workflow)
    marks = {"{{" + k + "}}": v for k, v in values.items()}
    for node in wf.values():
        ins = node.get("inputs", {})
        for k, v in list(ins.items()):
            if isinstance(v, str):
                if v in marks:                                   # whole-field marker keeps the type (int sizes)
                    ins[k] = marks[v]
                else:
                    for m, rep in marks.items():
                        if m in v:
                            v = v.replace(m, str(rep))
                    ins[k] = v
            if k in ("seed", "noise_seed") and "seed" in values and not isinstance(v, list):
                ins[k] = int(values["seed"])
    return wf


def run(base: str, workflow: dict, out_dir: Path, prefix: str, timeout_s: int = 900) -> list[Path]:
    """Queue the workflow, wait for it, download every output image into out_dir."""
    cid = uuid.uuid4().hex
    res = _http(base, "/prompt", {"prompt": workflow, "client_id": cid})
    if "error" in res:
        raise ComfyError(f"ComfyUI rejected the workflow: {json.dumps(res)[:600]}")
    pid = res["prompt_id"]
    t0 = time.time()
    while True:
        hist = _http(base, f"/history/{pid}")
        if pid in hist:
            entry = hist[pid]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise ComfyError(f"ComfyUI run failed: {json.dumps(status.get('messages'))[:600]}")
            if status.get("completed", True):
                break
        if time.time() - t0 > timeout_s:
            raise ComfyError(f"ComfyUI did not finish in {timeout_s}s")
        time.sleep(1.5)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for node_out in entry.get("outputs", {}).values():
        for im in node_out.get("images", []):
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""),
                                        "type": im.get("type", "output")})
            data = _http(base, f"/view?{q}", timeout=120)
            p = out_dir / f"{prefix}{len(files) + 1}{Path(im['filename']).suffix or '.png'}"
            p.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
            files.append(p)
    if not files:
        raise ComfyError("the workflow produced no images (does it end in a SaveImage node?)")
    return files
