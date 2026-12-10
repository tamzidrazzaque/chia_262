"""f2_request [firesim-megaboom-f2]: NEVER executes anything. submit() registers a request (appends to <run>/fpga_requests.json in
the format the FPGA lane agent serves, or writes a p7 wave-2 config); poll() reads the lane result TSVs (read-only);
result() turns rows into labelled Measurements against the same-instance control rows.

Hard rules enforced here: exe exists and its sha256 matches; QEMU validation receipt and a PRE-REGISTERED prediction are required
(supplied by `lookup`, a callable bin_sha256 -> dict); layout seeds are recorded; the p7 incoming dir is written only when
drop_p7=True AND the request is split='final'. No other lane file is ever touched."""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path
from typing import Callable

from .._compat import EvalRequest, EvalResult, EvalTicket
from ..util import atomic_json, ensure_dir, sha_file
from .base import FileTickets, measurement, req_key, to_json, from_json

VERSION = "f2_request/1"


class RequestRefused(ValueError):
    pass


def read_tsv(path: str | Path) -> list[dict]:
    rows = []
    if not Path(path).exists():
        return rows
    with open(path) as f:
        lines = [l for l in f if not l.startswith("#") and l.strip()]
    rd = csv.DictReader(lines, delimiter="\t")
    for r in rd:
        rows.append(r)
    return rows


