"""Same judge for both brains: the Claude reviewer (brain role "reviewer", prompts.review_native) checks a final
Spanish script against its own English reference. Writes review.es.judge-claude.json next to the script.

  tools\\.venv\\Scripts\\python.exe judge.py <lesson dir> [<lesson dir> ...]      (run without VC_LOCAL_ONLY)
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from brain import prompts, schemas, writer as W  # noqa: E402
from brain.llm import Brain  # noqa: E402
from core import config  # noqa: E402

cfg = config.load()
judge = Brain(cfg, "reviewer", print)
for d in sys.argv[1:]:
    ldir = Path(d).resolve()
    tdir = ldir.parents[1]
    lesson = next(x for x in json.loads((tdir / "plan.json").read_text(encoding="utf-8"))["lessons"] if x["id"] == ldir.name)
    es = json.loads((ldir / "script.es.json").read_text(encoding="utf-8"))
    en = json.loads((ldir / "script.en.json").read_text(encoding="utf-8"))
    rv = judge.ask_json(prompts.review_native(es, en, "es", lesson), prompts.SYSTEM, schemas.REVIEW)
    rv["judge"] = judge.used
    (ldir / "review.es.judge-claude.json").write_text(json.dumps(rv, indent=2, ensure_ascii=False), encoding="utf-8")
    bad = [c for c in W.flagged(rv) if "duration" not in str(c.get("claim"))]
    print(f"== {tdir.name}: {len(bad)} claim(s) not correct, {len(rv.get('tone', []))} tone note(s)")
    for c in bad:
        print(f"   {c.get('segment')} {c.get('verdict')}: {c.get('claim')} -> {c.get('fix')}")
    for t in rv.get("tone", []):
        print(f"   tone: {t}")
