"""Fake evaluator: deterministic synthetic response surface + sha-keyed noise. Offline tests only; label comes from
the arch evaluator spec (tests use 'model'). opts: hidden {knob: [opt, weight]}, noise_sd, holdout_shift, layout_sd,
external (EXTERNAL_WAIT until <run_dir>/ext/<key[:12]>.go exists), supports_ref."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from .. import registry
from ..config import thaw
from ..interfaces import EvalRequest, EvalResult, EvalTicket, Measurement
from ..provenance.hashing import sha_obj


def _assignment_from_flags(flags) -> dict:
    out = {}
    for f in flags:
        if f.startswith("-D") and "=" in f:
            k, v = f[2:].split("=", 1)
            out[k] = json.loads(v)
    return out


class FakeEvaluator:
    kind = "fake"

    def __init__(self, arch, spec, run_dir):
        self.arch, self.spec, self.run_dir = arch, spec, run_dir
        self.label = spec.label
        self.opts = thaw(spec.opts)
        self.tickets: dict[str, EvalTicket] = {}
        self.submits = 0

    def capabilities(self):
        return {"splits": ["search", "holdout", "final"], "supports_ref": bool(self.opts.get("supports_ref", True)),
                "supports_layout_seed": True, "cost_estimate": 0}

    def prepare(self, arch, bench, stock):
        return {}

    def _gain(self, assignment: dict, bench: str = "") -> float:
        g = 0.0
        ids = self.arch.knobs.by_id()
        hid = (self.opts.get("hidden_by_bench") or {}).get(bench) or self.opts.get("hidden") or {}
        for k, (opt, w) in hid.items():
            kn = ids[k]
            span = float(kn.range[1] - kn.range[0]) if kn.range else float(max(kn.choices) - min(kn.choices) if kn.choices else 1.0)
            v = assignment.get(k, thaw(kn.default))
            v = v[0] if isinstance(v, list) else v
            d = thaw(kn.default)
            d = d[0] if isinstance(d, list) else d
            g += w * (abs(d - opt) / span - abs(v - opt) / span)
        return g

    def submit(self, req: EvalRequest) -> EvalTicket:
        k = req.key()
        self.submits += 1
        t = self.tickets.get(k) or EvalTicket("fake", k, "PENDING", "mem")
        self.tickets[k] = t
        return t

    def poll(self, t: EvalTicket):
        if self.opts.get("external") and not (Path(self.run_dir) / "ext" / f"{t.key[:12]}.go").exists():
            return "EXTERNAL_WAIT"
        return "DONE"

    def result(self, t: EvalTicket) -> EvalResult:
        raise RuntimeError("use result_for(req)")



def _result(ev: FakeEvaluator, req: EvalRequest) -> EvalResult:
    cand = json.loads(Path(req.binary.path).read_text())
    ctrl = json.loads(Path(req.control.path).read_text())
    a, a0 = _assignment_from_flags(cand["flags"]), _assignment_from_flags(ctrl["flags"])
    g = ev._gain(a, req.bench) - ev._gain(a0, req.bench)
    rng = random.Random(int(sha_obj([req.binary.sha256, req.split, ev.spec.id])[:12], 16))
    sd = float(ev.opts.get("noise_sd", 0.004))
    layout = random.Random(int(sha_obj([cand["seed"], cand["bench"], "L"])[:8], 16)).gauss(0, float(ev.opts.get("layout_sd", 0.0)))
    shift = float(ev.opts.get("holdout_shift", 0.0)) if req.split != "search" else 0.0     # selection-bias model: search over-states gain
    ratio = math.exp(-(g - shift * (1 if g > 0 else 0)) + rng.gauss(0, sd) + layout)
    n = max(4, int(ev.opts.get("n", 8)))
    half = 1.96 * sd * 1.0
    ci = (ratio * math.exp(-half), ratio * math.exp(half))
    m = Measurement(ev.label, str(ev.opts.get("metric", "time_ratio_vs_control")), ratio, n, ci, sd * sd, req.split, req.input,
                    req.execution, tuple(req.seeds), req.control.sha256, {"gain": g})
    return EvalResult(EvalTicket("fake", req.key(), "DONE"), [m])


class FakeEvaluatorFull(FakeEvaluator):
    def submit(self, req: EvalRequest) -> EvalTicket:
        t = super().submit(req)
        self._reqs = getattr(self, "_reqs", {})
        self._reqs[t.key] = req
        return t

    def result(self, t):
        return _result(self, self._reqs[t.key])


registry.EVALUATORS.register("fake", lambda arch, spec, run_dir: FakeEvaluatorFull(arch, spec, run_dir))
