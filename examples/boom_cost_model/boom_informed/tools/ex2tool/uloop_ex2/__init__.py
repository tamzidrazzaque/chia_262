"""uloop target plugin for MegaBOOM x 548.exchange2_r (per-benchmark loop). No SPEC material.

Wires the unified loop (p8-loop/code/uloop) to this benchmark: BasePreparer, EditBackend (per-module compile recipe + cost-model tune
fields via tunebuild), Builder (split-TU build, layout seeds), Validator (SPEC compare under qemu-user), Evaluators
(qemu-icount prune; sampled MegaBOOM RTL search/holdout through the detached queues; F2 request file), Analyzer (static-asm),
and the agent proposer (reads proposals the working agent appended to proposals/*.json; every one carries a pre-registered prediction).

Use:  PYTHONPATH=<p8-loop>/code:<this>/code python -m uloop run --arch <this>/arch/exchange2.yaml --bench exchange2 ...
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time
from pathlib import Path

EX2 = os.environ.get("EX2_DIR", str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, os.path.join(EX2, "code"))
sys.path.insert(0, os.path.join(EX2, "code", "rvs"))

import ex2tool          # noqa: E402
import tunebuild        # noqa: E402
import rvs_lib as L     # noqa: E402

from uloop import registry                                             # noqa: E402
from uloop.config import thaw                                          # noqa: E402
from uloop.interfaces import (BinaryArtifact, CompilerSpec, EvalResult, EvalTicket, Measurement, Proposal)  # noqa: E402
from uloop.provenance.hashing import sha_file, sha_obj                 # noqa: E402

MODULES = ("logic", "brute")
PEEL = "--param=max-completely-peeled-insns=%d"
UNROLL = {"default": [], "off": ["-fno-unroll-loops"], "on": ["-funroll-loops"],
          "big": ["-funroll-loops", "--param=max-unrolled-insns=512", "--param=max-average-unrolled-insns=256"]}
SCHED = {"default": [], "no_sched2": ["-fno-schedule-insns2"], "no_sched": ["-fno-schedule-insns", "-fno-schedule-insns2"],
         "no_pressure": ["-fno-sched-pressure"]}
TUNE_FIELDS = {"int_mul": 3, "memory_cost": 7, "issue_rate": 4}


# --------------------------------------------------------------------------------------------- recipe (assignment -> per-module compile)
def module_part(assign: dict, m: str) -> dict:
    g = lambda k, d: assign.get(f"{m}_{k}", d)     # noqa: E731
    cc = g("cc", "S")
    flags = []
    if cc == "F":
        flags.append("-fopenmp")                    # as the F2-run F** objects (SPEC Fortran config)
    if g("peel", 0):
        flags.append(PEEL % int(g("peel", 0)))
    flags += UNROLL[g("unroll", "default")]
    if g("lop0", False):
        flags.append("--param=logical-op-non-short-circuit=0")
    if g("branch_cost", 0):
        flags.append("-mbranch-cost=%d" % int(g("branch_cost", 0)))
    flags += SCHED[g("sched", "default")]
    if g("align_loops", 0):
        flags.append("-falign-loops=%d" % int(g("align_loops", 0)))
    if not g("ipa_cp_clone", True):
        flags.append("-fno-ipa-cp-clone")
    part = {"cc": cc, "flags": flags, "plugin": "condinc" if g("condinc", False) else "none"}
    if g("fdo", False):
        part["fdo"] = True                          # GCC FDO (existing mechanism) on this module: profile from the TEST input, measured on TRAIN
    tune = {f: int(g(f, d)) for f, d in TUNE_FIELDS.items() if int(g(f, d)) != d}
    if tune:
        if cc != "F":
            raise ValueError(f"{m}: tune-field knobs need {m}_cc=F (the -mtune=boom compiler)")
        part["tune"] = tune
    return part


def recipe(assign: dict) -> dict:
    if not assign:
        return {}
    r = {m: module_part(assign, m) for m in MODULES}
    r["main"] = dict(r["brute"])                    # main program: follows the brute module's settings (0.9% of cycles)
    return r


# --------------------------------------------------------------------------------------------- plugins
class Ex2Base:
    name = "ex2_base"

    def prepare(self, arch, run_dir):
        ids = {"S": sha_file(ex2tool.FCS), "F": sha_file(ex2tool.FCF), "condinc_rx": sha_file(ex2tool.CI_RX), "condinc_p3": sha_file(ex2tool.CI_P3)}
        spec = CompilerSpec("stock", None, (), arch.gcc.get("tune_name", ""), {"stock": "GCC 15.1 -O3 -mtune=rocket, single TU (the F2 stock binary)", **ids})
        return {"gcc_id": sha_obj(ids)[:16], "stock": spec.to_json(), "version": "gcc 15.1 + F(-mtune=boom) + condinc"}


class Ex2Edit:
    """Whole-assignment backend: knobs -> per-module compile recipe; tune-field knobs build a compiler variant (tunebuild)."""
    name = "ex2_edit"

    def validate(self, arch, assignment):
        try:
            recipe(thaw(assignment))
        except Exception as e:   # noqa: BLE001
            return [str(e)]
        return []

    def apply(self, arch, assignment):
        r = recipe(thaw(assignment))
        for m in MODULES + ("main",):
            part = r[m]
            if "tune" in part:
                tid = "t_" + hashlib.sha256(json.dumps(part["tune"], sort_keys=True).encode()).hexdigest()[:8]
                tunebuild.build(tid, part["tune"])
                part["cc"] = "T:" + tid
        cid = sha_obj(r)[:16]
        return CompilerSpec(cid, None, ("@ex2=" + json.dumps(r, sort_keys=True),), arch.gcc.get("tune_name", ""), {"recipe": r})


class Ex2Builder:
    name = "ex2_build"
    supports_layout_seed = True

    def build(self, arch, bench, spec, layout_seed, out_dir):
        r = json.loads(spec.extra_flags[0][5:]) if spec.extra_flags else {}
        if not r:
            b = ex2tool.build("stock", "S", [], "none", layout_seed, outroot=out_dir)
        else:
            b = ex2tool.build_split("c", r, layout_seed, outroot=out_dir)
        return BinaryArtifact(b["exe"], b["sha256"], bench, spec.compiler_id, tuple(spec.extra_flags), layout_seed,
                              meta={"text_md5": b["text_md5"], "dir": b["dir"]})


def _valcache(arch, sha: str, inp: str, run_hint: str) -> Path:
    d = Path(EX2) / "valcache"
    d.mkdir(exist_ok=True)
    return d / f"{sha[:24]}.{inp}.json"


def validate_cached(arch, path: str, sha: str, inp: str = "train") -> dict:
    """QEMU validation + exact icount, cached by the sha256 of the LOADABLE IMAGE (same code and data layout => same behaviour; debug-info path
    strings do not matter). The exe-sha key is kept as a fallback for entries recorded by hand."""
    f0 = _valcache(arch, sha, inp, "")
    if f0.exists():
        return json.loads(f0.read_text())
    img = ex2tool.image_sha(path)
    f = _valcache(arch, "img" + img, inp, "")
    if f.exists():
        return json.loads(f.read_text())
    r = ex2tool.validate(path, inp, icount=True)
    f.write_text(json.dumps(r))
    return r


class Ex2Validator:
    name = "ex2_qemu"

    def validate(self, arch, binary, oracle):
        r = validate_cached(arch, binary.path, binary.sha256, "train")
        return {"ok": bool(r["ok"]), "label": "qemu-functional", "checks": {"spec_compare_s_txt_identical": bool(r["ok"]), "rc0": r["rc"] == 0},
                "icount": r["icount"], "detail": "train input, s.txt byte-identical to the SPEC reference output"}


class Ex2Icount:
    kind = "ex2_icount"
    label = "qemu-icount"

    def __init__(self, arch, spec, run_dir):
        self.arch, self.spec, self.run_dir = arch, spec, run_dir
        self._r = {}

    def capabilities(self):
        return {"splits": ["search"], "supports_ref": False, "supports_layout_seed": True, "cost_estimate": "minutes"}

    def prepare(self, arch, bench, stock):
        return {}

    def submit(self, req):
        k = req.key()
        a = validate_cached(self.arch, req.binary.path, req.binary.sha256)
        c = validate_cached(self.arch, req.control.path, req.control.sha256)
        self._r[k] = (a["icount"], c["icount"], req)
        return EvalTicket(self.kind, k, "DONE", "local")

    def poll(self, t):
        return "DONE"

    def result(self, t):
        a, c, req = self._r[t.key]
        v = a / c
        m = Measurement(self.label, "icount_ratio_vs_control", v, 1, (v, v), 0.0, req.split, req.input, "full", tuple(req.seeds),
                        req.control.sha256, {"icount": a, "icount_control": c, "deterministic": True})
        return EvalResult(t, [m], "exact dynamic instruction counts (train, whole run)")


# ---- sampled RTL
SHARE_LOGIC, SLC_LOGIC_STRATUM, D_BIAS = 0.244, 0.381, 0.0034
SLC_LOGIC_WIN = {0: 0.639, 7: 0.523, 12: 0.434}      # p5/p6 Slc windows (same matched windows) used as the logic-stratum scale
LOGIC_IDS = (0, 7, 12)
REF_WORK = "/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/work/jobs/exchange2_stock_mi1m"


def window_rows(job: str, ids) -> dict:
    """Per-window matched ratio vs the p3 stock windows ('cycles per unit of stock work') + HPM events/ki. Missing -> absent."""
    w = os.path.join(EX2, "jobs", job)
    plan = json.load(open(os.path.join(w, "plan.json")))
    ref = json.load(open(os.path.join(REF_WORK, "plan.json")))
    out = {}
    for s in plan["samples"]:
        if s["id"] not in ids:
            continue
        lg = os.path.join(w, "rtl-hpm", "s%03d.log" % s["id"])
        r = L.parse_rtl_log(lg)
        if not r["end"]:
            continue
        hi = s["warm"] + plan["M"]
        c = L.window_cycles(r["series"], 200000, hi)
        rs = next(x for x in ref["samples"] if x["id"] == s["id"])
        rr = L.parse_rtl_log(os.path.join(REF_WORK, "rtl", "s%03d.log" % s["id"]))
        cr = L.window_cycles(rr["series"], 200000, rs["warm"] + ref["M"])
        if c is None or cr is None:
            continue
        n, nr = hi - 200000, rs["warm"] + ref["M"] - 200000
        ratio = (c / n * s.get("rho", 1.0)) / (cr / nr)
        ev = None
        if r.get("hpm"):
            ins = [0] + [t[1] for t in r["series"][:len(r["hpm"])]]
            ev = []
            for e in range(6):
                v = [0] + [h[e] for h in r["hpm"]]
                a = _interp(ins, v, 200000); b = _interp(ins, v, hi)
                ev.append((b - a) / (n / 1000.0) if a is not None and b is not None else None)
        out[s["id"]] = {"ratio": ratio, "cpi": c / n, "rho": s.get("rho", 1.0), "hpm_per_ki": ev}
    return out


def _interp(xs, ys, x):
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), list(zip(xs, ys))[1:]):
        if x1 >= x and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


def stratified(rows: dict, rng=None) -> tuple[float, float, float]:
    lg = [rows[i]["ratio"] / SLC_LOGIC_WIN[i] for i in LOGIC_IDS if i in rows]
    br = [v["ratio"] for i, v in rows.items() if i not in LOGIC_IDS]
    B = sum(br) / len(br) if br else float("nan")
    Lr = SLC_LOGIC_STRATUM * math.exp(sum(math.log(x) for x in lg) / len(lg)) if lg else float("nan")
    return (1 - SHARE_LOGIC) * B * (1 + D_BIAS) + SHARE_LOGIC * Lr, B, Lr


def boot_ci(rows: dict, n=2000, seed=1):
    rng = random.Random(seed)
    lg = [i for i in LOGIC_IDS if i in rows]; br = [i for i in rows if i not in LOGIC_IDS]
    vals = []
    for _ in range(n):
        pick = [rng.choice(lg) for _ in lg] + [rng.choice(br) for _ in br] if lg and br else None
        if not pick:
            break
        rr = {}
        for j, i in enumerate(pick):
            rr[(i, j)] = rows[i]
        # rebuild in stratified() form
        lgs = [rows[i]["ratio"] / SLC_LOGIC_WIN[i] for i in pick if i in LOGIC_IDS]
        brs = [rows[i]["ratio"] for i in pick if i not in LOGIC_IDS]
        B = sum(brs) / len(brs); Lr = SLC_LOGIC_STRATUM * math.exp(sum(math.log(x) for x in lgs) / len(lgs))
        vals.append((1 - SHARE_LOGIC) * B * (1 + D_BIAS) + SHARE_LOGIC * Lr)
    vals.sort()
    return (vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]) if vals else None


class Ex2RtlSampled:
    """Sampled MegaBOOM RTL via the detached queues (code/q.sh bq|sq); polls the window logs. Windows: search = logic {0,7,12} + brute
    {1,9,4,10}; holdout = brute {2,5,8,11,14} (never used for a decision; the logic stratum has only 3 reference windows)."""
    kind = "ex2_rtl_sampled"
    label = "verilator-megaboom-rtl-sampled"

    def __init__(self, arch, spec, run_dir):
        self.arch, self.spec, self.run_dir = arch, spec, run_dir
        o = thaw(spec.opts)
        self.win = {"search": o.get("windows_search", [0, 7, 12, 1, 9, 4, 10]), "holdout": o.get("windows_holdout", [2, 5, 8, 11, 14]),
                    "final": o.get("windows_holdout", [2, 5, 8, 11, 14])}
        self._req = {}

    def capabilities(self):
        return {"splits": ["search", "holdout"], "supports_ref": False, "supports_layout_seed": False, "cost_estimate": "~10 min/window"}

    def prepare(self, arch, bench, stock):
        return {"ref_work": REF_WORK}

    def job(self, req):
        return "e_" + ex2tool.image_sha(req.binary.path)[:12]

    def _recipe(self, req):
        fl = req.binary.flags
        return json.loads(fl[0][5:]) if fl and fl[0].startswith("@ex2=") else {}

    def plan(self, req):
        """Module-factorized evaluation: a module whose compile recipe equals the declared incumbent's keeps the incumbent's windows
        (reported in raw.reused); only changed modules are simulated. Holdout always simulates its own windows."""
        ids = list(self.win[req.split])
        inc = Path(EX2) / "incumbent.json"
        if req.split != "search" or not inc.exists():
            return ids, {}
        I = json.loads(inc.read_text())
        r, ri = self._recipe(req), I["recipe"]
        reused = {}
        for mod, mids in (("logic", LOGIC_IDS), ("brute", tuple(i for i in ids if i not in LOGIC_IDS))):
            if r and r.get(mod) == ri.get(mod):          # main follows brute, so brute equality implies main equality; logic is independent of main
                reused[mod] = {"job": I["job"], "ids": list(mids)}
        keep = [i for i in ids if not any(i in v["ids"] for v in reused.values())]
        return keep, reused

    def submit(self, req):
        k = req.key()
        self._req[k] = req
        job = self.job(req)
        ids_l, _ = self.plan(req)
        ids = ",".join(str(i) for i in ids_l)
        marker = Path(EX2) / "jobs" / f"{job}.submitted.{req.split}"
        if ids and not marker.exists():
            exe = req.binary.path
            subprocess.run([os.path.join(EX2, "code/qpush.sh"), "bq", f"MODE=prep code/rtljob.sh {job} {exe} {ids} >> logs/rtl_{job}.txt 2>&1",
                            f"code/qpush.sh sq 'MODE=sim code/rtljob.sh {job} {exe} {ids} >> logs/rtl_{job}.txt 2>&1'"], check=True)
            marker.write_text(ids)
        return EvalTicket(self.kind, k, "RUNNING", f"queue bq/sq job {job} windows {ids}")

    def _done(self, req):
        job = self.job(req)
        w = Path(EX2) / "jobs" / job / "rtl-hpm"
        ids, reused = self.plan(req)
        def fin(wd, i):
            f = wd / ("s%03d.log" % i)
            return f.exists() and "RVS-END" in f.read_text(errors="replace")[-4000:]
        ok = all(fin(w, i) for i in ids)
        for v in reused.values():
            ok = ok and all(fin(Path(EX2) / "jobs" / v["job"] / "rtl-hpm", i) for i in v["ids"])
        return ok

    def poll(self, t):
        req = self._req[t.key]
        return "DONE" if self._done(req) else "RUNNING"

    def result(self, t):
        req = self._req[t.key]
        ids, reused = self.plan(req)
        rows = window_rows(self.job(req), set(ids)) if ids else {}
        for mod, v in reused.items():
            for i, r in window_rows(v["job"], set(v["ids"])).items():
                rows[i] = dict(r, reused_from=v["job"])
        if req.split == "search":
            v, B, Lr = stratified(rows)
            ci = boot_ci(rows)
            metric = "time_ratio_vs_control"
            note = ("two-stratum estimate: 0.756 x brute(mean of %d windows) x 1.0034 + 0.244 x logic(0.381 x geomean(win/Slc)); reused modules %s"
                    % (len([i for i in rows if i not in LOGIC_IDS]), sorted(reused) or "none"))
        else:
            br = [v_["ratio"] for v_ in rows.values()]
            B = sum(br) / len(br); v = B; Lr = None
            rr = random.Random(2); bs = sorted(sum(rr.choice(br) for _ in br) / len(br) for _ in range(2000))
            ci = (bs[50], bs[1949]); metric = "time_ratio_brute_stratum_vs_control"
            note = "brute stratum only, held-out windows %s (logic stratum not re-sampled)" % sorted(rows)
        m = Measurement(self.label, metric, v, len(rows), ci, None, req.split, req.input, "window-sampled", tuple(req.seeds), req.control.sha256,
                        {"windows": {str(i): r for i, r in rows.items()}, "brute_ratio": B, "logic_ratio": Lr, "job": self.job(req),
                         "reused": reused})
        return EvalResult(t, [m], note)


class Ex2F2Request:
    """Final lane. submit() appends pre-registered requests (candidate + same-seed stock control) to <dir>/fpga_requests.json for the FPGA lane
    agent; it never touches AWS/F2. poll() reads results/f2_final.tsv (label<TAB>real_s, transcribed by hand from the lane's results) and
    returns DONE once both rows exist. Prediction = the frozen winner's search-split ratio (frozen.json, SHA-pinned before this call) +- calibrated PI."""
    kind = "ex2_f2_request"
    label = "firesim-megaboom-f2"
    PI = 0.03

    def __init__(self, arch, spec, run_dir):
        self.arch, self.spec, self.run_dir = arch, spec, run_dir
        self._req = {}

    def capabilities(self):
        return {"splits": ["final"], "supports_ref": True, "supports_layout_seed": True, "cost_estimate": "hours (external lane)"}

    def prepare(self, arch, bench, stock):
        return {}

    @staticmethod
    def _lab(b, seed, inp, role):
        return "p8ex2_%s_%s_s%d_%s" % (role, b.sha256[:8], seed, inp)

    def submit(self, req):
        import fcntl
        k = req.key()
        self._req[k] = req
        seed = req.seeds[0] if req.seeds else 0
        fz = json.loads((Path(self.run_dir) / "frozen.json").read_text())
        pred = fz["winner"]["search_decision"]["ratio"]
        f = Path(EX2) / "fpga_requests.json"
        with open(Path(EX2) / "locks/fpga_req.lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            cur = json.loads(f.read_text()) if f.exists() else []
            have = {e["label"] for e in cur}
            for role, b in (("W", req.binary), ("S", req.control)):
                lab = self._lab(b, seed, req.input, role)
                if lab in have:
                    continue
                v = validate_cached(self.arch, b.path, b.sha256, "train")
                if not v["ok"]:
                    raise RuntimeError("refusing to request an unvalidated binary " + lab)
                dst = Path(EX2) / "private/fpga_bin" / lab
                dst.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copy(b.path, dst)
                cur.append({"label": lab, "priority": 1, "benchmarks": ["548.exchange2_r"], "size": req.input, "binary": str(dst),
                            "sha256": sha_file(str(dst)), "flags": " ".join(b.flags)[:2000],
                            "validated": "QEMU train: SPEC compare (s.txt) byte-identical; icount %s [qemu-icount]" % v["icount"],
                            "layout": "seed %d" % seed, "why": "loop final_eval (%s) %s" % (req.protocol, "winner" if role == "W" else "stock control at the same seed"),
                            "predicted_ratio_vs_stock": (pred if role == "W" else 1.0),
                            "predicted_ci": ([pred - self.PI, pred + self.PI] if role == "W" else [0.98, 1.02]),
                            "pair_with": "stock control at the same seed (p8ex2_S_*)"})
            f.write_text(json.dumps(cur, indent=1))
        return EvalTicket(self.kind, k, "EXTERNAL_WAIT", str(f))

    def _rows(self):
        f = Path(EX2) / "results/f2_final.tsv"
        d = {}
        if f.exists():
            for ln in f.read_text().splitlines():
                t = ln.split("\t")
                if len(t) >= 2 and not ln.startswith("#"):
                    d[t[0]] = float(t[1])
        return d

    def poll(self, t):
        req = self._req[t.key]
        seed = req.seeds[0] if req.seeds else 0
        r = self._rows()
        return "DONE" if self._lab(req.binary, seed, req.input, "W") in r and self._lab(req.control, seed, req.input, "S") in r else "EXTERNAL_WAIT"

    def result(self, t):
        req = self._req[t.key]
        seed = req.seeds[0] if req.seeds else 0
        r = self._rows()
        w, c = r[self._lab(req.binary, seed, req.input, "W")], r[self._lab(req.control, seed, req.input, "S")]
        v = w / c
        m = Measurement(self.label, "time_ratio_vs_control", v, 1, (v, v), 0.0, req.split, req.input, "full", tuple(req.seeds), req.control.sha256,
                        {"real_s": w, "real_s_control": c, "note": "F2 repeat noise ~5e-5; layout noise comes from the seeds"})
        return EvalResult(t, [m], "full %s run on F2, same-seed stock control" % req.input)


class Ex2StaticAsm:
    name = "ex2_static_asm"

    def analyze(self, arch, bench, binary, control, results):
        def stats(path):
            d = Path(path).parent
            out = {}
            for m in MODULES:
                o = d / f"{m}.o"
                if o.exists():
                    p = subprocess.run([ex2tool.TC + "size", "-A", str(o)], capture_output=True, text=True).stdout
                    out[m + "_text_bytes"] = sum(int(l.split()[1]) for l in p.splitlines() if l.startswith(".text"))
            return out
        a, c = stats(binary.path), stats(control.path)
        return {"features": {"module_text_bytes": a, "control_text_bytes": c,
                             "generated_instructions": "static .text bytes per module %s (control %s)" % (a, c)}, "label": "static-asm"}


class AgentProposer:
    """The working agent is the proposer: it appends proposals (knob assignment + rationale + prediction) to <EX2_DIR>/proposals/*.json
    BEFORE running the loop round; the stage SHA-pins the prediction before any build (loop's own gate)."""
    source_id = "agent"
    conventional = True

    def __init__(self, arch=None, **_):
        self.arch = arch

    def observe(self, results):
        pass

    def propose(self, ctx, k=4):
        from uloop.candidates import normalize
        seen = [json.dumps(h["knob_assignment"], sort_keys=True) for h in ctx.history]
        out = []
        for f in sorted((Path(EX2) / "proposals").glob("*.json")):
            for p in json.loads(f.read_text()):
                norm = normalize(ctx.arch, p["assignment"])
                if json.dumps(norm, sort_keys=True) in seen:
                    continue
                out.append(Proposal(p["assignment"], p["rationale"], p["prediction"], p.get("source_id", "agent"), p.get("conventional", True)))
                seen.append(json.dumps(norm, sort_keys=True))
                if len(out) >= k:
                    return out
        return out


def register():
    registry.BASE_PREPARERS.register("ex2_base", Ex2Base)
    registry.EDIT_BACKENDS.register("ex2_edit", Ex2Edit)
    registry.BUILDERS.register("ex2_build", Ex2Builder)
    registry.VALIDATORS.register("ex2_qemu", Ex2Validator)
    registry.EVALUATORS.register("ex2_icount", Ex2Icount)
    registry.EVALUATORS.register("ex2_rtl_sampled", Ex2RtlSampled)
    registry.EVALUATORS.register("ex2_f2_request", Ex2F2Request)
    registry.ANALYZERS.register("ex2_static_asm", Ex2StaticAsm)
    registry.PROPOSERS.register("agent", AgentProposer)
