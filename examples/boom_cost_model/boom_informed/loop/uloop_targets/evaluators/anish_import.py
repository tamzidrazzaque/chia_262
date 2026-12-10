"""anish_import [anish-f2]: read-only import of Anish's published headline records (GCC 13.2, tune boom). Never mixed with ours.
Source of truth is data/anish_reference.json (transcribed from HANDOFF.md) or a user-supplied JSON of the same shape."""
from __future__ import annotations

import json
from pathlib import Path

from .._compat import EvalResult, EvalTicket, Measurement
from ..util import PKG


class AnishImportEvaluator:
    kind = "anish-import"
    label = "anish-f2"

    def __init__(self, arch=None, path: str | Path | None = None):
        self.path = Path(path) if path else PKG / "data" / "anish_reference.json"
        self.data = json.load(open(self.path))

    def capabilities(self) -> dict:
        return {"executes": False, "read_only": True, "splits": [], "label": self.label,
                "warning": "GCC 13.2 / tune boom numbers; not results of this project; reference only"}

    def prepare(self, arch, bench, stock) -> dict:
        return {"records": [r for r in self.data["records"] if bench in r["bench"]]}

    def records(self, bench: str | None = None) -> list[Measurement]:
        out = []
        for r in self.data["records"]:
            if bench and bench not in r["bench"]:
                continue
            ratio = r["selected_s"] / r["original_s"]
            out.append(Measurement(label=self.label, metric="time_ratio_selected_vs_original", value=ratio, n=r.get("n_confirmation_keys", 1),
                                   ci95=None, variance=None, split="final", input=r["input"], execution="full", layout_seeds=(),
                                   control_id=r.get("compiler_id", "original"), raw={k: v for k, v in r.items()}))
        return out

    def submit(self, req) -> EvalTicket:
        raise RuntimeError("anish_import is read-only: use records()")

    def poll(self, t) -> str:
        return "DONE"

    def result(self, t) -> EvalResult:
        return EvalResult(ticket=t, measurements=self.records())
