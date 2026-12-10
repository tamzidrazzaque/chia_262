"""Core qemu-icount evaluator: exact dynamic instruction count via the qemu-user bpstat plugin (inline mode).
Prune role by design (icount never ranks). `qemu_icount_toy_model` re-labels the same count as a CPI=1 [model]
time ratio so the toy end-to-end run can exercise the decision path; it is NOT a performance estimate."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import subprocess
import tempfile
from pathlib import Path

from .. import registry
from ..config import thaw
from ..interfaces import EvalRequest, EvalResult, EvalTicket, Measurement

_POOL = cf.ThreadPoolExecutor(max_workers=2)
DEFAULT_QEMU = "/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build"


def icount(binary: str, qemu_dir: str, args=(), timeout=600) -> int:
    with tempfile.TemporaryDirectory(prefix="uloop-ic-", dir="/tmp") as td:  # fixed parent: qemu passes the absolute exec path (AT_EXECFN) to the guest
        out = os.path.join(td, "bp.out")
        # stage under a fixed relative name: argv0/AT_EXECFN length changes libc startup instruction counts,
        # so the count must not depend on where the binary lives (verified: path length alone moved icount by ~70-4000)
        import shutil
        shutil.copy2(binary, os.path.join(td, "b"))
        cmd = ["nice", "-n", "15", f"{qemu_dir}/qemu-riscv64", "-plugin", f"{qemu_dir}/libbpstat.so,outfile={out},mode=inline",
               "./b", *args]
        # fixed minimal environment: env size/content also shifts libc startup instruction counts (observed +-170)
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, cwd=td, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        if p.returncode != 0 or not os.path.exists(out):
            raise RuntimeError(f"qemu icount failed rc={p.returncode}: {p.stderr[:200]!r}")
        for line in open(out):
            if line.startswith("I "):
                return int(line.split()[1])
    raise RuntimeError("no I line in plugin output")


class QemuIcountEvaluator:
    kind = "qemu_icount_core"
    label = "qemu-icount"
    metric = "icount_ratio_vs_control"

    def __init__(self, arch, spec, run_dir):
        self.arch, self.spec, self.run_dir = arch, spec, run_dir
        self.opts = thaw(spec.opts)
        self.qemu_dir = self.opts.get("qemu_dir", DEFAULT_QEMU)
        self.label = spec.label
        self._fut: dict[str, cf.Future] = {}
        self._req: dict[str, EvalRequest] = {}

    def capabilities(self):
        return {"splits": ["search"], "supports_ref": False, "supports_layout_seed": True, "cost_estimate": "seconds-minutes"}

    def prepare(self, arch, bench, stock):
        return {"qemu_dir": self.qemu_dir}

    def submit(self, req: EvalRequest) -> EvalTicket:
        k = req.key()
        if k not in self._fut:
            self._req[k] = req
            args = thaw(self.arch.benchmarks["per_bench_contract"].get(req.bench, {})).get("args", []) if self.arch.benchmarks.get("per_bench_contract") else []
            self._fut[k] = _POOL.submit(lambda: (icount(req.binary.path, self.qemu_dir, args), icount(req.control.path, self.qemu_dir, args)))
        return EvalTicket(self.kind, k, "PENDING", "local-thread")

    def poll(self, t):
        f = self._fut[t.key]
        if not f.done():
            return "RUNNING"
        return "FAILED" if f.exception() else "DONE"

    def last_error(self, t):
        return str(self._fut[t.key].exception())

    def result(self, t):
        a, c = self._fut[t.key].result()
        req = self._req[t.key]
        v = a / c
        m = Measurement(self.label, self.metric, v, 1, (v, v), 0.0, req.split, req.input, "full", tuple(req.seeds),
                        req.control.sha256, {"icount": a, "icount_control": c, "deterministic": True})
        return EvalResult(t, [m], "exact instruction counts; deterministic so CI is degenerate")


class QemuIcountToyModel(QemuIcountEvaluator):
    kind = "qemu_icount_toy_model"
    metric = "time_ratio_vs_control"

    def result(self, t):
        r = super().result(t)
        m = r.measurements[0]
        return EvalResult(t, [Measurement(self.label, self.metric, m.value, m.n, m.ci95, m.variance, m.split, m.input, m.execution,
                                          m.layout_seeds, m.control_id, {**m.raw, "model": "time = icount (CPI=1), toy only"})],
                          "CPI=1 [model]; NOT a performance measurement")


registry.EVALUATORS.register("qemu_icount_core", QemuIcountEvaluator)
registry.EVALUATORS.register("qemu_icount_toy_model", QemuIcountToyModel)
