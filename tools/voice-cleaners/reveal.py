"""After listening: match answers.json to the hidden key and add the result to report.md.

  python reveal.py --out out [--answers out/blind/answers.json]
"""
import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--answers")
    a = ap.parse_args()
    out = Path(a.out)
    key = json.loads((out / "blind" / "key.json").read_text(encoding="utf-8"))
    ans_path = Path(a.answers) if a.answers else out / "blind" / "answers.json"
    if not ans_path.exists():
        dl = Path.home() / "Downloads" / "answers.json"
        ans_path = dl if dl.exists() else ans_path
    ans = json.loads(ans_path.read_text(encoding="utf-8"))
    best, bad, per = Counter(), Counter(), []
    for cid, labels in key.items():
        inv = {v: k for k, v in labels.items()}
        r = ans.get(cid, {})
        b = inv.get(r.get("best")) if r.get("best") else None
        if b:
            best[b] += 1
        for L in r.get("bad", []):
            if L in inv:
                bad[inv[L]] += 1
        per.append(f"| {cid} | {b or '-'} | {', '.join(inv[L] for L in r.get('bad', []) if L in inv) or '-'} |")
    tools = sorted(set().union(*[set(v) for v in key.values()]))
    lines = ["", "## Blind listening result", "", "| tool | picked as best | flagged |", "|---|---|---|"]
    lines += [f"| {t} | {best[t]} | {bad[t]} |" for t in sorted(tools, key=lambda t: (-best[t], bad[t]))]
    lines += ["", "| clip | best | flagged |", "|---|---|---|"] + per
    with open(out / "report.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
