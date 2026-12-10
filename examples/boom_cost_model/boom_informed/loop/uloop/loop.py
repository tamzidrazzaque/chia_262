"""The unified loop driver: a plain Python script over CHIA @ChiaFunction stages (the CHIA idea of a loop).
Per-benchmark mode, global mode, campaign scheduler, resumable state machine, stop/drain, disk guard.
Zero architecture-specific code: everything target-specific is an arch YAML + registered plugins."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import signal
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import stages as S
from .config import ArchConfig, snapshot_arch, thaw
from .executor import LocalExecutor, make_executor
from .interfaces import Measurement
from .policy import aggregate_seeds, geomean_measurement
from .provenance.store import RunStore
from .splits import input_ladder, layout_seeds
from .stages.common import STOCK_ID, DiskLow, disk_guard, footprint_guard
from .stages.decide import prune_decision
from .stages.propose import history_rows

WAIT_STATES = ("PENDING", "RUNNING", "EXTERNAL_WAIT")


@dataclass
class Opts:
    run_id: str = "run0"
    mode: str | None = None                 # None=all enabled knobs | conventional | aware
    iterations: int | None = None           # override arch.budgets.iterations_per_bench
    per_round: int | None = None
    null_n: int | None = None
    keep_control: bool = False
    wait_s: float = 120.0
    rng_seed: int = 0
    final: bool = True
    novelty: bool = True
    proposer_cfg: list | None = None
    max_wall_hours: float | None = None
    parallel_benchmarks: int = 2


class Stop(Exception):
    pass


class StopFlag:
    def __init__(self, *sentinels: Path):
        self.sentinels = sentinels
        self.evt = threading.Event()

    def install(self):
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM):
                signal.signal(sig, lambda *_: self.evt.set())

    def __bool__(self):
        return self.evt.is_set() or any(s.exists() for s in self.sentinels)


def eval_params(arch: ArchConfig, spec) -> dict:
    o = thaw(spec.opts)
    return {"inp": o.get("input", input_ladder(arch)["search"][0]),
            "execution": o.get("execution", "window-sampled" if spec.role in ("search", "holdout") else "full"),
            "protocol": spec.protocol or o.get("protocol", "")}


class BenchLoop:
    def __init__(self, arch: ArchConfig, bench: str, run_root: str, ex, opts: Opts, stop: StopFlag | None = None):
        self.arch, self.bench, self.ex, self.opts = arch, bench, ex, opts
        self.run_dir = str(Path(run_root) / opts.run_id / bench)
        self.store = RunStore(self.run_dir)
        self.stop = stop or StopFlag(Path(run_root) / opts.run_id / "STOP", Path(self.run_dir) / "STOP")
        self.deadline = time.time() + 3600 * (opts.max_wall_hours or float(arch.budgets.get("wall_hours", 1e9)))
        self.arch_path = ""
        self.t0 = time.time()

    # ---- helpers
    def call(self, stage, *args, cid: str = "-", **kw):
        name = getattr(stage, "__name__", str(stage))
        res = None
        return self.ex.call(stage, *args, tag=f"{self.opts.run_id}/{self.bench}/{cid}/{name}", **kw)

    def log(self, **kv):
        self.store.append("events.jsonl", {"t": time.time(), **kv})

    def set_state(self, **kv):
        st = self.store.get("state.json", {})
        st.update(kv)
        st["updated"] = time.time()
        self.store.put("state.json", st)

    def cstate(self, cid: str, state: str, **kv):
        d = self.store.get(f"cands/{cid}/state.json", {})
        d.update(state=state, updated=time.time(), **kv)
        self.store.put(f"cands/{cid}/state.json", d)
        return state

    def check_stop(self):
        if self.stop:
            raise Stop("stop requested")
        if time.time() > self.deadline:
            raise Stop("wall-hours budget exhausted")

    # ---- setup
    def setup(self) -> None:
        snap = snapshot_arch(self.arch, self.run_dir)
        self.arch_path = str(snap)
        self.set_state(phase="setup", bench=self.bench, arch=self.arch.id, arch_hash=self.arch.hash)
        disk_guard(self.arch)
        base = self.call(S.prepare_base, self.run_dir, self.arch_path)
        self.base = base
        self.call(S.build_binary, self.run_dir, self.arch_path, STOCK_ID, self.bench, 0, cid=STOCK_ID)
        v = self.call(S.validate_functional, self.run_dir, self.arch_path, STOCK_ID, self.bench, 0, cid=STOCK_ID)
        if not v["ok"]:
            raise RuntimeError(f"stock control fails functional validation: {v}")

    # ---- candidate pipeline (idempotent; every stage short-circuits on its own receipt)
    def search_evaluator(self):
        ev = self.arch.evaluators_by_role("search")
        return ev[0] if ev else None

    def advance(self, cid: str) -> str:
        self.check_stop()
        a, rd, ap, b = self.arch, self.run_dir, self.arch_path, self.bench
        prev = self.store.get(f"cands/{cid}/state.json", {}).get("state")
        if prev in ("decided", "pruned", "invalid", "identical_to_control", "unrankable", "failed"):
            return prev
        try:
            self.call(S.apply_candidate, rd, ap, cid, cid=cid)
            self.cstate(cid, "compiled")
            seeds = layout_seeds(a, "search")
            bins = {}
            for s in seeds:
                for c in (STOCK_ID, cid):
                    bins[(c, s)] = self.call(S.build_binary, rd, ap, c, b, s, cid=cid)
            self.cstate(cid, "built")
            if bins[(cid, 0)].get("dedup_of") == STOCK_ID:
                self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "identical", "promote": False, "ratio": 1.0,
                                                              "reason": "binary identical to control (dedup)", "label": "none", "n": 0})
                return self.cstate(cid, "identical_to_control")
            v = self.call(S.validate_functional, rd, ap, cid, b, 0, cid=cid)
            if not v["ok"]:
                self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "invalid", "promote": False, "ratio": None,
                                                              "reason": f"functional validation failed: {v.get('checks')}", "label": v.get("label", ""), "n": 0})
                return self.cstate(cid, "invalid")
            self.cstate(cid, "validated")
            # R1 prune rungs (never rank)
            for spec in a.evaluators_by_role("prune"):
                p = eval_params(a, spec)
                r = self.call(S.evaluate, rd, ap, cid, b, spec.id, "search", p["inp"], p["execution"], p["protocol"], (), 0,
                              self.opts.wait_s, cid=cid, resources=_res(spec))
                if r["state"] in WAIT_STATES:
                    return self.cstate(cid, "eval_wait", waiting=spec.id)
                if r["state"] == "FAILED":
                    return self.cstate(cid, "failed", reason=f"prune evaluator {spec.id} failed: {r.get('error','')}")
                pd = prune_decision(S.common.env(rd, ap), cid, [Measurement.from_json(m) for m in r["measurements"]])
                if pd["pruned"]:
                    return self.cstate(cid, "pruned", reason=pd["reason"])
            spec = self.search_evaluator()
            if spec is None:
                self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "unrankable", "promote": False, "ratio": None,
                                                              "label": "none", "n": 0,
                                                              "reason": "arch has no enabled search-role evaluator; prune-only evidence cannot rank"})
                return self.cstate(cid, "unrankable")
            p = eval_params(a, spec)
            per_seed = []
            for s in seeds:
                r = self.call(S.evaluate, rd, ap, cid, b, spec.id, "search", p["inp"], p["execution"], p["protocol"], (s,), s,
                              self.opts.wait_s, cid=cid, resources=_res(spec))
                if r["state"] in WAIT_STATES:
                    return self.cstate(cid, "eval_wait", waiting=spec.id)
                if r["state"] == "FAILED":
                    return self.cstate(cid, "failed", reason=f"search evaluator {spec.id} failed: {r.get('error','')}")
                ms = [Measurement.from_json(m) for m in r["measurements"] if m["metric"].startswith("time_ratio")]
                if ms:
                    m0 = ms[0]
                    per_seed.append(Measurement(m0.label, m0.metric, m0.value, m0.n, m0.ci95, m0.variance, m0.split, m0.input,
                                                m0.execution, (s,), m0.control_id, m0.raw))
            if not per_seed:
                return self.cstate(cid, "failed", reason="search evaluator returned no time_ratio measurement")
            m = aggregate_seeds(per_seed) if len(per_seed) > 1 or True else per_seed[0]
            anchor = self.store.get("state.json", {}).get("anchor", {})
            self.call(S.analyze, rd, ap, cid, b, 0, [m.to_json()], cid=cid)
            d = self.call(S.decide, rd, ap, cid, spec.role, [m.to_json()], float(anchor.get("ratio", 1.0)), cid=cid)
            prop = self.store.get(f"cands/{cid}/proposal.json", {})
            if prop.get("null_control") and d.get("promote"):
                d["promote"] = False                       # null candidates never become the anchor
                self.store.put(f"cands/{cid}/decision.json", d)
            return self.cstate(cid, "decided", verdict=d["verdict"])
        except DiskLow:
            raise
        except Stop:
            raise
        except Exception as e:                              # candidate failure is feedback, infra failure stops the run
            if _is_infra(e):
                raise
            self.log(event="candidate_failed", cand=cid, error=repr(e)[:400])
            self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "error", "promote": False, "ratio": None,
                                                          "label": "none", "n": 0, "reason": repr(e)[:300]})
            return self.cstate(cid, "failed", reason=repr(e)[:300])

    # ---- generalized seed candidate (current generalized cost model evaluated per benchmark with the same pipeline)
    def seed_generalized(self) -> list[str]:
        g = thaw(self.arch.raw.get("generalized") or {})
        if not g or not g.get("assignment"):
            return []
        from .candidates import make_cand_id, normalize
        from .provenance import prereg
        norm = normalize(self.arch, g["assignment"])
        errs = self.arch.knobs.validate_assignment(norm, None)
        if errs or not norm:
            raise ValueError(f"arch.generalized invalid: {errs}")
        cid = make_cand_id(self.arch, self.base["gcc_id"], norm)
        if not self.store.exists(f"cands/{cid}/proposal.json"):
            pred = g.get("prediction") or {"expected_speedup": 1.0, "mechanism": "generalized cost model baseline",
                                           "expected_insn_delta": 0, "risk": "n/a"}
            sha = prereg.register(self.store, cid, pred)
            self.store.put(f"cands/{cid}/proposal.json", {"cand_id": cid, "knob_assignment": norm, "rationale": "current generalized cost model",
                                                          "source_id": "generalized", "conventional": True, "mode": None, "round": -1,
                                                          "prediction_sha256": sha, "null_control": False, "bench": self.bench})
        return [cid]

    def run_cands(self, cids: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        with cf.ThreadPoolExecutor(max_workers=max(1, int(self.arch.budgets.get("max_inflight", 1)))) as pool:
            futs = {cid: pool.submit(self.advance, cid) for cid in cids}
            for cid, f in futs.items():
                out[cid] = f.result()
        return out

    def update_anchor(self, cids: list[str]) -> None:
        st = self.store.get("state.json", {})
        anchor = st.get("anchor") or {"assignment": {}, "ratio": 1.0, "cand_id": None}
        for cid in cids:                                   # promotion in candidate order = deterministic on resume
            d = self.store.get(f"cands/{cid}/decision.json", None)
            if d and d.get("verdict") == "accept" and d.get("ratio") is not None and d["ratio"] < anchor["ratio"] * (1 - float(self.arch.policy.get("promote_delta", 0.005))):
                prop = self.store.get(f"cands/{cid}/proposal.json", {})
                if not prop.get("null_control"):
                    anchor = {"assignment": prop["knob_assignment"], "ratio": d["ratio"], "cand_id": cid}
        self.set_state(anchor=anchor)

    # ---- the per-benchmark loop
    def search(self) -> dict:
        a = self.arch
        budget = self.opts.iterations if self.opts.iterations is not None else int(a.budgets["iterations_per_bench"])
        per_round = self.opts.per_round or int(a.budgets.get("proposals_per_round", 3))
        null_n = self.opts.null_n if self.opts.null_n is not None else int(a.budgets.get("null_control_n", 0))
        all_cids: list[str] = []
        seeded = self.seed_generalized()
        if seeded:
            self.run_cands(seeded)
            all_cids += seeded
            self.update_anchor(all_cids)
        used = len(seeded)
        rnd = 0
        while used < budget:
            self.check_stop()
            disk_guard(a)
            footprint_guard(a, str(Path(self.run_dir).parent))
            k = min(per_round, budget - used)
            st = self.store.get("state.json", {})
            cids = self.call(S.propose, self.run_dir, self.arch_path, self.bench, rnd, k, self.opts.mode, {}, st.get("anchor"),
                             {"iterations_left": budget - used}, self.opts.proposer_cfg, self.opts.keep_control, self.opts.rng_seed, cid=f"round{rnd}")
            if not cids:
                self.log(event="proposer_exhausted", round=rnd)
                break
            self.run_cands(cids)
            all_cids += cids
            used += len(cids)
            self.update_anchor(all_cids)
            self.set_state(phase="search", round=rnd, used=used)
            rnd += 1
        if null_n:
            cids = self.call(S.propose, self.run_dir, self.arch_path, self.bench, 9000, null_n, None, {}, {"assignment": {}, "ratio": 1.0},
                             {}, [{"name": "null_control"}], False, self.opts.rng_seed + 1, cid="null")
            self.run_cands(cids)
        return {"candidates": len(self.store.read_jsonl("predictions.jsonl")), "rounds": rnd}

    def finish(self) -> dict:
        if not self.opts.final:
            return {"final": "skipped"}
        fz = self.call(S.freeze, self.run_dir, self.arch_path, self.bench, cid="freeze")
        self.set_state(phase="frozen", winner=(fz["winner"] or {}).get("cand_id"))
        out: dict[str, Any] = {"frozen": fz["sha256"], "winner": (fz["winner"] or {}).get("cand_id")}
        if fz["winner"] is None:
            return out
        from .splits import default_final_plan
        steps = []
        for step in default_final_plan(self.arch, self.bench, fz):
            self.check_stop()
            r = self.call(S.final_eval, self.run_dir, self.arch_path, self.bench, step, self.opts.wait_s, None, cid="final")
            steps.append({"step": step["name"], "state": r["state"]})
        out["steps"] = steps
        if all(s["state"] == "DONE" for s in steps[:2]):
            out["confirmation"] = self.call(S.confirm, self.run_dir, self.arch_path, self.bench, cid="final")
        if self.opts.novelty:
            out["novelty"] = self.call(S.novelty_ablate, self.run_dir, self.arch_path, self.bench, self.opts.wait_s, cid="novelty")
        return out

    def run(self) -> dict:
        with self.store.lock():
            self.stop.install()
            try:
                self.setup()
                s = self.search()
                f = self.finish()
                self.set_state(phase="done")
                return {"bench": self.bench, "status": _status(self.store, f), **s, **f}
            except Stop as e:
                self.set_state(phase="stopped", reason=str(e))
                return {"bench": self.bench, "status": "stopped", "reason": str(e)}
            except DiskLow as e:
                self.set_state(phase="paused_disk", reason=str(e))
                return {"bench": self.bench, "status": "paused_disk", "reason": str(e)}


def _status(store: RunStore, f: dict) -> str:
    waiting = [s for s in f.get("steps", []) if s["state"] in ("EXTERNAL_WAIT", "RUNNING")]
    base = store.path("cands")
    ew = any((store.get(f"cands/{d.name}/state.json", {}) or {}).get("state") == "eval_wait" for d in base.iterdir()) if base.exists() else False
    return "waiting_external" if waiting or ew else "done"


def _is_infra(e: Exception) -> bool:
    n = type(e).__name__
    return n in ("LLMUnavailable", "AuthenticationError", "RateLimitError", "BillingError", "PreregistrationError", "HoldoutError", "ConfigChanged", "LockHeld")


def _res(spec) -> dict | None:
    r = spec.raw.get("node_resource") if hasattr(spec.raw, "get") else None
    return {r: 1} if r else None


# ---------------------------------------------------------------- campaign + global
def run_benchmark(arch: ArchConfig, bench: str, run_root: str, ex=None, opts: Opts | None = None, stop=None) -> dict:
    opts = opts or Opts()
    ex = ex or make_executor("auto")
    return BenchLoop(arch, bench, run_root, ex, opts, stop).run()


def bench_priority(arch: ArchConfig, benches: list[str]) -> list[str]:
    pr = list(thaw(arch.benchmarks.get("priority", [])))
    return [b for b in pr if b in benches] + [b for b in benches if b not in pr]


def run_campaign(arch: ArchConfig, benches: list[str], run_root: str, ex=None, opts: Opts | None = None) -> dict:
    """Independent per-benchmark loops under a global slot budget; shared compiler/binary cache via run_id/shared."""
    opts = opts or Opts()
    ex = ex or make_executor("auto")
    root = Path(run_root) / opts.run_id
    stop = StopFlag(root / "STOP")
    stop.install()
    results = {}
    order = bench_priority(arch, benches)
    with cf.ThreadPoolExecutor(max_workers=max(1, opts.parallel_benchmarks)) as pool:
        futs = {b: pool.submit(run_benchmark, arch, b, run_root, ex, opts, stop) for b in order}
        for b, f in futs.items():
            try:
                results[b] = f.result()
            except Exception as e:
                results[b] = {"bench": b, "status": "error", "error": repr(e)[:400]}
    rep = S.report(str(root), order)
    return {"results": results, "report": rep["path"]}


# ---------------------------------------------------------------- global mode: ONE compiler against the geomean
class GlobalLoop(BenchLoop):
    """One customized cost model for the whole benchmark set (geomean of per-benchmark ratios on the search split).
    This is how the 'generalized cost model' column is produced when the arch has no fixed generalized assignment.
    Same stages, same gates; only the decision aggregates over benchmarks (single label enforced)."""

    def __init__(self, arch, run_root, ex, opts, stop=None, benches=None):
        super().__init__(arch, "global", run_root, ex, opts, stop)
        self.benches = list(benches or arch.bench_list())

    def setup(self) -> None:
        snap = snapshot_arch(self.arch, self.run_dir)
        self.arch_path = str(snap)
        self.set_state(phase="setup", bench="global", arch=self.arch.id, arch_hash=self.arch.hash, benches=self.benches)
        disk_guard(self.arch)
        self.base = self.call(S.prepare_base, self.run_dir, self.arch_path)
        for b in self.benches:
            self.call(S.build_binary, self.run_dir, self.arch_path, STOCK_ID, b, 0, cid=STOCK_ID)
            v = self.call(S.validate_functional, self.run_dir, self.arch_path, STOCK_ID, b, 0, cid=STOCK_ID)
            if not v["ok"]:
                raise RuntimeError(f"stock control fails validation on {b}")

    def advance(self, cid: str) -> str:
        self.check_stop()
        a, rd, ap = self.arch, self.run_dir, self.arch_path
        prev = self.store.get(f"cands/{cid}/state.json", {}).get("state")
        if prev in ("decided", "invalid", "unrankable", "failed", "pruned"):
            return prev
        spec = self.search_evaluator()
        try:
            self.call(S.apply_candidate, rd, ap, cid, cid=cid)
            per_bench = []
            for b in self.benches:
                self.call(S.build_binary, rd, ap, cid, b, 0, cid=cid)
                v = self.call(S.validate_functional, rd, ap, cid, b, 0, cid=cid)
                if not v["ok"]:
                    self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "invalid", "promote": False, "ratio": None,
                                                                  "reason": f"validation failed on {b}", "label": "none", "n": 0})
                    return self.cstate(cid, "invalid")
                if spec is None:
                    self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "unrankable", "promote": False, "ratio": None,
                                                                  "reason": "no search evaluator", "label": "none", "n": 0})
                    return self.cstate(cid, "unrankable")
                p = eval_params(a, spec)
                r = self.call(S.evaluate, rd, ap, cid, b, spec.id, "search", p["inp"], p["execution"], p["protocol"], (0,), 0,
                              self.opts.wait_s, cid=cid, resources=_res(spec))
                if r["state"] in WAIT_STATES:
                    return self.cstate(cid, "eval_wait", waiting=spec.id)
                if r["state"] == "FAILED":
                    return self.cstate(cid, "failed", reason=f"{spec.id} failed on {b}")
                ms = [Measurement.from_json(m) for m in r["measurements"] if m["metric"].startswith("time_ratio")]
                per_bench.append(ms[0])
            g = geomean_measurement(per_bench)
            self.store.put(f"cands/{cid}/per_bench_search.json", {b: m.to_json() for b, m in zip(self.benches, per_bench)})
            anchor = self.store.get("state.json", {}).get("anchor", {})
            d = self.call(S.decide, rd, ap, cid, spec.role, [g.to_json()], float(anchor.get("ratio", 1.0)), cid=cid)
            prop = self.store.get(f"cands/{cid}/proposal.json", {})
            if prop.get("null_control") and d.get("promote"):
                d["promote"] = False
                self.store.put(f"cands/{cid}/decision.json", d)
            return self.cstate(cid, "decided", verdict=d["verdict"])
        except (DiskLow, Stop):
            raise
        except Exception as e:
            if _is_infra(e):
                raise
            self.store.put(f"cands/{cid}/decision.json", {"cand_id": cid, "verdict": "error", "promote": False, "ratio": None,
                                                          "label": "none", "n": 0, "reason": repr(e)[:300]})
            return self.cstate(cid, "failed", reason=repr(e)[:300])

    def seed_generalized(self):
        return []

    def finish(self) -> dict:
        fz = self.call(S.freeze, self.run_dir, self.arch_path, "global", cid="freeze")
        out: dict[str, Any] = {"frozen": fz["sha256"], "winner": (fz["winner"] or {}).get("cand_id"), "per_bench": {}}
        if fz["winner"] is None or not self.opts.final:
            return out
        from .splits import default_final_plan
        cid = fz["winner"]["cand_id"]
        pb = self.store.get(f"cands/{cid}/per_bench_search.json", {})
        gen = {}
        for b in self.benches:
            self.check_stop()
            row = {}
            for step in default_final_plan(self.arch, b, fz):
                r = self.call(S.final_eval, self.run_dir, self.arch_path, b, step, self.opts.wait_s, cid, cid="final")
                row[step["name"]] = r["state"]
            out["per_bench"][b] = row
            if b in pb:
                gen[b] = pb[b]
        # generalized-model column: the global winner's SEARCH-split ratio on each benchmark (same label/split as per-bench bounds)
        self.store.put("generalized_by_bench.json", gen)
        return out


def run_global(arch: ArchConfig, run_root: str, ex=None, opts: Opts | None = None, benches=None) -> dict:
    opts = opts or Opts()
    ex = ex or make_executor("auto")
    g = GlobalLoop(arch, run_root, ex, opts, None, benches)
    res = g.run()
    return res
