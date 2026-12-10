"""S10 novelty_ablate: automatic controls vs stock + decomposition of the winner. Emits novelty_status."""
from __future__ import annotations

from typing import Any

from ..candidates import normalize
from ..chia_compat import ChiaFunction
from ..config import thaw
from ..interfaces import CompilerSpec, Measurement
from ..policy import classify_novelty
from ..provenance import prereg
from ..provenance.hashing import sha_obj
from .build import build_binary
from .common import STOCK_ID, env, final_rel, load_compiler
from .evaluate import evaluate
from .final import pick_evaluator
from .modify import apply_candidate
from .validate import validate_functional

CONTROL_PRED = {"expected_speedup": 1.0, "mechanism": "novelty/ablation control; expected not to beat the winner",
                "expected_insn_delta": 0, "risk": "n/a"}


def decompositions(arch, assignment: dict) -> dict[str, dict]:
    """Split the winner's knobs: param_only (existing flags/params), tune_only (cost-table fields), without_aware."""
    ids = arch.knobs.by_id()
    def sub(pred):
        return {k: v for k, v in assignment.items() if pred(ids[k])}
    conv_flag = lambda k: k.group in ("param", "flag", "policy_preset") or bool((k.novelty_ref or {}).get("exact"))
    out = {"param_only": sub(conv_flag), "tune_only": sub(lambda k: k.group in ("tune_field", "vector_field") and not conv_flag(k)),
           "without_aware": sub(lambda k: not k.is_aware)}
    return {n: a for n, a in out.items() if a and a != assignment}


def _register_variant(e, name: str, assignment: dict | None, flags: list[str] | None, base: CompilerSpec) -> str:
    cid = "nov-" + sha_obj({"n": name, "a": assignment, "f": flags, "h": e.arch.hash})[:10]
    prereg.register(e.store, cid, CONTROL_PRED)
    if flags is not None:
        spec = CompilerSpec(sha_obj({"base": base.compiler_id, "flags": flags})[:16], base.prefix,
                            tuple(base.extra_flags) + tuple(flags), base.tune_name_verified, {"novelty_control": name})
        e.store.put(f"cands/{cid}/compiler.json", spec.to_json())
    else:
        e.store.put(f"cands/{cid}/proposal.json", {"cand_id": cid, "knob_assignment": assignment, "source_id": f"novelty:{name}",
                                                   "conventional": True, "mode": None, "null_control": True})
    return cid


@ChiaFunction(resources={"riscv_build": 1}, max_retries=0)
def novelty_ablate(run_dir: str, arch_path: str, bench: str, wait_s: float = 0.0) -> dict:
    e = env(run_dir, arch_path)
    fz = e.store.get("frozen.json")
    w = fz["winner"]
    if w is None:
        return {"novelty_status": "not-measured", "reason": "no winner"}
    hold = e.store.get(final_rel(bench, "holdout_windows", w["cand_id"]), None)
    if not hold or hold.get("state") != "DONE":
        return {"novelty_status": "not-measured", "reason": "winner holdout reference not available yet"}
    spec = e.arch.evaluator(hold["evaluator"])
    hp = hold["params"]
    ref = Measurement.from_json(hold["aggregate"])
    base = CompilerSpec.from_json(e.store.get(f"cands/{STOCK_ID}/compiler.json"))
    variants: dict[str, float | None] = {}
    ids: dict[str, str] = {}
    for name, flags in thaw(e.arch.isa.get("stock_controls", {}) or {}).items():
        ids[f"stock_flag:{name}"] = _register_variant(e, name, None, list(flags), base)
    for name, sub in decompositions(e.arch, w["assignment"]).items():
        cid = _register_variant(e, name, normalize(e.arch, sub), None, base)
        apply_candidate(run_dir, arch_path, cid)
        ids[name] = cid
    for vname, cid in ids.items():
        try:
            build_binary(run_dir, arch_path, STOCK_ID, bench, 0)
            build_binary(run_dir, arch_path, cid, bench, 0)
            if not validate_functional(run_dir, arch_path, cid, bench, 0)["ok"]:
                variants[vname] = None
                continue
            r = evaluate(run_dir, arch_path, cid, bench, spec.id, hp["split"], hp["input"], hp["execution"], hp["protocol"] or "", (), 0, wait_s)
            ms = [Measurement.from_json(m) for m in r.get("measurements", []) if m["metric"].startswith("time_ratio")]
            variants[vname] = ms[0].value if (r["state"] == "DONE" and ms) else None
        except Exception as ex:               # a variant that cannot be built/run is "not measured", never silently conventional
            variants[vname] = None
            e.store.append("novelty/errors.jsonl", {"variant": vname, "error": repr(ex)[:300]})
    out = classify_novelty(ref.value, variants)
    out.update({"winner_cand_id": w["cand_id"], "winner_holdout_ratio": ref.value, "label": ref.label,
                "variants": variants, "variant_ids": ids, "winner_conventional_by_source": w["conventional"]})
    e.store.put("novelty/novelty.json", out)
    return out
