#!/usr/bin/env python3
"""Copy the candidate exchange2 exes (private, SPEC-derived) into private/exe/LABEL and write exes.json (sha256)."""
import hashlib, json, os, shutil
B = "/scratch/trazzaque/SLICE/boom-research"
S4 = B + "/p4-fpga-spec/private/spec-out"
C = {
 "stock":  S4 + "/p4stock/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.p4stock",
 "A":      S4 + "/p4A/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.p4A",
 "Fss":    S4 + "/pFss/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.pFss",
 "Fru":    S4 + "/pFru/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.pFru",
 "Flop":   S4 + "/pFlop/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.pFlop",
 "Slc":    S4 + "/p5_Slc/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.p5_Slc",
 "Flopc":  B + "/p6-branch-form/private/fpga_bin/ex2_Flopc_s0",
 "lHP":    B + "/p6-branch-form/private/fpga_bin/exchange2_r_base.u_exchange2_lHP",
 "Fpg":    B + "/p5-closures/private/fpg/ex2/exchange2_r_base.Fpg",
 "lto":    S4 + "/p4lto/benchspec/CPU/548.exchange2_r/exe/exchange2_r_base.p4lto",
 "S1": B + "/p6-branch-form/private/fpga_bin/ex2_S_s1",
 "Slc1": B + "/p6-branch-form/private/fpga_bin/ex2_Slc_s1",
 "Flopc1": B + "/p6-branch-form/private/fpga_bin/ex2_Flopc_s1",
 "S2": B + "/p6-branch-form/private/fpga_bin/ex2_S_s2",
 "Slc2": B + "/p6-branch-form/private/fpga_bin/ex2_Slc_s2",
 "gccfdo": B + "/p6-trip-unroll/private/build/548.exchange2_r/gccfdo/exchange2_r.gccfdo",
 "both":   B + "/p6-trip-unroll/private/build/548.exchange2_r/both/exchange2_r.both",
}
out = {}
for k, p in C.items():
    if not os.path.exists(p): print("MISSING", k, p); continue
    d = f"/scratch/trazzaque/SLICE/boom-research/p8-generalization/private/exe/{k}"
    os.makedirs(d, exist_ok=True)
    dst = d + "/exchange2_r"
    shutil.copyfile(p, dst); os.chmod(dst, 0o755)
    h = hashlib.sha256(open(dst, "rb").read()).hexdigest()
    out[k] = {"src": p, "exe": dst, "sha256": h}
    print(k, h[:12])
json.dump(out, open("/scratch/trazzaque/SLICE/boom-research/p8-generalization/private/exes.json", "w"), indent=1)
