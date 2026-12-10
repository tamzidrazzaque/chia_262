"""S8 freeze + S9 final_eval. After freeze no proposals; the holdout is opened exactly once (hash-logged)."""
from __future__ import annotations

import time
from typing import Any

from .. import registry
from ..chia_compat import ChiaFunction
from ..config import thaw
from ..interfaces import Measurement
from ..policy import aggregate_seeds, three_key
from ..provenance.hashing import sha_obj
from ..provenance.store import RunStore
from ..splits import default_final_plan, layout_seeds
from .build import build_binary
from .common import STOCK_ID, env, final_rel, load_compiler
from .evaluate import evaluate
from .validate import validate_functional


def pick_winner(store: RunStore) -> dict | None:
    cands: list[dict] = []
    base = store.path("cands")
    for d in sorted(base.iterdir()) if base.exists() else []:
        dec = store.get(f"cands/{d.name}/decision.json", None)
        prop = store.get(f"cands/{d.name}/proposal.json", None)
        if not dec or dec.get("verdict") != "accept" or not prop or prop.get("null_control"):
            continue
        cands.append({"cand_id": d.name, "decision": dec, "proposal": prop})
    if not cands:
        return None
    top = min(cands, key=lambda c: c["decision"]["ratio"])
    hi = (top["decision"].get("ci95") or [None, top["decision"]["ratio"]])[1]
    # parsimony against selection noise: among accepted candidates statistically tied with the best (ratio inside the
    # best's CI), prefer the one with the fewest changed knobs, then fewer aware knobs, then the lowest ratio.
    tied = [c for c in cands if c["decision"]["ratio"] <= hi]
    best = min(tied, key=lambda c: (len(c["proposal"]["knob_assignment"]), c["decision"]["ratio"]))
    return best


@ChiaFunction(num_cpus=1, max_retries=0)
def freeze(run_dir: str, arch_path: str, bench: str) -> dict:
    e = env(run_dir, arch_path)
    if e.store.exists("frozen.json"):
        return e.store.get("frozen.json")
    w = pick_winner(e.store)
    preds = sorted((r["cand_id"], r["sha256"]) for r in e.store.read_jsonl("predictions.jsonl"))   # timestamps excluded: content-addressed
    fz: dict[str, Any] = {"bench": bench, "arch_hash": e.arch.hash, "frozen_at": time.time(), "winner": None,
                          "predictions_sha256": sha_obj(preds), "n_predictions": len(preds)}
    if w is not None:
        spec = load_compiler(e, w["cand_id"])
        b = e.store.get(f"cands/{w['cand_id']}/binary.{bench}.s0.json", None)
        fz["winner"] = {"cand_id": w["cand_id"], "assignment": w["proposal"]["knob_assignment"],
                        "source_id": w["proposal"]["source_id"], "conventional": w["proposal"]["conventional"],
                        "compiler_id": spec.compiler_id, "prefix": spec.prefix, "flags": list(spec.extra_flags),
                        "binary_sha256": (b or {}).get("sha256"), "search_decision": w["decision"],
                        "prediction": (e.store.prediction(w["cand_id"]) or {}).get("prediction"),
                        "decision_files": (b or {}).get("decision_files", [])}
    fz["layout_seeds"] = list(layout_seeds(e.arch, "final"))
    fz["sha256"] = sha_obj(fz | {"frozen_at": 0})
    e.store.put("frozen.json", fz)
    return fz


def pick_evaluator(arch, step: dict):
    for role in step["roles"]:
        for spec in arch.evaluators_by_role(role):
            return spec
    return None


