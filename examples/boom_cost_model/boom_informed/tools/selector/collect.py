#!/usr/bin/env python3
"""collect.py: gather the per-benchmark MEASURABLE characteristics the selector may use into results/characteristics.json. Reads only existing p7/p9/p11 outputs (read-only).
No F2 data is read here. No SPEC material is written (only numbers). Labels: qemu-icount (TEST input), qemu-functional profile (TEST), static-asm, model."""
import collections, glob, json, os, subprocess, sys
R = "/scratch/trazzaque/SLICE/boom-research"
H = f"{R}/p11-selector"; P9 = f"{R}/p9-union"; P7 = f"{R}/p7-sweep"
INT = "500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r".split()
def ic(label, b):
    f = f"{H}/results/icount_test/{label}__{b}.json"
    if not os.path.exists(f): return None
    d = json.load(open(f)); return d["icount"] if all(r == 0 for r in d["rcs"]) else None
# gate statistics: objects -> benchmark. Ambiguous basenames resolved by nm size-sets of U1 vs U2gfs objects (see log.md 13:40): predict.o(1) and mcf.o(1) belong to 502.gcc_r.
log = collections.defaultdict(list)
for l in open(f"{P9}/logs/gate_decisions.tsv"):
    a, b = l.split(); log[a].append(b)
ROOT = f"{P9}/work/bulk/spec-out/p9U2gfs/benchspec/CPU"
gate = {}
for b in INT:
    bd = glob.glob(f"{ROOT}/{b}/build/build_base_p9U2gfs.*")[0]
    objs = [os.path.relpath(p, bd) for p in glob.glob(bd + "/**/*.o", recursive=True)]
    conv_tu = 0; sites = 0
    for o in objs:
        k = o if o in log else os.path.basename(o)
        vals = log.get(k, [])
        if len(vals) == 0: continue
        if k in ("predict.o", "mcf.o"):
            v = int(max(vals, key=int)) if b == "502.gcc_r" else 0
        elif k == "spec_qsort/spec_qsort.o": v = 0
        else: v = int(vals[0]) if vals[0].isdigit() else 0
        if v > 0: conv_tu += 1; sites += v
    gate[b] = dict(n_objects=len(objs), converted_tus=conv_tu, converted_sites=sites)
out = {}
for b in INT:
    c = dict(bench=b)
    c["gate"] = gate[b]
    c["icount_test"] = {l: ic(l, b) for l in ("p7stock", "p7lto", "p7F", "p9U1", "p9U2gfs", "p9U2lto", "p9U2ltoL")}
    c["lto_links"] = os.path.exists(f"{P7}/private/exe/p7lto/{b}")
    vf = f"{P7}/state/val/p7lto/{b}.json"
    c["lto_validates_train_p7"] = (json.load(open(vf)).get("status") == "PASS") if os.path.exists(vf) else None   # not available for mcf/exchange2
    tf = f"{H}/results/icount_test/p7lto__{b}.json"
    sf = f"{H}/results/icount_test/p7stock__{b}.json"
    # SPEC compare on the TEST-input run of the LTO exe; if that harness check already FAILS for the stock exe (perlbench: sub-perl test names, harness artifact),
    # the LTO exe validates iff its compare output is identical to stock's under the same harness (and p7 train validation PASS exists)
    lt = json.load(open(tf)) if os.path.exists(tf) else None; st = json.load(open(sf)) if os.path.exists(sf) else None
    c["lto_validates"] = bool(lt and (lt.get("test_validates") or (st and not st.get("test_validates") and lt["compare"] == st["compare"] and c["lto_validates_train_p7"])))
    pd = f"{P9}/private/place/{b}"
    if not os.path.exists(pd + "/prof.json"): pd = f"{H}/results/place_extra/{b}"
    if os.path.exists(pd + "/prof.json"):
        pj = json.load(open(pd + "/prof.json")); F = pj["funcs"]; tot = sum(f["w"] for f in F.values())
        def fp(cov):
            acc = 0; by = 0
            for f in sorted(F.values(), key=lambda f: -f["w"]):
                if acc >= cov * tot: break
                acc += f["w"]; by += f["size"]
            return by
        m = json.loads(subprocess.run(["python3", f"{H}/code/place_model.py", pd + "/prof.json", pd + "/c3.ord"], capture_output=True, text=True, check=True).stdout)
        c["place"] = dict(profile_dir=pd.replace(R, "."), test_dyn_instr=pj["total"], fp90=fp(.9), fp99=fp(.99), fp999=fp(.999), mpki_default=m["mpki_default"], mpki_c3=m["mpki_c3"], mpki_saving=m["mpki_saving"])
    else:
        c["place"] = None
    c["bp_test"] = {}
    for l in ("p7F", "p9U1", "p9U2gfs"):
        f = f"{H}/results/bp_test/{l}__{b}.json"
        if os.path.exists(f):
            d = json.load(open(f))
            if all(r == 0 for r in d["rcs"]): c["bp_test"][l] = dict(icount=d["icount"], tage_miss=d["tage_miss"], cond_branches=d["cond_branches"])
    out[b] = c
json.dump(out, open(f"{H}/results/characteristics.json", "w"), indent=1)
print("wrote characteristics.json")
