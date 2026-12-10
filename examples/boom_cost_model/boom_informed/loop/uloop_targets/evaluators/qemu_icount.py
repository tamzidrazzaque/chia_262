"""qemu_icount [qemu-icount] (+ [qemu-functional] output check): exact dynamic instruction count under QEMU 9.2.4 user mode
via the rvckpt plugin. PRUNE ONLY (icount-only predictor rms 3.8% vs F2 cycles, gamed on leela): never ranks candidates.
Works for all targets (arch.toolchain.qemu.cpu selects e.g. rv64,v=true,vlen=256 for Saturn)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .._compat import EvalRequest, EvalResult, EvalTicket
from ..util import PKG, disk_guard, ensure_dir
from .base import FileTickets, measurement, req_key, to_json, from_json
from .contracts import load_contract

VERSION = "qemu_icount/1"


class QemuIcountEvaluator:
    kind = "qemu-icount"
    label = "qemu-icount"

    def __init__(self, arch, workdir: str | Path, *, inline: bool = False):
        self.arch = arch
        self.q = dict(arch.toolchain["qemu"])
        self.t = FileTickets(Path(workdir) / "qemu_icount")
        self.inline = inline              # tiny kernels: run in-process (still file-backed); SPEC: detached

    def capabilities(self) -> dict:
        return {"splits": ["search", "holdout"], "supports_ref": True, "supports_layout_seed": False, "roles": ["prune"],
                "resolution": "exact dynamic instruction count; NOT a cycle estimate", "label": self.label}

    def prepare(self, arch, bench, stock) -> dict:
        for f in (self.q["bin"], self.q["plugin"]):
            if not Path(f).exists():
                raise FileNotFoundError(f)
        return {"contract": load_contract(arch, bench).get("kind"), "stock_sha256": stock.sha256}

    def _spec(self, req: EvalRequest, key: str) -> dict:
        c = load_contract(self.arch, req.bench)
        d = self.t.dir(key)
        return {"qemu": self.q["bin"], "plugin": self.q["plugin"], "cpu": self.q.get("cpu"), "extra": self.q.get("extra", []),
                "binaries": {"candidate": req.binary.path, "control": req.control.path}, "argv": c.get("argv", []),
                "stdin": c.get("stdin"), "rundir": c.get("rundir"), "env": c.get("env", {}), "timeout": c.get("timeout", 600),
                "scratch": str(d), "result": str(d / "raw.json")}

    def submit(self, req: EvalRequest) -> EvalTicket:
        key = req_key(req, VERSION)
        old = self.t.get(key)
        if old:
            return EvalTicket(backend=self.kind, key=key, state=old["state"], where=old["where"])
        disk_guard("/scratch", 5.0)
        spec = self._spec(req, key)
        sp = self.t.dir(key) / "spec.json"
        sp.write_text(json.dumps(spec))
        where = str(self.t.dir(key))
        self.t.put(key, {"state": "RUNNING", "where": where, "req": {"bench": req.bench, "split": req.split, "input": req.input,
                                                                    "execution": req.execution, "bin": req.binary.sha256,
                                                                    "ctl": req.control.sha256, "protocol": req.protocol}})
        cmd = [sys.executable, "-m", "uloop_targets.evaluators.jobs", "qemu", str(sp)]
        env = {**__import__("os").environ, "PYTHONPATH": str(PKG.parent)}
        if self.inline:
            subprocess.run(cmd, env=env, check=False)
        else:
            subprocess.Popen(cmd, env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return EvalTicket(backend=self.kind, key=key, state="RUNNING", where=where)

    def poll(self, t: EvalTicket) -> str:
        t0 = self.t.get(t.key)
        if not t0:
            return "FAILED"
        raw = Path(t0["where"]) / "raw.json"
        if not raw.exists():
            return "RUNNING"
        d = json.load(open(raw))
        return "DONE" if d.get("ok") and all(r["icount"] for r in d["runs"].values()) else "FAILED"

    def result(self, t: EvalTicket) -> EvalResult:
        t0 = self.t.get(t.key)
        done = self.t.read_result(t.key)
        if done:
            return EvalResult(ticket=EvalTicket(self.kind, t.key, "DONE", t0["where"]), measurements=[from_json(m) for m in done["m"]], notes=done.get("notes", ""))
        d = json.load(open(Path(t0["where"]) / "raw.json"))
        if not d.get("ok"):
            return EvalResult(ticket=EvalTicket(self.kind, t.key, "FAILED", t0["where"]), measurements=[], notes=d.get("error", ""))
        r = t0["req"]
        cand, ctl = d["runs"]["candidate"], d["runs"]["control"]
        # reconstruct a lightweight request-like object for measurement()
        class _R:  # noqa
            split, input, execution = r["split"], r["input"], r["execution"]
            class control:  # noqa
                sha256 = r["ctl"]
        ms = []
        if cand["icount"] and ctl["icount"]:
            ms.append(measurement(self.label, "icount_ratio_vs_control", cand["icount"] / ctl["icount"], _R, n=1, variance=0.0,
                                  raw={"icount": cand["icount"], "control_icount": ctl["icount"], "rc": cand["rc"], "qemu_cpu": self.q.get("cpu"),
                                       "not_a_cycle_estimate": True}))
        same = cand["stdout_sha256"] == ctl["stdout_sha256"] and cand["rc"] == 0 and ctl["rc"] == 0
        ms.append(measurement("qemu-functional", "stdout_matches_control", 1.0 if same else 0.0, _R, n=1, variance=0.0,
                              raw={"cand_stdout_sha256": cand["stdout_sha256"], "control_stdout_sha256": ctl["stdout_sha256"], "rc": cand["rc"]}))
        res = EvalResult(ticket=EvalTicket(self.kind, t.key, "DONE", t0["where"]), measurements=ms,
                         notes="icount is exact for this input; use only to prune/explain")
        self.t.write_result(t.key, {"m": [to_json(m) for m in ms], "notes": res.notes})
        return res
