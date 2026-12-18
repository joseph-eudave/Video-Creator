"""Reference sheets: the "found truth" an object model is built from.

A reference sheet is one JSON file per object (``refsheet.json``) plus a generated
markdown view (``refsheet.md``). It lists:

* ``sources``   web pages and documents read, with URL and the date they were read
* ``facts``     hard numbers, each tied to one source and a short quote from it
* ``images``    reference pictures, with licence, author and what view they show
* ``estimates`` sizes no source gives, each with the reason for the guess
* ``parts``     the parts the model must have, and which facts drive each one

Images guide the modelling only. They are never shown in a video unless their
``use`` is ``"kept"``, and only Public Domain / CC0 / CC BY / CC BY-SA images may be
kept (attribution goes in the video description).

This module has no Blender dependency, so any agent can validate a sheet quickly.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA = "vc3d.refsheet/1"
FACT_KINDS = {"stated", "measured_from_image", "derived"}
CONFIDENCE = {"high", "medium", "low"}
SOURCE_KINDS = {"spec_sheet", "manufacturer_page", "article", "encyclopedia", "image_page", "standard", "other"}
IMAGE_USES = {"modelling_only", "kept"}
KEEPABLE_LICENCES = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [0-9.]+)", re.I)


def is_private(im: dict) -> bool:
    """A modelling-only reference whose licence is unknown (a photo someone sent, a forum picture). It may be
    used to model but not shared, so it is kept off the public GitHub repo; a copy that lacks it still validates."""
    return im.get("use") == "modelling_only" and str(im.get("licence", "")).strip().lower().startswith("unknown")
CHECK_TYPES = {"extent", "width", "width_at", "count", "none"}
ID = re.compile(r"^[a-z][a-z0-9_]*$")


class RefSheetError(ValueError):
    """The sheet breaks a rule; the message lists every problem found."""


@dataclass
class RefSheet:
    path: Path
    data: dict
    problems: list = field(default_factory=list)

    @property
    def root(self) -> Path:
        return self.path.parent

    # -- lookups --------------------------------------------------------
    def fact(self, fid: str) -> dict:
        for f in self.data.get("facts", []):
            if f["id"] == fid:
                return f
        raise KeyError(f"no fact '{fid}' in {self.path.name}")

    def estimate(self, eid: str) -> dict:
        for e in self.data.get("estimates", []):
            if e["id"] == eid:
                return e
        raise KeyError(f"no estimate '{eid}' in {self.path.name}")

    def source(self, sid: str) -> dict:
        for s in self.data.get("sources", []):
            if s["id"] == sid:
                return s
        raise KeyError(f"no source '{sid}'")

    def image(self, iid: str) -> dict:
        for i in self.data.get("images", []):
            if i["id"] == iid:
                return i
        raise KeyError(f"no image '{iid}'")

    def value(self, ident: str) -> float:
        """A fact's or an estimate's value, in the sheet's units (mm unless stated)."""
        try:
            return float(self.fact(ident)["value"])
        except KeyError:
            return float(self.estimate(ident)["value"])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: str | Path, strict: bool = True) -> RefSheet:
    path = Path(path)
    if path.is_dir():
        path = path / "refsheet.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    sheet = RefSheet(path, data)
    sheet.problems = validate(sheet)
    if strict and sheet.problems:
        raise RefSheetError(f"{path}: " + "; ".join(sheet.problems))
    return sheet


