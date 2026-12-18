"""Write explainer plans with any OpenAI-compatible model server (LM Studio, Ollama, llama.cpp,
vLLM) and score them: the parity test for local models.

    python -I tools/local_plans.py --base-url http://localhost:1234/v1 --model qwen3.5-9b
    python -I tools/local_plans.py --base-url http://localhost:11434/v1 --model qwen3.5:9b --only woofer_bass

For each brief in evals/explainer_briefs.jsonl: build the prompt (run.py plan-prompt), ask the
model with the plan's JSON Schema as structured output (part names fixed to the object's
parts), check the answer, send the problems back for up to --repairs rounds, then score it.
Writes evals/runs/<model>/<brief>.json and summary.json. Needs the object's out/parts.json
(run "python -I run.py parts examples/<object>" once).
No packages beyond the standard library; nothing leaves this computer unless --base-url
points somewhere else.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from vc3d import plan, plan_eval  # noqa: E402


def ask(base_url: str, model: str, messages: list, schema: dict | None, timeout: int, key: str) -> str:
    body = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 1500}
    if schema is not None:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "explainer_plan", "strict": True, "schema": schema}}
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:1234/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key", default="local")
    ap.add_argument("--briefs", default=str(HERE / "evals" / "explainer_briefs.jsonl"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--repairs", type=int, default=2)
    ap.add_argument("--no-schema", action="store_true", help="plain text output (for servers without structured output)")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    out_dir = HERE / "evals" / "runs" / re.sub(r"[^A-Za-z0-9._-]+", "_", a.model)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for line in Path(a.briefs).read_text().splitlines():
        if not line.strip():
            continue
        b = json.loads(line)
        if a.only and b["id"] not in a.only:
            continue
        info = json.loads((HERE / "examples" / b["object"] / "out" / "parts.json").read_text())
        schema = None if a.no_schema else plan.schema(info)
        messages = [{"role": "user", "content": plan.prompt(info, b["brief"])}]
        t0, rounds, answers = time.time(), 0, []
        while True:
            rounds += 1
            text = ask(a.base_url, a.model, messages, schema, a.timeout, a.api_key)
            answers.append(text)
            r = plan.check(text, info, HERE / "examples" / b["object"])
            if r["ok"] or rounds > a.repairs:
                break
            fixes = "\n".join(f"- {p['where']}: {p['problem']}. Fix: {p['fix']}" for p in r["problems"])
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": f"The plan has problems:\n{fixes}\nWrite the whole plan again, fixed. Only the JSON."}]
        s = plan_eval.score(r, b.get("expect", {}), rounds)
        s.update({"id": b["id"], "object": b["object"], "seconds_to_answer": round(time.time() - t0, 1)})
        (out_dir / f"{b['id']}.json").write_text(json.dumps({"brief": b, "answers": answers, "check": r, "score": s}, indent=1))
        rows.append(s)
        print(json.dumps(s), flush=True)
    summary = {"model": a.model, "briefs": len(rows), "pass": sum(r["passes_check"] for r in rows),
               "first_try": sum(r["passes_check"] and r["rounds"] == 1 for r in rows),
               "mean_score": round(sum(r["score"] for r in rows) / max(1, len(rows)), 3), "rows": rows}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
