"""MCP server for the reference-grounded 3D step, so any agent (even a small local model)
can run the same loop: read the step card -> fill the reference sheet -> validate ->
write model.py -> verify -> fix -> render -> export.

Run:  python -I -m vc3d.mcp_server            (stdio; from the module folder)
Each tool runs ``run.py`` in a fresh process, because Blender keeps one scene per
process; the tool returns that command's JSON result.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

HERE = Path(__file__).resolve().parent.parent
EXAMPLES = HERE / "examples"
NAME = re.compile(r"^[a-z][a-z0-9_]*$")

server = MCPServer(
    name="vc3d",
    title="Reference-grounded 3D models",
    instructions=("Build 3D models of real objects whose sizes come from cited sources, and short 3D "
                  "explainer clips of them. To build a model: get_step_card first and follow it in order; "
                  "never invent a size. To make a clip of a built model: get_explainer_card first, then "
                  "list_parts, check_plan, render_explainer."),
)


def _object_dir(name: str) -> Path:
    if not NAME.match(name):
        raise ValueError("object name must be lower_snake_case, like dynamic_mic")
    d = EXAMPLES / name
    if not d.is_dir():
        raise ValueError(f"no object '{name}'; call new_object first or list_objects")
    return d


def _run(*args: str, timeout: int = 3600) -> dict:
    p = subprocess.run([sys.executable, "-I", str(HERE / "run.py"), *args], cwd=HERE,
                       capture_output=True, text=True, timeout=timeout)
    lines = [ln for ln in p.stdout.strip().splitlines() if ln.startswith("{")]
    if lines:
        out = json.loads(lines[-1])
    else:
        out = {"ok": False, "error": (p.stderr or p.stdout)[-3000:]}
    out["exit_code"] = p.returncode
    return out


@server.tool(description="Read this first: the step card (what to do, in order, and the rules).")
def get_step_card() -> str:
    return (HERE / "STEP_CARD.md").read_text()


@server.tool(description="Read a knowledge-base page: sand3d-gotchas, reference-search-and-licences, measuring-photos.")
def get_kb(page: str) -> str:
    if not NAME.match(page.replace("-", "_")):
        raise ValueError("unknown page")
    f = HERE / "kb" / f"{page}.md"
    if not f.exists():
        raise ValueError(f"unknown page; pages: {sorted(p.stem for p in (HERE / 'kb').glob('*.md'))}")
    return f.read_text()


@server.tool(description="List the objects that exist, with whether each has a sheet, a model and a passing verify.")
def list_objects() -> list[dict]:
    out = []
    for d in sorted(p for p in EXAMPLES.iterdir() if p.is_dir()):
        rep = d / "out" / "verify" / "report.json"
        out.append({"name": d.name, "refsheet": (d / "refsheet.json").exists(), "model": (d / "model.py").exists(),
                    "verified": json.loads(rep.read_text()).get("pass") if rep.exists() else None})
    return out


@server.tool(description="Start a new object from the template (lower_snake_case name).")
def new_object(name: str) -> dict:
    return _run("new", name)


@server.tool(description="Read an object's refsheet.json or model.py.")
def read_file(name: str, file: str) -> str:
    if file not in ("refsheet.json", "model.py", "refsheet.md"):
        raise ValueError("file must be refsheet.json, model.py or refsheet.md")
    return (_object_dir(name) / file).read_text()


@server.tool(description="Replace an object's refsheet.json or model.py with new text.")
def write_file(name: str, file: str, text: str) -> dict:
    if file not in ("refsheet.json", "model.py"):
        raise ValueError("file must be refsheet.json or model.py")
    if file == "refsheet.json":
        json.loads(text)  # refuse broken JSON before it lands
    (_object_dir(name) / file).write_text(text)
    return {"ok": True, "next": "validate_refsheet" if file == "refsheet.json" else "verify"}


@server.tool(description="Check the reference sheet against the rules; lists every problem.")
def validate_refsheet(name: str) -> dict:
    return _run("validate", str(_object_dir(name)))


@server.tool(description=("Measure widths on a side-view reference photo saved in the object's refs folder. "
                          "height_mm is a cited size of the whole object; z_mm are heights to read widths at."))
def measure_image(name: str, image_file: str, height_mm: float, z_mm: list[float], threshold: int = 225) -> dict:
    f = (_object_dir(name) / "refs" / Path(image_file).name)
    return _run("measure-image", str(f), "--height", str(height_mm), "--threshold", str(threshold),
                "--z", *[str(z) for z in z_mm])


@server.tool(description="Build the model once: parts, size, build time, values used by kind.")
def build(name: str) -> dict:
    return _run("build", str(_object_dir(name)))


@server.tool(description="Check every cited size and photo outline; writes out/verify/report.md and comparison pictures.")
def verify(name: str, samples: int = 32, pictures: bool = True) -> dict:
    args = ["verify", str(_object_dir(name)), "--samples", str(samples)]
    return _run(*args, *([] if pictures else ["--no-pictures"]))


@server.tool(description="Render one view from the model's VIEWS; label=True adds part labels.")
def render_view(name: str, view: str, samples: int = 48, label: bool = False) -> dict:
    return _run("render", str(_object_dir(name)), view, "--samples", str(samples), *(["--label"] if label else []))


@server.tool(description="Export GLB (with explode joints), USDA and an exploded GLB to the object's out folder.")
def export(name: str) -> dict:
    return _run("export", str(_object_dir(name)))


@server.tool(description=("Animated teardown MP4: parts slide apart, then the camera closes in and the "
                          "model's TEARDOWN 'moving' parts move with a test sound. test=True renders 6 "
                          "frames and a contact sheet first (do this before the full clip)."))
def teardown(name: str, seconds: float = 12.0, samples: int = 24, test: bool = True) -> dict:
    return _run("teardown", str(_object_dir(name)), "--seconds", str(seconds), "--samples", str(samples),
                *(["--test"] if test else []), timeout=7200)


# ---------------------------------------------------------- explainer clips
PLAN_NAME = re.compile(r"^[a-z][a-z0-9_]{0,40}$")


@server.tool(description=("Explainer clips, step 1: read the explainer step card (how to turn any explanation "
                          "about an object into a short 3D clip)."))
def get_explainer_card() -> str:
    return (HERE / "STEP_CARD_EXPLAINER.md").read_text()


@server.tool(description=("Explainer clips, step 2: the object's parts (exact names to use, on-screen labels, "
                          "which come apart, which move with sound in real life) and every choice a plan can make."))
def list_parts(name: str) -> dict:
    d = _object_dir(name)
    f = d / "out" / "parts.json"
    info = json.loads(f.read_text()) if f.exists() and f.stat().st_mtime >= (d / "model.py").stat().st_mtime \
        else _run("parts", str(d))
    from vc3d import plan
    return {"parts": info.get("parts"), "size_mm": info.get("size_mm"), "choices": plan.menu()}


@server.tool(description=("Explainer clips: a ready prompt for writing a plan for this object and brief, plus the "
                          "plan's JSON Schema (give the schema to a local model as structured output)."))
def plan_prompt(name: str, brief: str) -> dict:
    return _run("plan-prompt", str(_object_dir(name)), "--brief", brief)


@server.tool(description="Explainer clips: a starting plan for this object, to edit.")
def plan_template(name: str) -> dict:
    return _run("plan-template", str(_object_dir(name)))


@server.tool(description=("Explainer clips, step 3: check a plan (JSON text) and save it as plans/<plan_name>.json. "
                          "Safe fixes are made for you and listed in 'changes'; each item in 'problems' says "
                          "where and how to fix it. Fix and call again until ok is true."))
def check_plan(name: str, plan_name: str, plan_json: str) -> dict:
    if not PLAN_NAME.match(plan_name):
        raise ValueError("plan_name must be lower_snake_case, like how_it_makes_bass")
    d = _object_dir(name) / "plans"
    d.mkdir(exist_ok=True)
    f = d / f"{plan_name}.json"
    f.write_text(plan_json)
    return _run("plan-check", str(_object_dir(name)), str(f))


@server.tool(description=("Explainer clips, step 4: render a checked plan. test=True first: 6 frames and a contact "
                          "sheet (about a minute); look at it, then test=False for the MP4 (about 3.5 s a frame)."))
def render_explainer(name: str, plan_name: str, test: bool = True, samples: int = 24) -> dict:
    if not PLAN_NAME.match(plan_name):
        raise ValueError("plan_name must be lower_snake_case")
    f = _object_dir(name) / "plans" / f"{plan_name}.json"
    if not f.exists():
        raise ValueError(f"no plan '{plan_name}'; call check_plan first")
    return _run("explain", str(_object_dir(name)), str(f), "--samples", str(samples), "--name", plan_name,
                *(["--test"] if test else []), timeout=7200)


@server.tool(description="Everything for a finished object: validate, verify, render every view with labels, export.")
def run_all(name: str, samples: int = 32) -> dict:
    return _run("all", str(_object_dir(name)), "--samples", str(samples))


if __name__ == "__main__":
    server.run("stdio")