@ChiaFunction(num_cpus=1, max_retries=0)
def final_eval(run_dir: str, arch_path: str, bench: str, step: dict, wait_s: float = 0.0, cand_id: str | None = None) -> dict:
    """One plan step: held-out windows | full train | full ref. Winner AND control are relinked with each seed."""
    e = env(run_dir, arch_path)
    fz = e.store.get("frozen.json")
    cid = cand_id or (fz["winner"] or {}).get("cand_id")
    if cid is None:
        return {"state": "NO_WINNER", "step": step["name"]}
    e.store.open_holdout(fz["sha256"])
    rel = final_rel(bench, step["name"], cid)
    prev = e.store.get(rel, None)
    if prev and prev.get("state") == "DONE":
        return prev
    spec = pick_evaluator(e.arch, step)
    if spec is None:
        out = {"state": "UNSUPPORTED", "step": step["name"], "reason": f"no enabled evaluator with role in {step['roles']}"}
        e.store.put(rel, out)
        return out
    ev = registry.EVALUATORS.create(spec.kind, e.arch, spec, run_dir)
    caps = ev.capabilities()
    if step["input"] == "ref" and not caps.get("supports_ref", False):
        out = {"state": "UNSUPPORTED", "step": step["name"], "evaluator": spec.id, "label": spec.label,
               "reason": f"evaluator {spec.id} does not support the ref input"}
        e.store.put(rel, out)
        return out
    seeds = list(step.get("seeds") or (0,))
    builder = registry.BUILDERS.get(e.arch.plugins["builder"])
    layout_ok = bool(getattr(builder, "supports_layout_seed", True))
    if not layout_ok and len(seeds) > 1:
        seeds = [0]
    per_seed, states = [], []
    for s in seeds:
        for c in (STOCK_ID, cid):
            build_binary(run_dir, arch_path, c, bench, s)
        v = validate_functional(run_dir, arch_path, cid, bench, s)
        if not v["ok"]:
            out = {"state": "INVALID", "step": step["name"], "reason": f"validation failed at layout seed {s}", "validation": v}
            e.store.put(rel, out)
            return out
        r = evaluate(run_dir, arch_path, cid, bench, spec.id, step["split"], step["input"], step["execution"],
                     step.get("protocol", ""), (s,), s, wait_s)
        states.append(r["state"])
        if r["state"] == "DONE":
            ms = [Measurement.from_json(m) for m in r["measurements"] if m["metric"].startswith("time_ratio")]
            if ms:
                m0 = ms[0]
                per_seed.append(Measurement(m0.label, m0.metric, m0.value, m0.n, m0.ci95, m0.variance, m0.split, m0.input,
                                            m0.execution, (s,), m0.control_id, m0.raw))
    out: dict[str, Any] = {"step": step["name"], "evaluator": spec.id, "label": spec.label, "cand_id": cid,
                           "params": {k: step.get(k) for k in ("split", "input", "execution", "protocol")},
                           "seed_states": states, "layout_controls": "available" if layout_ok else "unavailable"}
    if all(x == "DONE" for x in states) and per_seed:
        agg = aggregate_seeds(per_seed)
        out.update(state="DONE", aggregate=agg.to_json(), per_seed=[m.to_json() for m in per_seed])
    elif any(x == "FAILED" for x in states):
        out["state"] = "FAILED"
    else:
        out["state"] = "EXTERNAL_WAIT" if "EXTERNAL_WAIT" in states else "RUNNING"
    e.store.put(rel, out)
    return out


@ChiaFunction(num_cpus=1, max_retries=0)
def confirm(run_dir: str, arch_path: str, bench: str) -> dict:
    """3-key confirmation from stored steps: search decision, held-out windows, full train."""
    e = env(run_dir, arch_path)
    fz = e.store.get("frozen.json")
    w = fz["winner"]
    if w is None:
        return {"confirmed": False, "reason": "no winner"}
    cid = w["cand_id"]
    sd = w["search_decision"]
    search = Measurement(sd["label"], "time_ratio_vs_control", sd["ratio"], sd["n"], tuple(sd["ci95"]) if sd["ci95"] else None,
                         None, "search", "train", "window-sampled", tuple(sd["layout_seeds"]))
    def get(step):
        r = e.store.get(final_rel(bench, step, cid), None)
        return Measurement.from_json(r["aggregate"]) if r and r.get("state") == "DONE" else None
    res = three_key(search, get("holdout_windows"), get("full_train"))
    e.store.put("final/confirmation.json", res)
    return res
