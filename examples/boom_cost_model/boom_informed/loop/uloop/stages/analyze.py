"""S5 analyze [cpu]: analyzer plugins + expected-vs-measured + the written explanation that feeds the next proposal."""
from __future__ import annotations

import math
from typing import Any

from .. import registry
from ..chia_compat import ChiaFunction
from ..config import thaw
from ..interfaces import BinaryArtifact, Measurement
from .common import STOCK_ID, bin_rel, env, load_proposal

NA = "not available (no analyzer/evidence provided it)"


def explain(arch, proposal: dict, prediction: dict | None, measured: Measurement | None, features: dict) -> dict:
    """Every result gets: what changed, generated instructions, microarchitecture reason, why performance moved,
    generalization risk. Fields are filled from evidence only; absent evidence is stated, never invented."""
    ids = arch.knobs.by_id()
    changes = []
    evidence = []
    for k, v in proposal.get("knob_assignment", {}).items():
        kn = ids.get(k)
        changes.append(f"{k}={v} (default {kn.default if kn else '?'}, group {kn.group if kn else '?'})")
        if kn:
            evidence += list(kn.evidence)
    exp = (prediction or {}).get("prediction", {})
    pv = None
    if measured is not None and measured.metric.startswith("time_ratio"):
        pv = {"expected_ratio": (1.0 / exp["expected_speedup"]) if exp.get("expected_speedup") else None,
              "measured_ratio": measured.value, "label": measured.label}
        if pv["expected_ratio"]:
            pv["log_error"] = math.log(measured.value) - math.log(pv["expected_ratio"])
    gen = features.get("generated_instructions")
    return {
        "what_changed": "; ".join(changes) or "nothing (control)",
        "generated_instructions": gen if gen else NA,
        "microarchitecture_reason": (exp.get("mechanism") or NA) + (f" | evidence: {evidence}" if evidence else ""),
        "why_performance_moved": ("measured vs predicted: " + str(pv)) if pv else NA,
        "generalization_risk": (exp.get("risk") or NA),
        "predicted_vs_measured": pv,
    }


@ChiaFunction(num_cpus=1, max_retries=0)
def analyze(run_dir: str, arch_path: str, cand_id: str, bench: str, layout_seed: int = 0,
            measurements: list | None = None) -> dict:
    e = env(run_dir, arch_path)
    rel = f"cands/{cand_id}/analysis.json"
    if e.store.exists(rel):
        return e.store.get(rel)
    b = BinaryArtifact.from_json(e.store.get(bin_rel(cand_id, bench, layout_seed)))
    c = BinaryArtifact.from_json(e.store.get(bin_rel(STOCK_ID, bench, layout_seed)))
    ms = [Measurement.from_json(m) for m in (measurements or [])]
    feats: dict[str, Any] = {}
    labels: dict[str, str] = {}
    for name in e.arch.plugins.get("analyzers", []) or []:
        r = registry.ANALYZERS.create(name).analyze(e.arch, bench, b, c, ms)
        feats[name] = r.get("features", {})
        labels[name] = r.get("label", "")
        if "generated_instructions" in r.get("features", {}):
            feats["generated_instructions"] = r["features"]["generated_instructions"]
    primary = next((m for m in ms if m.metric.startswith("time_ratio")), None)
    out = {"cand_id": cand_id, "bench": bench, "features": feats, "labels": labels,
           "explanation": explain(e.arch, load_proposal(e, cand_id), e.store.prediction(cand_id), primary, feats)}
    e.store.put(rel, out)
    return out
