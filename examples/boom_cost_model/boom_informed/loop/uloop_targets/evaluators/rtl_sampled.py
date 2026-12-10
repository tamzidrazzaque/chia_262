"""rtl_sampled [verilator-megaboom-rtl-sampled]: adapter over p5-sampling rvs_ab.sh (one detached command per binary) plus an
even/odd window split computed from the archived per-window CPI rows with the SAME estimator as rvs_group.pool_one
(validated: reproduces the archived ex2s A ratio 0.93549 exactly). RATIOS ONLY (absolute CPI is not calibrated).

Split hygiene: search requests are answered from even-id windows only; holdout from odd-id windows only; all windows are
simulated together (the cost is the same) but result() never reveals the other half. Resolution floor 3% (variant-vs-variant
PI about +-3%); effects below it are returned with `below_resolution=True` in raw."""
from __future__ import annotations

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

from .._compat import EvalRequest, EvalResult, EvalTicket
from ..util import PKG, atomic_json, disk_guard, ensure_dir, sha_file
from .base import FileTickets, measurement, req_key, to_json, from_json
from .contracts import load_contract

VERSION = "rtl_sampled/1"


class RefImportError(RuntimeError):
    pass


def _rvs_group(code_dir: str):
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)
    saved = sys.argv
    sys.argv = ["rvs_group"]
    try:
        import rvs_group  # type: ignore
    finally:
        sys.argv = saved
    return rvs_group


def pooled_ratio(G, g: dict, variant: str, lo: int, parity: int | None, tag: str = "", boot: int = 2000, seed: int = 11) -> dict | None:
    """Pooled cycle ratio new/ref over the matched windows of group g (window id parity filter: 0 even/search, 1 odd/holdout, None all).
    est(sel) = sum_inv Nv*CPI_v / sum_inv Nr*CPI_r, identical to rvs_group.pool_one; CI = reflected bootstrap over windows."""
    per = []
    for inv in g["inv"]:
        jr, jv = G.job(g, inv, g["ref"]), G.job(g, inv, variant)
        Nr = json.load(open(os.path.join(jr["work"], "profile.json")))["icount"]
        Nv = json.load(open(os.path.join(jv["work"], "profile.json")))["icount"]
        rr, rv = G.window_rows(jr, lo, tag), G.window_rows(jv, lo, tag)
        ids = sorted(set(rr) & set(rv))
        if parity is not None:
            ids = [i for i in ids if i % 2 == parity]
        per.append((Nr, Nv, rr, rv, ids))

    def est(sel):
        Tr = Tv = 0.0
        for (Nr, Nv, rr, rv, _), ids in zip(per, sel):
            if not ids:
                return None
            Tr += Nr * sum(rr[i][0] for i in ids) / sum(rr[i][1] for i in ids)
            Tv += Nv * sum(rv[i][0] for i in ids) / sum(rv[i][1] for i in ids)
        return Tv / Tr
    base = est([p[4] for p in per])
    if base is None:
        return None
    rng = random.Random(seed)
    bs = sorted(x for x in (est([[rng.choice(p[4]) for _ in p[4]] for p in per]) for _ in range(boot)) if x)
    q = lambda f: bs[min(len(bs) - 1, max(0, int(f * len(bs))))]
    basic = (2 * base - q(0.975), 2 * base - q(0.025))
    return {"ratio": base, "basic": basic, "n_windows": sum(len(p[4]) for p in per), "insn_ratio": sum(p[1] for p in per) / sum(p[0] for p in per),
            "per_inv": [{"inv": inv, "K": len(p[4])} for inv, p in zip(g["inv"], per)]}


