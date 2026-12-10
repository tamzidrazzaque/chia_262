"""chia_simrunner: CHIA SimulationRunner (ephemeral F2) backend for sites that OWN hardware/AWS. Config-builder + thin adapter;
UNUSED unless asked and never run by this project (task rules: no AWS). execute=False by default; `runner_factory` is injectable
so the unit test exercises the path with a stub, never EC2."""
from __future__ import annotations

from typing import Callable

from .._compat import EvalRequest, EvalResult, EvalTicket
from .base import FileTickets, req_key


class SimRunnerDisabled(RuntimeError):
    pass


def run_config_kwargs(arch, req: EvalRequest, *, agfi: str, rootfs_path: str, boot_path: str, driver_path: str,
                      instance_type: str = "f2.6xlarge", market: str = "spot", plusargs: str = "") -> dict:
    """kwargs for chia.firesim.FireSimRunConfig (field names as used by SimulationRunner._get_rootfs_name / _determine_instance_count)."""
    return {"agfi": agfi, "rootfs_path": rootfs_path, "boot_binary_path": boot_path, "driver_path": driver_path, "instance_type": instance_type,
            "num_sims": 1, "market": market, "workload_name": f"uloop-{arch.id}-{req.bench}-{req.binary.sha256[:8]}",
            "plusarg_passthrough": plusargs}


class ChiaSimRunnerEvaluator:
    kind = "chia-simrunner"

    def __init__(self, arch, workdir, *, execute: bool = False, runner_factory: Callable | None = None, kwargs_provider: Callable | None = None):
        self.arch, self.execute = arch, execute
        self.label = arch.evaluator_cfg("chia-simrunner")["label"]
        self.runner_factory, self.kwargs_provider = runner_factory, kwargs_provider
        self.t = FileTickets(f"{workdir}/chia_simrunner")

    def capabilities(self) -> dict:
        return {"executes": self.execute, "splits": ["final"], "resources": self.arch.chia["resources"], "hardware": self.arch.chia["hardware"],
                "note": "ephemeral F2 via SimulationRunner; not used unless the site owns AWS access and asks for it"}

    def prepare(self, arch, bench, stock) -> dict:
        return {}

    def submit(self, req: EvalRequest) -> EvalTicket:
        key = req_key(req, "chia_simrunner/1")
        if not self.execute:
            raise SimRunnerDisabled("execute=False: this project never launches F2/AWS; construct with execute=True only at a site that owns hardware")
        if not (self.runner_factory and self.kwargs_provider):
            raise SimRunnerDisabled("runner_factory and kwargs_provider required")
        runner = self.runner_factory(self.kwargs_provider(self.arch, req))
        res = runner.run()
        self.t.put(key, {"state": "DONE" if getattr(res, "success", False) else "FAILED", "where": str(getattr(res, "results_dir", "")), "bench": req.bench})
        return EvalTicket(self.kind, key, "DONE" if getattr(res, "success", False) else "FAILED", str(getattr(res, "results_dir", "")))

    def poll(self, t: EvalTicket) -> str:
        d = self.t.get(t.key)
        return d["state"] if d else "FAILED"

    def result(self, t: EvalTicket) -> EvalResult:
        return EvalResult(ticket=t, measurements=[], notes="uartlog parsing is site specific; see examples/boom_cost_model/tasks.py fpga_stage")
