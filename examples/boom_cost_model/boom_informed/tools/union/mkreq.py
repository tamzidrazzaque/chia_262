#!/usr/bin/env python3
"""mkreq.py : write ../fpga_requests.json from private/exe/<label>/<bench> + state/val/*.json (PASS only; sha256 == manifest == validation sha).
Entries only for binaries that passed SPEC train compare under QEMU. Pre-registered predictions are copied from log.md (PRED_* below, written 12-06 19:30
before any timing). Contains no SPEC material (paths of private exes only)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, INT, load_json, sha256
PRED = {
 "S_c3": {"523.xalancbmk_r": [.80,.65,1.00], "520.omnetpp_r": [.97,.93,1.01]},
 "S_fs": {"523.xalancbmk_r": [1.00,.93,1.07], "520.omnetpp_r": [1.00,.97,1.03]},
 "EX2IC": {"548.exchange2_r": [1.02,.97,1.07]},
 "U1": {"500.perlbench_r": [1.003, .985, 1.02], "502.gcc_r": [1.000, .985, 1.015], "505.mcf_r": [1.000, .97, 1.03], "520.omnetpp_r": [1.000, .98, 1.02],
        "523.xalancbmk_r": [.97, .90, 1.04], "525.x264_r": [.985, .96, 1.01], "531.deepsjeng_r": [1.010, .995, 1.025], "541.leela_r": [.988, .980, .996],
        "548.exchange2_r": [.974, .965, .983], "557.xz_r": [1.003, .99, 1.015]},
 "U2": {"500.perlbench_r": [1.00, .97, 1.03], "502.gcc_r": [.985, .95, 1.01], "505.mcf_r": [.94, .90, .98], "520.omnetpp_r": [.96, .92, 1.00],
        "523.xalancbmk_r": [.75, .62, .95], "525.x264_r": [.98, .95, 1.01], "531.deepsjeng_r": [1.010, .99, 1.03], "541.leela_r": [.98, .96, 1.00],
        "548.exchange2_r": [.85, .81, .89], "557.xz_r": [1.00, .985, 1.015]},
}
def entry(label, labdir, benches, prio, kind, flags, layout, why, pred=None, basis=""):
    bins = {}
    for b in benches:
        d = f"{P}/private/exe/{labdir}/{b}"
        v = load_json(f"{P}/state/val/{labdir}/{b}.json", {})
        if v.get("status") != "PASS": continue
        man = {}
        for l in open(f"{d}/SHA256"):
            s, n = l.split(); man[n] = s
        mains = [n for n in man if not (n.startswith("ldecod") or n.startswith("imagevalidate"))]
        if len(mains) != 1: continue
        m = mains[0]
        if man[m] != v["sha256"].get(m): continue
        helpers = {f"{d}/{n}": man[n] for n in man if n != m}
        bins[b] = {"exe": f"{d}/{m}", "sha256": man[m], "helpers": helpers,
                   "validated": f"{v['t']} QEMU-user TRAIN, SPEC specdiff PASS, exe sha256 == manifest [qemu-functional]" + (f", {v['icount']} insns [qemu-icount]" if v.get("icount") else "")}
    if not bins: return None
    e = {"label": label, "priority": prio, "compiler_path_or_config": kind, "flags": flags, "benchmarks": list(bins), "size": "train", "binaries": bins,
         "layout_control": layout, "why": why, "prediction_basis": basis}
    if pred: e["predicted_ratio_vs_stock"] = {b: pred[b][0] for b in bins if b in pred}; e["prediction_band"] = {b: pred[b][1:] for b in bins if b in pred}
    return e
if __name__ == "__main__":
    R = []
    U1F = "GCC 15.1 MB2 frontends (p5-packaging) -mtune=megaboom-ru on the p4stock flag set (SPEC base: -O3 -march=rv64imafdc -mabi=lp64d -static, C -std=c99 -fno-strict-aliasing)"
    U2F = U1F + "; TU-level pattern gate: --param=logical-op-non-short-circuit=0 + boom_condinc plugin only in TUs where the plugin converts >=1 site (else the U1 object); -ffunction-sections; final link with --section-ordering-file = C3 order from a TEST-input profile (benchmark-specific); 505.mcf_r: U1 flags + -flto=2 instead"
    for (label, labdir, bl, prio, kind, flags, lay, why, pk) in json.load(open(f"{P}/work/req_plan.json")):
        e = entry(label, labdir, bl, prio, {"U1": U1F, "U2": U2F}.get(kind, kind), {"U1": "-mtune=megaboom-ru", "U2": "see compiler_path_or_config"}.get(kind, flags), lay, why,
                  PRED.get(pk), f"vs p4stock/p7stock at the same layout seed; pre-registered 2026-12-06 19:30 in p9-union/log.md; band = 95% incl. layout sd")
        if e: R.append(e)
    json.dump(R, open(f"{P}/fpga_requests.json", "w"), indent=1)
    print("wrote", len(R), "requests:", [(e["label"], len(e["benchmarks"])) for e in R])