def validate(sheet: RefSheet) -> list[str]:
    """Every rule a sheet must meet. Returns a list of problems (empty = valid)."""
    d, p = sheet.data, []
    if d.get("schema") != SCHEMA:
        p.append(f"schema must be '{SCHEMA}'")
    for key in ("object", "title", "units", "axis", "brand_policy"):
        if not d.get(key):
            p.append(f"missing '{key}'")
    if d.get("units") not in (None, "mm"):
        p.append("units must be 'mm'")

    ids: set[str] = set()

    def new_id(kind, i):
        if not ID.match(str(i)):
            p.append(f"{kind} id '{i}' must be lower_snake_case")
        if i in ids:
            p.append(f"duplicate id '{i}'")
        ids.add(i)

    sources = d.get("sources", [])
    if not sources:
        p.append("at least one source is required")
    for s in sources:
        new_id("source", s.get("id"))
        for key in ("title", "url", "read_on", "kind"):
            if not s.get(key):
                p.append(f"source '{s.get('id')}' missing '{key}'")
        if s.get("kind") and s["kind"] not in SOURCE_KINDS:
            p.append(f"source '{s.get('id')}' kind must be one of {sorted(SOURCE_KINDS)}")
        if s.get("url") and not str(s["url"]).startswith("https://"):
            p.append(f"source '{s.get('id')}' url must be https")
        if s.get("read_on") and not re.match(r"^\d{4}-\d{2}-\d{2}$", s["read_on"]):
            p.append(f"source '{s.get('id')}' read_on must be YYYY-MM-DD")
    source_ids = {s.get("id") for s in sources}

    images = d.get("images", [])
    image_ids = {i.get("id") for i in images}
    for im in images:
        new_id("image", im.get("id"))
        for key in ("file", "page_url", "licence", "author", "view", "use"):
            if not im.get(key):
                p.append(f"image '{im.get('id')}' missing '{key}'")
        if im.get("use") and im["use"] not in IMAGE_USES:
            p.append(f"image '{im.get('id')}' use must be one of {sorted(IMAGE_USES)}")
        if im.get("use") == "kept" and not KEEPABLE_LICENCES.match(im.get("licence", "")):
            p.append(f"image '{im.get('id')}' is kept but its licence is not PD/CC0/CC BY/CC BY-SA")
        f = sheet.root / im.get("file", "")
        if im.get("file") and not f.exists():
            if is_private(im):
                continue
            p.append(f"image '{im.get('id')}' file not found: {im['file']}")
        elif im.get("file") and im.get("sha256") and sha256(f) != im["sha256"]:
            p.append(f"image '{im.get('id')}' sha256 does not match the file")

    facts = d.get("facts", [])
    if not facts:
        p.append("at least one fact is required")
    for f in facts:
        new_id("fact", f.get("id"))
        for key in ("label", "value", "unit", "source", "kind", "confidence"):
            if f.get(key) in (None, ""):
                p.append(f"fact '{f.get('id')}' missing '{key}'")
        if f.get("kind") and f["kind"] not in FACT_KINDS:
            p.append(f"fact '{f.get('id')}' kind must be one of {sorted(FACT_KINDS)}")
        if f.get("confidence") and f["confidence"] not in CONFIDENCE:
            p.append(f"fact '{f.get('id')}' confidence must be high|medium|low")
        if f.get("kind") == "stated":
            if f.get("source") not in source_ids:
                p.append(f"fact '{f.get('id')}' cites unknown source '{f.get('source')}'")
            if not f.get("quote"):
                p.append(f"fact '{f.get('id')}' is stated but has no quote from its source")
        if f.get("kind") == "measured_from_image":
            if f.get("source") not in image_ids:
                p.append(f"fact '{f.get('id')}' measured from unknown image '{f.get('source')}'")
            if not f.get("method"):
                p.append(f"fact '{f.get('id')}' needs a 'method' (how it was measured)")
        if f.get("kind") == "derived" and not f.get("method"):
            p.append(f"fact '{f.get('id')}' is derived but has no 'method'")
        chk = f.get("check")
        if chk and chk.get("type") not in CHECK_TYPES:
            p.append(f"fact '{f.get('id')}' check type must be one of {sorted(CHECK_TYPES)}")

    for e in d.get("estimates", []):
        new_id("estimate", e.get("id"))
        for key in ("value", "unit", "why"):
            if e.get(key) in (None, ""):
                p.append(f"estimate '{e.get('id')}' missing '{key}'")

    fact_ids = {f.get("id") for f in facts} | {e.get("id") for e in d.get("estimates", [])}
    for part in d.get("parts", []):
        for ref in part.get("driven_by", []):
            if ref not in fact_ids:
                p.append(f"part '{part.get('name')}' is driven by unknown fact '{ref}'")
    return p


def to_markdown(sheet: RefSheet) -> str:
    d = sheet.data
    out = [f"# Reference sheet: {d['title']}", "",
           f"- **Object id:** `{d['object']}`",
           f"- **Archetype:** {d.get('archetype', '')}",
           f"- **Units and axes:** {d['units']}, {d['axis']}",
           f"- **Brand policy:** {d['brand_policy']}", ""]
    out += ["## Sources", "", "| id | kind | title | read on |", "|---|---|---|---|"]
    for s in d["sources"]:
        out.append(f"| `{s['id']}` | {s['kind']} | [{s['title']}]({s['url']}) | {s['read_on']} |")
    out += ["", "## Facts", "", "| id | value | kind | confidence | source | quote or method |",
            "|---|---|---|---|---|---|"]
    for f in d["facts"]:
        q = f.get("quote") or f.get("method", "")
        out.append(f"| `{f['id']}` ({f['label']}) | {f['value']} {f['unit']} | {f['kind']} | "
                   f"{f['confidence']} | `{f['source']}` | {q.replace('|', '/')} |")
    if d.get("estimates"):
        out += ["", "## Estimates (no source gives these)", "", "| id | value | why |", "|---|---|---|"]
        for e in d["estimates"]:
            out.append(f"| `{e['id']}` | {e['value']} {e['unit']} | {e['why']} |")
    if d.get("images"):
        out += ["", "## Reference images", "",
                "| id | view | licence | author | use | file |", "|---|---|---|---|---|---|"]
        for im in d["images"]:
            out.append(f"| `{im['id']}` | {im['view']} | {im['licence']} | {im['author']} | "
                       f"{im['use']} | [{im['file']}]({im['file']}) ([page]({im['page_url']})) |")
    if d.get("parts"):
        out += ["", "## Parts", "", "| part | what it is | driven by |", "|---|---|---|"]
        for part in d["parts"]:
            out.append(f"| `{part['name']}` | {part['label']} | "
                       f"{', '.join('`%s`' % r for r in part.get('driven_by', []))} |")
    out.append("")
    return "\n".join(out)


def write_markdown(sheet: RefSheet) -> Path:
    md = sheet.root / "refsheet.md"
    md.write_text(to_markdown(sheet), encoding="utf-8")
    return md
