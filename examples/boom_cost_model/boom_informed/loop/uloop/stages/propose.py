"""S6 propose [llm_cpu/cpu]: Proposer over CandidateSources. Writes proposal.json and SHA-PINS the prediction
BEFORE any build. The context contains search-split data only."""
from __future__ import annotations

import json
from pathlib import Path

from ..candidates import make_cand_id, normalize
from ..chia_compat import ChiaFunction
from ..config import thaw
from ..interfaces import ProposalContext
from ..proposers.composite import build_proposer
from ..provenance import prereg
from ..provenance.store import PreregistrationError
from ..splits import strip_holdout
from .common import STOCK_ID, env


def history_rows(store) -> list[dict]:
    """Search-split-only history of every candidate in this run dir (what the proposer may see)."""
    rows = []
    base = store.path("cands")
    if not base.exists():
        return rows
    for d in sorted(base.iterdir()):
        cid = d.name
        if cid == STOCK_ID or not (d / "proposal.json").exists():
            continue
        prop = json.loads((d / "proposal.json").read_text())
        row = {"cand_id": cid, "knob_assignment": prop["knob_assignment"], "source_id": prop["source_id"],
               "prediction": (store.prediction(cid) or {}).get("prediction"),
               "decision": store.get(f"cands/{cid}/decision.json", None),
               "prune": store.get(f"cands/{cid}/prune.json", None), "measurements": [], "state": prop.get("state")}
        ev = d / "evals"
        if ev.exists():
            for f in sorted(ev.glob("*.json")):
                rec = json.loads(f.read_text())
                if rec.get("state") == "DONE":
                    row["measurements"] += rec.get("measurements", [])
        an = store.get(f"cands/{cid}/analysis.json", None)
        if an:
            row["analysis"] = an.get("explanation")
        rows.append(row)
    return strip_holdout(rows)


@ChiaFunction(num_cpus=1, max_retries=0)
def propose(run_dir: str, arch_path: str, bench: str, round_idx: int, k: int = 3, mode: str | None = None,
            features: dict | None = None, anchor: dict | None = None, budget_left: dict | None = None,
            proposer_cfg: list | None = None, keep_control: bool = False, rng_seed: int = 0) -> list[str]:
    e = env(run_dir, arch_path)
    rel = f"rounds/round-{round_idx:03d}.json"
    if e.store.exists(rel):                          # idempotent: a replayed round returns the same candidates
        return e.store.get(rel)["cand_ids"]
    base = e.store.get("base.json")
    hist = history_rows(e.store)
    seen = frozenset(h["cand_id"] for h in hist)
    seen_bins = frozenset(p.stem.split(".", 1)[-1] for p in e.shared.path("bin_index").glob("*.json")) if e.shared.path("bin_index").exists() else frozenset()
    ctx = ProposalContext(arch=e.arch, bench=bench, knobs=e.arch.knobs.enabled(mode), features=features or {},
                          history=hist, anchor=anchor or {"assignment": {}, "ratio": 1.0}, budget_left=budget_left or {},
                          seen_binary_sha256=seen_bins, seen_cand_ids=seen, rng_seed=rng_seed)
    cfgs = proposer_cfg if proposer_cfg is not None else thaw(e.arch.plugins.get("proposers")) or None
    prop = build_proposer(e.arch, cfgs, log_dir=str(e.store.path("prompts")), keep_control=keep_control)
    props = prop.propose(ctx, k)
    cand_ids, rejected = [], []
    for p in props:
        norm = normalize(e.arch, p.knob_assignment)
        errs = e.arch.knobs.validate_assignment(norm, mode)
        perr = prereg.validate_prediction(p.prediction) if not errs else []
        if not norm:
            errs.append("empty assignment equals stock")
        cid = make_cand_id(e.arch, base["gcc_id"], norm)
        if cid in seen or cid in cand_ids:
            errs.append("duplicate candidate")
        if errs or perr:
            rejected.append({"assignment": norm, "source_id": p.source_id, "errors": errs + perr})
            continue
        # prediction first (sha-pinned), only then the proposal becomes a buildable candidate
        sha = prereg.register(e.store, cid, p.prediction)
        e.store.put(f"cands/{cid}/proposal.json", {
            "cand_id": cid, "knob_assignment": norm, "rationale": p.rationale, "source_id": p.source_id,
            "conventional": p.conventional, "mode": mode, "round": round_idx, "prediction_sha256": sha,
            "null_control": p.source_id == "null_control", "bench": bench})
        cand_ids.append(cid)
    e.store.put(rel, {"cand_ids": cand_ids, "rejected": rejected, "fallbacks": getattr(prop, "fallbacks", [])})
    return cand_ids
