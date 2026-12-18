import copy
import json
from pathlib import Path

import pytest

from vc3d import refsheet as rs
from vc3d.dims import Dims

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ["dynamic_mic", "woofer_6in5"]


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_validate(name):
    sheet = rs.load(ROOT / "examples" / name / "refsheet.json")
    assert rs.validate(sheet) == []


def _sheet(tmp_path, mutate):
    src = ROOT / "examples" / "dynamic_mic"
    data = json.loads((src / "refsheet.json").read_text())
    mutate(data)
    (tmp_path / "refs").mkdir()
    for im in data["images"]:
        f = src / im["file"]
        if f.exists():                      # private references are not in the public repo
            (tmp_path / im["file"]).write_bytes(f.read_bytes())
    (tmp_path / "refsheet.json").write_text(json.dumps(data))
    return rs.load(tmp_path / "refsheet.json", strict=False)


def test_stated_fact_needs_quote(tmp_path):
    def m(d):
        d["facts"][0].pop("quote")
    assert any("no quote" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_unknown_source_rejected(tmp_path):
    def m(d):
        d["facts"][0]["source"] = "nowhere"
    assert any("unknown source" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_kept_image_needs_free_licence(tmp_path):
    def m(d):
        d["images"][0]["use"] = "kept"
        d["images"][0]["licence"] = "All rights reserved"
    assert any("licence" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_changed_image_detected(tmp_path):
    def m(d):
        d["images"][0]["sha256"] = "0" * 64
    assert any("sha256" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_part_driven_by_unknown_fact(tmp_path):
    def m(d):
        d["parts"][0]["driven_by"].append("made_up_size")
    assert any("unknown fact" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_estimate_needs_reason(tmp_path):
    def m(d):
        d["estimates"][0]["why"] = ""
    assert any("why" in p for p in rs.validate(_sheet(tmp_path, m)))


def test_dims_records_kinds():
    D = Dims.for_model(ROOT / "examples" / "woofer_6in5" / "model.py")
    assert D.fact("outer_diameter") == 165
    assert D.est("spoke_count") == 6
    kinds = {v["kind"] for v in D.used().values()}
    assert "stated" in kinds and "estimated" in kinds


def test_dims_refuses_unknown():
    D = Dims.for_model(ROOT / "examples" / "woofer_6in5" / "model.py")
    with pytest.raises(Exception):
        D.fact("not_in_the_sheet")
    with pytest.raises(Exception):
        D.est("outer_diameter")  # a fact is not an estimate


def test_private_reference_may_be_missing_but_a_shareable_one_may_not(tmp_path):
    """Unknown-licence modelling-only photos stay off the public repo; a CC/PD picture must be there."""
    def m(d):
        d["images"].append({"id": "sent_photo", "view": "top", "licence": "Unknown; private", "author": "Unknown",
                            "use": "modelling_only", "page_url": "sent in chat", "file": "refs/not_here.jpg"})
        d["images"].append({"id": "cc_photo", "view": "top", "licence": "CC BY 2.0", "author": "Someone",
                            "use": "modelling_only", "page_url": "https://example.org", "file": "refs/gone.png"})
    probs = rs.validate(_sheet(tmp_path, m))
    assert not any("sent_photo" in p for p in probs)
    assert any("cc_photo" in p and "not found" in p for p in probs)
    assert rs.is_private({"use": "modelling_only", "licence": "Unknown"})
    assert not rs.is_private({"use": "kept", "licence": "Unknown"})