class F2RequestEvaluator:
    kind = "f2-request"
    label = "firesim-megaboom-f2"

    def __init__(self, arch, run_dir: str | Path, lookup: Callable[[str], dict] | None = None, *, drop_p7: bool = False,
                 lane_override: dict | None = None):
        self.arch = arch
        self.cfg = arch.evaluator_cfg("f2-request")
        if self.cfg.get("enabled") is False:
            raise RequestRefused(f"{arch.id}: f2 lane is disabled in the arch (external lane; label {self.cfg['label']!r} not in the closed set)")
        self.label = self.cfg["label"]
        lane = dict(self.cfg["lane"])
        lane.update(lane_override or {})
        self.lane = lane
        self.run_dir = ensure_dir(run_dir)
        self.request_file = self.run_dir / "fpga_requests.json"
        self.lookup, self.drop_p7 = lookup, drop_p7
        self.t = FileTickets(self.run_dir / "f2_tickets")

    def capabilities(self) -> dict:
        return {"splits": ["final"], "supports_ref": True, "supports_layout_seed": True, "executes": False,
                "latency": "0-10 h current boot + ~1 h image build + run; queue is days deep (no preemption)", "label": self.label}

    def prepare(self, arch, bench, stock) -> dict:
        return {"lane_results": self.lane["results"], "request_file": str(self.request_file), "stock_label": "p4stock"}

    # ---- request construction ----
    def build_request(self, req: EvalRequest, extra: dict) -> dict:
        exe = Path(req.binary.path)
        if not exe.is_file():
            raise RequestRefused(f"exe missing: {exe}")
        if sha_file(exe) != req.binary.sha256:
            raise RequestRefused("exe sha256 does not match the BinaryArtifact")
        for need in ("validation", "prediction", "spec_run_dir", "why"):
            if not extra.get(need):
                raise RequestRefused(f"missing {need!r}: validated binary + pre-registered prediction are required before any F2 request")
        name = exe.name
        return {"label": extra.get("label") or f"p8-{self.arch.id}-{req.bench}-{req.binary.sha256[:10]}",
                "compiler_path_or_config": extra.get("compiler", req.binary.compiler_id), "flags": " ".join(req.binary.flags),
                "benchmarks": [req.bench], "size": req.input, "exes": {name: {"path": str(exe), "sha256": req.binary.sha256}},
                "spec_run_dir": extra["spec_run_dir"], "validation": extra["validation"], "why": extra["why"],
                "predicted_ratio_vs_stock": extra["prediction"].get("expected_ratio"), "prediction_sha256": extra["prediction"].get("sha256"),
                "priority": extra.get("priority", 5), "layout_seeds": list(req.seeds), "control_label": extra.get("control_label", "p4stock"),
                "control_sha256": req.control.sha256, "split": req.split}

    def submit(self, req: EvalRequest) -> EvalTicket:
        key = req_key(req, VERSION)
        old = self.t.get(key)
        if old:
            return EvalTicket(self.kind, key, old["state"], old["where"])
        if req.split != "final":
            raise RequestRefused("F2 is the final-evaluation rung only")
        if not self.lookup:
            raise RequestRefused("no lookup(bin_sha) -> {validation, prediction, spec_run_dir, why} provided")
        entry = self.build_request(req, self.lookup(req.binary.sha256))
        cur = json.load(open(self.request_file)) if self.request_file.exists() else []
        if not any(e["label"] == entry["label"] for e in cur):
            cur.append(entry)
            atomic_json(self.request_file, cur)
        where = str(self.request_file)
        self.t.put(key, {"state": "EXTERNAL_WAIT", "where": where, "label": entry["label"], "bench": req.bench, "input": req.input,
                         "control_label": entry["control_label"], "seeds": list(req.seeds), "control_sha": req.control.sha256,
                         "bin_sha": req.binary.sha256, "split": req.split, "execution": req.execution})
        return EvalTicket(self.kind, key, "EXTERNAL_WAIT", where)

    def p7_config(self, req: EvalRequest, extra: dict, tier: float = 2.5) -> dict:
        """wave-2 'exes' config (templates: p7-sweep/configs/examples). Returned/written locally; dropped into incoming only on request."""
        e = self.build_request(req, extra)
        return {"label": e["label"], "tier": tier, "order": 1, "desc": e["why"], "measure": [req.bench],
                "source": {"kind": "exes", "binaries": {req.bench: {"exe": req.binary.path, "sha256": req.binary.sha256}}}}

    def emit_p7(self, req: EvalRequest, extra: dict, tier: float = 2.5) -> Path:
        cfg = self.p7_config(req, extra, tier)
        out = ensure_dir(self.run_dir / "p7_outbox") / f"{cfg['label']}.json"
        atomic_json(out, cfg)
        if self.drop_p7 and req.split == "final":
            inc = Path(self.lane["drop_dir"])
            if inc.is_dir():
                atomic_json(inc / f"{cfg['label']}.json", cfg)
        return out

    # ---- result ingestion (read-only) ----
    def _rows(self, bench: str, label: str) -> list[dict]:
        rows = [r for r in read_tsv(self.lane["results"]) if r.get("label") == label and r.get("bench", "").endswith(bench.split(".")[-1])]
        return [r for r in rows if r.get("rc") == "0" and r.get("spec_verify") == "PASS"]

    def poll(self, t: EvalTicket) -> str:
        t0 = self.t.get(t.key)
        if not t0:
            return "FAILED"
        cand = self._rows(t0["bench"], t0["label"])
        ctl = self._rows(t0["bench"], t0["control_label"])
        need = max(1, len(t0["seeds"]))
        return "DONE" if len(cand) >= need and ctl else "EXTERNAL_WAIT"

    def result(self, t: EvalTicket) -> EvalResult:
        t0 = self.t.get(t.key)
        cand, ctl = self._rows(t0["bench"], t0["label"]), self._rows(t0["bench"], t0["control_label"])
        if not cand or not ctl:
            return EvalResult(ticket=EvalTicket(self.kind, t.key, "EXTERNAL_WAIT", t0["where"]), measurements=[], notes="rows not landed")
        cs = [float(r["real_s"]) for r in cand]
        ks = [float(r["real_s"]) for r in ctl]
        ratio = statistics.mean(cs) / statistics.mean(ks)
        var = statistics.variance(cs) / len(cs) / statistics.mean(ks) ** 2 if len(cs) > 1 else None

        class _R:  # noqa
            split, input, execution = t0["split"], t0["input"], t0["execution"]
            control = type("C", (), {"sha256": t0["control_sha"]})
        cyc = [float(r["cycles"]) for r in cand]
        m = measurement(self.label, "time_ratio_vs_control", ratio, _R, n=len(cs), variance=var, layout_seeds=t0["seeds"],
                        raw={"cand_real_s": cs, "control_real_s": ks, "cycles_ratio": statistics.mean(cyc) / statistics.mean(float(r["cycles"]) for r in ctl),
                             "control_label": t0["control_label"], "ci_note": "no CI below n=3 layout seeds; layout noise 1-15% (xalancbmk): no claim under 3% from one binary"})
        res = EvalResult(ticket=EvalTicket(self.kind, t.key, "DONE", t0["where"]), measurements=[m])
        self.t.write_result(t.key, {"m": [to_json(m)]})
        return res
