"""Evaluator plumbing: idempotent file-backed tickets (restartable), request keys, label guard."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .._compat import CLOSED_LABELS, EvalRequest, EvalResult, EvalTicket, Measurement
from ..util import atomic_json, ensure_dir, sha_obj

STATES = ("PENDING", "RUNNING", "DONE", "FAILED", "EXTERNAL_WAIT")


def req_key(req: EvalRequest, version: str = "") -> str:
    """Idempotency key: sha of canonical request fields + evaluator version (never of paths)."""
    try:
        k = req.key()
        if isinstance(k, str) and k:
            return sha_obj({"core_key": k, "v": version})
    except Exception:
        pass
    return sha_obj({"arch": req.arch_id, "bench": req.bench, "bin": req.binary.sha256, "ctl": req.control.sha256, "split": req.split,
                    "input": req.input, "exec": req.execution, "protocol": req.protocol, "seeds": list(req.seeds), "v": version})


class FileTickets:
    """<dir>/<key>/{ticket.json,result.json,...}. Same key -> same ticket (submit is idempotent)."""

    def __init__(self, root: str | Path):
        self.root = ensure_dir(root)

    def dir(self, key: str) -> Path:
        return ensure_dir(self.root / key[:24])

    def get(self, key: str) -> dict | None:
        p = self.dir(key) / "ticket.json"
        return json.load(open(p)) if p.exists() else None

    def put(self, key: str, d: dict) -> None:
        atomic_json(self.dir(key) / "ticket.json", d)

    def write_result(self, key: str, d: dict) -> None:
        atomic_json(self.dir(key) / "result.json", d)

    def read_result(self, key: str) -> dict | None:
        p = self.dir(key) / "result.json"
        return json.load(open(p)) if p.exists() else None


def measurement(label: str, metric: str, value: float, req: EvalRequest, *, n: int, ci95=None, variance=None,
                execution: str | None = None, layout_seeds=(), raw: dict[str, Any] | None = None) -> Measurement:
    if label not in CLOSED_LABELS:
        raise ValueError(f"label {label!r} outside the closed set")
    return Measurement(label=label, metric=metric, value=float(value), n=int(n), ci95=tuple(ci95) if ci95 else None,
                       variance=variance, split=req.split, input=req.input if req.input in ("test", "train", "ref") else "train",
                       execution=execution or req.execution, layout_seeds=tuple(layout_seeds), control_id=req.control.sha256,
                       raw=raw or {})


def to_json(m: Measurement) -> dict:
    return {"label": m.label, "metric": m.metric, "value": m.value, "n": m.n, "ci95": list(m.ci95) if m.ci95 else None,
            "variance": m.variance, "split": m.split, "input": m.input, "execution": m.execution,
            "layout_seeds": list(m.layout_seeds), "control_id": m.control_id, "raw": m.raw}


def from_json(d: dict) -> Measurement:
    return Measurement(label=d["label"], metric=d["metric"], value=d["value"], n=d["n"], ci95=tuple(d["ci95"]) if d["ci95"] else None,
                       variance=d["variance"], split=d["split"], input=d["input"], execution=d["execution"],
                       layout_seeds=tuple(d["layout_seeds"]), control_id=d["control_id"], raw=d["raw"])