class RtlSampledEvaluator:
    kind = "rtl-sampled"
    label = "verilator-megaboom-rtl-sampled"

    def __init__(self, arch, workdir: str | Path, *, launch: bool = False, par: int | None = None):
        if arch.family != "boom":
            raise ValueError("rtl_sampled is MegaBOOM-only (validated Verilator model; refuses other families)")
        self.arch = arch
        self.cfg = arch.evaluator_cfg("rtl-sampled")
        self.work = ensure_dir(workdir)
        self.t = FileTickets(Path(workdir) / "rtl_sampled")
        self.launch = launch
        self.par = par or self.cfg.get("cores", 2)
        self.code_dir = str(Path(self.cfg["script"]).parent)
        self.groups = {k: v for k, v in json.load(open(PKG / "data" / "rtl_groups.json")).items() if not k.startswith("_")}

    def capabilities(self) -> dict:
        return {"splits": ["search", "holdout"], "supports_ref": False, "supports_layout_seed": True, "ratios_only": True,
                "resolution_floor": self.cfg.get("resolution_floor", 0.03), "calibration": self.cfg.get("calibration"),
                "windows": "even/odd id split of the stock plan; checkpoints are train-input only", "label": self.label}

    def _group_path(self, bench: str) -> Path:
        short = bench.split(".")[-1].replace("_r", "") if "." in bench else bench
        if short not in self.groups:
            raise KeyError(f"no sampled reference group for {bench}")
        return Path(self.cfg["groups_dir"]) / self.groups[short]["group"]

    def prepare(self, arch, bench, stock) -> dict:
        gp = self._group_path(bench)
        if not gp.exists():
            raise FileNotFoundError(gp)
        g = json.load(open(gp))
        return {"group": str(gp), "group_sha256": sha_file(gp), "ref": g["ref"], "invocations": g["inv"], "calibration": self.cfg.get("calibration")}

    def command(self, req: EvalRequest, work: Path, label: str) -> list[str]:
        c = load_contract(self.arch, req.bench)
        return ["nice", "-n", "15", self.cfg["script"], "--group", str(self._group_path(req.bench)), "--label", label,
                "--exe", req.binary.path, "--rundir", str(c.get("rundir")), "--work", str(work), "--par", str(self.par),
                "--from", "200000"]

    def submit(self, req: EvalRequest) -> EvalTicket:
        key = req_key(req, VERSION)
        old = self.t.get(key)
        if old:
            return EvalTicket(self.kind, key, old["state"], old["where"])
        if req.split == "final":
            raise ValueError("rtl_sampled serves search/holdout only; final evaluation is F2")
        disk_guard("/scratch", 40.0)
        work = ensure_dir(self.t.dir(key) / "samp")
        label = "c" + key[:10]
        cmd = self.command(req, work, label)
        atomic_json(self.t.dir(key) / "cmd.json", {"cmd": cmd, "env": {"RVS_LOCKDIR": str(work / "locks")}})
        state = "PENDING"
        if self.launch:
            log = open(self.t.dir(key) / "ab.log", "ab")
            subprocess.Popen(cmd, stdout=log, stderr=log, start_new_session=True, env={**os.environ, "RVS_LOCKDIR": str(work / "locks")})
            state = "RUNNING"
        self.t.put(key, {"state": state, "where": str(self.t.dir(key)), "label": label, "bench": req.bench, "split": req.split,
                         "control": req.control.sha256, "launched": self.launch, "work": str(work)})
        return EvalTicket(self.kind, key, state, str(self.t.dir(key)))

    def _group2(self, t0: dict) -> Path:
        gp = self._group_path(t0["bench"])
        return Path(t0["work"]) / "groups" / f"{gp.stem}_{t0['label']}.json"

    def poll(self, t: EvalTicket) -> str:
        t0 = self.t.get(t.key)
        if not t0:
            return "FAILED"
        if not t0["launched"]:
            return "PENDING"
        g2 = self._group2(t0)
        if not g2.exists():
            return "RUNNING"
        try:
            G = _rvs_group(self.code_dir)
            g = G.load_group(str(g2))
            parity = 0 if t0["split"] == "search" else 1
            return "DONE" if pooled_ratio(G, g, t0["label"], 200000, parity, boot=50) else "RUNNING"
        except Exception:
            return "RUNNING"

    def result(self, t: EvalTicket) -> EvalResult:
        t0 = self.t.get(t.key)
        G = _rvs_group(self.code_dir)
        g = G.load_group(str(self._group2(t0)))
        return self.result_from_group(g, t0["label"], t0["split"], t0["control"], t, G=G)

    def result_from_group(self, g: dict, variant: str, split: str, control_id: str, t: EvalTicket | None = None, G=None,
                          lo: int = 200000, input_name: str = "train") -> EvalResult:
        """Also used on ARCHIVED groups to validate the adapter (tests)."""
        G = G or _rvs_group(self.code_dir)
        parity = {"search": 0, "holdout": 1}[split]
        p = pooled_ratio(G, g, variant, lo, parity)
        if p is None:
            raise RefImportError("no complete matched windows for this split")
        floor = self.cfg.get("resolution_floor", 0.03)
        lo_, hi_ = p["basic"]
        below = abs(p["ratio"] - 1.0) < floor
        cal = self.cfg.get("calibration") or {}

        class _R:  # noqa
            pass
        _R.split, _R.input, _R.execution = split, input_name, "window-sampled"
        _R.control = type("C", (), {"sha256": control_id})
        m = measurement(self.label, "time_ratio_vs_control", p["ratio"], _R, n=p["n_windows"], ci95=(lo_, hi_), variance=((hi_ - lo_) / 3.92) ** 2,
                        raw={"estimator": "pooled N*CPI, parity=%s (%s windows)" % (parity, "even" if parity == 0 else "odd"),
                             "sampling_ci_only": True, "calibrated_pi95_new_benchmark": cal.get("pi95"), "calibration_rms": cal.get("rms"),
                             "below_resolution": below, "resolution_floor": floor, "insn_ratio_qemu_icount": p["insn_ratio"], "per_inv": p["per_inv"],
                             "split_note": "all windows simulated together; only this parity is returned"})
        ticket = t or EvalTicket(self.kind, "archived", "DONE", "")
        return EvalResult(ticket=EvalTicket(self.kind, ticket.key, "DONE", ticket.where), measurements=[m],
                          notes="ratios only; sampling CI excludes the calibrated tool error")
