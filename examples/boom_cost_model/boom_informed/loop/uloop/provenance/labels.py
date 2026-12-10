"""Closed measurement-label set. Every number in the loop carries exactly one label.

The set is closed on purpose. Extending it (e.g. firesim-rocket-f2) is an explicit
decision: call extend_labels() from the lead's config, never from a candidate path.
"""
from __future__ import annotations

import math
from typing import Iterable

BASE_LABELS = frozenset({
    "firesim-megaboom-f2", "verilator-megaboom-rtl", "verilator-megaboom-rtl-sampled",
    "verilator-megaboom-rtl-hpm", "qemu-icount", "qemu-functional", "static-asm",
    "static-gimple", "model", "anish-f2"})

_EXTRA: set[str] = set()


class LabelError(ValueError):
    pass


class MixedLabelError(LabelError):
    pass


def allowed_labels() -> frozenset[str]:
    return BASE_LABELS | frozenset(_EXTRA)


def extend_labels(labels: Iterable[str], reason: str) -> None:
    """Explicitly widen the closed set. `reason` is mandatory and kept for the audit trail."""
    if not reason or not reason.strip():
        raise LabelError("extending the closed label set requires a written reason")
    for l in labels:
        if not isinstance(l, str) or not l or l != l.strip() or " " in l:
            raise LabelError(f"bad label {l!r}")
        _EXTRA.add(l)


def reset_extensions() -> None:  # tests
    _EXTRA.clear()


def check_label(label: object) -> str:
    if not isinstance(label, str) or label not in allowed_labels():
        raise LabelError(f"label {label!r} is not in the closed label set {sorted(allowed_labels())}")
    return label


def single_label(measurements: Iterable) -> str:
    labels = {m.label for m in measurements}
    if len(labels) != 1:
        raise MixedLabelError(f"aggregation over mixed or empty labels: {sorted(labels)}")
    return labels.pop()


def geomean(values: Iterable[float]) -> float:
    vs = list(values)
    if not vs or any(not math.isfinite(v) or v <= 0 for v in vs):
        raise ValueError("geomean needs positive finite values")
    return math.exp(sum(math.log(v) for v in vs) / len(vs))


def aggregate_geomean(measurements: list) -> tuple[str, float]:
    """Geomean of same-metric, same-label measurements; raises on mixed labels/metrics."""
    label = single_label(measurements)
    metrics = {m.metric for m in measurements}
    if len(metrics) != 1:
        raise MixedLabelError(f"aggregation over mixed metrics: {sorted(metrics)}")
    return label, geomean(m.value for m in measurements)


def fmt_cell(m) -> str:
    """One report cell: value [label] n= CI seeds. No unlabeled floats leave the loop."""
    ci = "CI=NA" if m.ci95 is None else f"CI=[{m.ci95[0]:.4f},{m.ci95[1]:.4f}]"
    seeds = ",".join(map(str, m.layout_seeds)) if m.layout_seeds else "none"
    return f"{m.value:.4f} [{m.label}] n={m.n} {ci} seeds={seeds}"
