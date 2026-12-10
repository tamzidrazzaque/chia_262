"""S7 decide [cpu]: search-split only. Writes decision.json; never reads holdout/final."""
from __future__ import annotations

from ..chia_compat import ChiaFunction
from ..config import thaw
from ..interfaces import Measurement
from ..policy import Decision, decide as policy_decide, prune_gate
from .common import env


@ChiaFunction(num_cpus=1, max_retries=0)
def decide(run_dir: str, arch_path: str, cand_id: str, role: str, measurements: list, anchor_ratio: float = 1.0) -> dict:
    e = env(run_dir, arch_path)
    ms = [Measurement.from_json(m) for m in measurements]
    d = policy_decide(ms, role, thaw(e.arch.policy), anchor_ratio)
    out = {"cand_id": cand_id, **d.to_json(), "role": role}
    e.store.put(f"cands/{cand_id}/decision.json", out)
    return out


def prune_decision(e, cand_id: str, ms: list[Measurement]) -> dict:
    ic = next((m for m in ms if m.metric.startswith("icount_ratio")), None)
    if ic is None:
        return {"cand_id": cand_id, "pruned": False, "reason": "no icount ratio available (kept)"}
    pr = float(e.arch.policy.get("prune_ratio", 1.05))
    pruned, why = prune_gate(ic.value, pr)
    out = {"cand_id": cand_id, "pruned": pruned, "reason": why, "icount_ratio": ic.value, "label": ic.label}
    e.store.put(f"cands/{cand_id}/prune.json", out)
    return out
