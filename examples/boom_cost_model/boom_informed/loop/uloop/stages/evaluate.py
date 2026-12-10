"""S4 evaluate: pluggable evaluator ladder; mandatory same-backend control; idempotent on EvalRequest.key().
Returns state DONE | EXTERNAL_WAIT | FAILED (+ measurements). Never executes external lanes."""
from __future__ import annotations

import time
from typing import Any

from .. import registry
from ..chia_compat import ChiaFunction
from ..interfaces import BinaryArtifact, EvalRequest, EvalResult, EvalTicket, Measurement
from ..provenance.store import HoldoutError, PreregistrationError
from .common import STOCK_ID, bin_rel, env


def make_evaluator(e, evaluator_id: str):
    spec = e.arch.evaluator(evaluator_id)
    if not spec.enabled:
        raise ValueError(f"evaluator {evaluator_id} is disabled")
    ev = registry.EVALUATORS.create(spec.kind, e.arch, spec, e.run_dir)
    if ev.label != spec.label:
        raise ValueError(f"evaluator {evaluator_id}: backend label {ev.label!r} != arch label {spec.label!r}")
    return ev, spec


def build_request(e, cand_id: str, bench: str, split: str, inp: str, execution: str, protocol: str,
                  seeds: tuple[int, ...], seed: int = 0) -> EvalRequest:
    b = BinaryArtifact.from_json(e.store.get(bin_rel(cand_id, bench, seed)))
    c = BinaryArtifact.from_json(e.store.get(bin_rel(STOCK_ID, bench, seed)))
    return EvalRequest(e.arch.id, bench, b, c, split, inp, execution, protocol, tuple(seeds))


@ChiaFunction(num_cpus=1, max_retries=0)
def evaluate(run_dir: str, arch_path: str, cand_id: str, bench: str, evaluator_id: str, split: str = "search",
             inp: str = "train", execution: str = "window-sampled", protocol: str = "",
             seeds: tuple = (), layout_seed: int = 0, wait_s: float = 0.0, poll_s: float = 0.5) -> dict:
    e = env(run_dir, arch_path)
    if split in ("holdout", "final") and not e.store.holdout_opened():
        raise HoldoutError(f"{split}-split evaluation requires the holdout to be opened by freeze()/final_eval")
    ev, spec = make_evaluator(e, evaluator_id)
    prep = f"prepared/{evaluator_id}.{bench}.json"
    if not e.store.exists(prep):          # once per (evaluator, bench): cache stock windows/checkpoints etc.
        stock = BinaryArtifact.from_json(e.store.get(bin_rel(STOCK_ID, bench, layout_seed)))
        e.store.put(prep, {"prepare": ev.prepare(e.arch, bench, stock) or {}, "at": time.time()})
    req = build_request(e, cand_id, bench, split, inp, execution, protocol or spec.protocol, tuple(seeds), layout_seed)
    key = req.key()
    eval_id = f"{evaluator_id}.{key[:12]}"
    rel = f"cands/{cand_id}/evals/{eval_id}.json"
    if e.store.exists(rel):
        rec = e.store.get(rel)
        if rec["state"] == "DONE":
            return rec
    cached = e.store.cache_get(key) if rec_cacheable(spec) else None
    if cached is not None:
        out = dict(cached, cache_hit=True)
        _record(e, cand_id, eval_id, out, req)
        return out
    if req.binary.dedup_of and req.binary.dedup_of != STOCK_ID:
        # identical code+layout to an earlier candidate: reuse its result instead of re-measuring
        prior = _find_prior(e, req.binary.dedup_of, evaluator_id, split, inp, execution, protocol or spec.protocol)
        if prior is not None:
            out = dict(prior, dedup_of=req.binary.dedup_of, state="DONE")
            _record(e, cand_id, eval_id, out, req)
            return out
    t = ev.submit(req)
    deadline = time.time() + wait_s
    state = ev.poll(t)
    while state in ("PENDING", "RUNNING") and time.time() < deadline:
        time.sleep(poll_s)
        state = ev.poll(t)
    out: dict[str, Any] = {"eval_id": eval_id, "evaluator": evaluator_id, "label": ev.label, "role": spec.role,
                           "state": state, "ticket": EvalTicket(t.backend, t.key, state, t.where).to_json(),
                           "split": split, "input": inp, "execution": execution, "bench": bench,
                           "control_sha256": req.control.sha256, "binary_sha256": req.binary.sha256, "key": key}
    if state == "DONE":
        res: EvalResult = ev.result(t)
        for m in res.measurements:
            _check_measurement(m, ev, req)
        out["measurements"] = [m.to_json() for m in res.measurements]
        out["notes"] = res.notes
        if rec_cacheable(spec):
            e.store.cache_put(key, {k: out[k] for k in out})
    elif state == "FAILED":
        out["error"] = getattr(ev, "last_error", lambda t: "")(t) if callable(getattr(ev, "last_error", None)) else ""
    _record(e, cand_id, eval_id, out, req)
    return out


def rec_cacheable(spec) -> bool:
    return spec.role != "final" or spec.kind != "f2_request"


def _check_measurement(m: Measurement, ev, req: EvalRequest) -> None:
    if m.label != ev.label:
        raise ValueError(f"measurement label {m.label!r} != evaluator label {ev.label!r}")
    if m.execution != req.execution:
        raise ValueError(f"measurement execution {m.execution!r} != requested {req.execution!r} (a full run must not be reported as sampled or vice versa)")
    if m.split != req.split or m.input != req.input:
        raise ValueError(f"measurement split/input {m.split}/{m.input} != request {req.split}/{req.input}")
    if m.metric.startswith(("time_ratio", "icount_ratio")) and m.control_id != req.control.sha256:
        raise ValueError("ratio measurement without a same-backend control (control_id mismatch)")


def _record(e, cand_id: str, eval_id: str, out: dict, req: EvalRequest) -> None:
    out.setdefault("eval_id", eval_id)
    if cand_id == STOCK_ID:
        e.store.put(f"cands/{cand_id}/evals/{eval_id}.json", out)
        return
    e.store.put_eval(cand_id, eval_id, out)
    if out.get("state") == "EXTERNAL_WAIT":
        e.store.put(f"cands/{cand_id}/tickets/{eval_id}.json", out)


def _find_prior(e, prior_cand: str, evaluator_id: str, split: str, inp: str, execution: str, protocol: str):
    d = e.store.path(f"cands/{prior_cand}/evals")
    if not d.exists():
        return None
    import json
    for f in sorted(d.glob(f"{evaluator_id}.*.json")):
        rec = json.loads(f.read_text())
        if rec.get("state") == "DONE" and rec["split"] == split and rec["input"] == inp and rec["execution"] == execution:
            return rec
    return None
