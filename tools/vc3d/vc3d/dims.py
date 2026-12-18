"""Cited dimensions: every size a model uses comes from its reference sheet.

In a model program::

    from vc3d.dims import Dims
    D = Dims.for_model(__file__)          # loads refsheet.json next to model.py
    LENGTH = D.fact("overall_length")     # 162.0, cited
    WALL = D.est("handle_wall")           # from the sheet's estimates, marked estimated

``D.fact`` only accepts facts that exist in the sheet; ``D.est`` only estimates
that exist in the sheet (each with its reason). A bare number in a model is
allowed only for tiny cosmetic sizes (chamfers, fillets, wire thickness), and
the model lists those in ``COSMETIC`` so a reviewer can see them.

``D.used()`` returns every value the build read, so the verify report can say
which numbers are sourced and which are estimated.
"""
from __future__ import annotations

from pathlib import Path

from . import refsheet as rs


class Dims:
    def __init__(self, sheet: rs.RefSheet):
        self.sheet = sheet
        self._used: dict[str, dict] = {}

    @classmethod
    def for_model(cls, model_file: str | Path) -> "Dims":
        return cls(rs.load(Path(model_file).resolve().parent / "refsheet.json"))

    def fact(self, fid: str) -> float:
        f = self.sheet.fact(fid)
        self._used[fid] = {"value": float(f["value"]), "kind": f["kind"],
                           "confidence": f["confidence"], "source": f["source"]}
        return float(f["value"])

    def est(self, eid: str) -> float:
        e = self.sheet.estimate(eid)
        self._used[eid] = {"value": float(e["value"]), "kind": "estimated",
                           "confidence": "low", "source": None, "why": e["why"]}
        return float(e["value"])

    def used(self) -> dict[str, dict]:
        return dict(self._used)

    def summary(self) -> dict:
        kinds: dict[str, int] = {}
        for u in self._used.values():
            kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
        return {"values_used": len(self._used), "by_kind": kinds}
