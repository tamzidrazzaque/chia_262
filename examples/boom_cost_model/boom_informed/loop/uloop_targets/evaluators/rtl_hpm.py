"""rtl_hpm [verilator-megaboom-rtl-hpm]: per-window event rates (branch/target mispredicts, I$/D$ misses) on the SAME checkpointed
windows as rtl_sampled, via rvs_hpm.py (read-only reuse of plan/ELFs). ANALYSIS role: its numbers feed S5 explanations
and the proposer; they are not a ranking metric. Command construction + report command only; launching is explicit."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .._compat import EvalRequest, EvalResult, EvalTicket


class RtlHpmEvaluator:
    kind = "rtl-hpm"
    label = "verilator-megaboom-rtl-hpm"

    def __init__(self, arch, workdir=None, *, launch: bool = False):
        if arch.family != "boom":
            raise ValueError("rtl_hpm is MegaBOOM-only")
        self.arch, self.launch = arch, launch
        self.script = arch.evaluator_cfg("rtl-hpm")["script"]

    def capabilities(self) -> dict:
        return {"executes": self.launch, "role": "analysis", "events_pki": ["br_mispred", "cfi_tgt_mispred", "dtlb_miss", "flush", "icache_miss", "dcache_miss"],
                "label": self.label}

    def prepare(self, arch, bench, stock) -> dict:
        return {"script": self.script}

    def commands(self, job_json: str, ids: str | None = None, par: int = 4) -> dict[str, list[str]]:
        ids_arg = ["--ids", ids] if ids else []
        return {"build": ["python3", self.script, "build", job_json, *ids_arg],
                "run": ["nice", "-n", "15", "python3", self.script, "run", job_json, *ids_arg, "--par", str(par)],
                "report": ["python3", self.script, "report", job_json, "--from", "200000"]}

    def submit(self, req: EvalRequest) -> EvalTicket:
        return EvalTicket(self.kind, "n/a", "PENDING", "analysis-only: call commands()")

    def poll(self, t) -> str:
        return "PENDING"

    def result(self, t) -> EvalResult:
        return EvalResult(ticket=t, measurements=[], notes="HPM rates are consumed by S5 analysis, not ranked")
