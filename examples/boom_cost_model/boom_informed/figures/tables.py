import json
from common import *
from results import compute
V = compute(); H = V["H"]; T = f"{OUT}/tables"
def emit(name, header, rows, cap=""):
    write_csv(f"{T}/{name}.csv", header, rows); write_tex(f"{T}/{name}.tex", header, rows, cap)

# T1 headline
hdr = ["benchmark", "stock s", "A", "F**", "F**ru", "F**lop", "Slc", "F**lop+condinc", "stock link-order range"]
rows = []
for b in INT10:
    L = V["layout"].get(b); rg = f"{L['lo']:.3f}-{L['hi']:.3f} (n={L['n']})" if L and L["n"] > 1 else "TBD (no link-order runs)"
    rows.append([SHORT[b], f"{V['f'].t(b,'p4stock'):.2f}"] + [fmt(H[b].get(n)) if n in H[b] else "-" for n in ["A", "F**", "F**ru", "F**lop", "Slc", "F**lop+condinc"]] + [rg])
rows.append(["geomean (10)", ""] + [fmt(V["geo"][n]) for n in ["A", "F**", "F**ru", "F**lop"]] + ["-", "-", ""])
emit("t1_headline_fpga", hdr, rows, "time/stock GCC 15.1, train, link-order seed 0 " + L_F2)
# T2 exchange2 seeds
rows = []
for n, d in V["ex2"].items():
    rows.append([n] + [fmt(d.get(s)) if s in d else "n/a" for s in (0, 1, 2)])
emit("t2_exchange2_seeds", ["config", "seed 0", "seed 1", "seed 2"], rows, "time/stock at same link order " + L_F2)
# T3 why
s = V["leela_shares"]
rows = [["exchange2", "A 0.935", "unrolling cuts logic-module mispredicts ~28%", "[verilator-megaboom-rtl-sampled + hpm] (p5-packaging/log.md)"],
        ["leela", f"A {H['541.leela_r']['A']:.3f}", f"int_div: divides on 62-69 cycle slow path; share of A regression {s['divider']}%", "[verilator-megaboom-rtl-sampled] phase2_result.json"],
        ["leela", "", f"blanket unroll share {s['unroll']}%; peel cap share {s['peel']}%; ira-loop-pressure {s['iralp']}%, branch cost 12 {s['bc12']}%, rest {s['tune']}% (sum 100%)", "[verilator-megaboom-rtl-sampled] phase2_result.json"],
        ["x264", f"A {H['525.x264_r']['A']:.3f}", f"peel cap 64 alone (sP64) {V['x264_sP64']:.3f} vs stock", L_F2],
        ["xalancbmk", f"A {H['523.xalancbmk_r']['A']:.3f}", "I-cache growth: I$ MPKI 10.7 -> 17.2 (stock -> A); layout noise comparable (same-link-order A/stock 1.009-1.079)", "[verilator-megaboom-rtl-hpm]; " + L_F2]]
emit("t3_why_A_hurts", ["benchmark", "F2 ratio", "mechanism", "source"], rows)
# T4 train vs ref
e = "548.exchange2_r"; ref = V["ref"]
rows = [["exchange2 stock", f"{V['f'].t(e,'p4stock'):.2f}", f"{ref[e]['p4stock']:.2f}", "", L_F2],
        ["exchange2 A", f"{V['f'].t(e,'p4A'):.2f}", f"{ref[e]['p4A']:.2f}", "", L_F2],
        ["exchange2 A/stock", fmt(V["ex2_train_AS"]), fmt(V["ex2_ref_AS"]), f"train {(V['ex2_train_AS']-1)*100:+.1f}% ref {(V['ex2_ref_AS']-1)*100:+.1f}%", L_F2],
        ["Anish ref stock -> A (GCC 13.2, 648)", "", f"919.62 -> 866.27", f"{(V['anish']['ratio']-1)*100:+.1f}%", L_ANISH]]
for b in INT10:
    if b != e and b not in ref: rows.append([SHORT[b] + " ref", "", "TBD", "", "p8-generalization / fpga_results.tsv size=ref"])
    elif b != e: rows.append([SHORT[b] + " ref rows", "", str(ref[b]), "", L_F2])
emit("t4_train_vs_ref", ["row", "train s", "ref s", "note", "source"], rows)
# T5 classification (verified against phase3_partial.json critic list)
crit = json.load(open(f"{R}/phase3_partial.json"))["critic"]["classification"]
def chk(k): return any(k in c for c in crit)
assert all(chk(k) for k in ["F**ru", "peel cap 64", "F**lop", "p5_Slc", "Fpg", "NEITHER"]), "classification text changed: review t5"
cls = [
 ["lop0 (logical-op-non-short-circuit=0)", "CONVENTIONAL", "existing --param", "none (ties F**: 1.0017 vs 0.9999)"],
 ["int_div / divmod expansion (-mtune=megaboom)", "CONVENTIONAL", "existing tune field; -mtune=rocket already complies", "none: hardware VALUE, existing decision"],
 ["peel cap 64 vs 128", "CONVENTIONAL", "existing --param", "none"],
 ["unrolling (blanket / mut2 / -fno-unroll-loops)", "CONVENTIONAL", "existing flags/params", "none"],
 ["-mtune=megaboom (F**)", "CONVENTIONAL", "undoes A's losses; byte-identical code to the F** tune", "none; overlaps Anish"],
 ["F**ru", "CONVENTIONAL", "= -fno-unroll-loops (within 0.15% dyn. insns on 10/10)", "none"],
 ["selective if-conversion (condinc)", "CANDIDATE uarch-aware", "lop0 part is existing; condinc not reached by -ftree-loop-if-convert", "Slt control now on F2: Slc beats Slt by ~4% (0.848 vs 0.883, seed 1). Open: static compare vs -fif-conversion2 / branch cost; exchange2 only, pattern match, not profile-driven"],
 ["divider-exposure model", "CANDIDATE (science)", "compiler consequence is conventional (int_div)", "mechanism result, not a compiler win"],
 ["FP-divider offload of win-rate divide", "CANDIDATE uarch-aware", "new option (fcvt.d.w + fdiv.d on idle FP divider)", "small: -0.4% vs program-only on leela (F2); program FDO-equivalent exists"],
 ["per-loop trip-count unrolling (Fpg / both)", "CANDIDATE (prototype)", "ties F** on exchange2; GCC FDO ties it", "demonstration, not a win"],
 ["layout-aware code placement", "CANDIDATE (unproven)", "existing: -freorder-functions+FDO, -falign-functions, linker order", "no F2 result yet: " + (", ".join(f"{k} {v:.3f}" for k, v in V["xal_layout_cand"].items()) or "TBD (p6-icache-layout rows not yet in fpga_results.tsv)")],
]
emit("t5_classification", ["item", "class", "existing GCC equivalent", "strict novelty status / evidence"], cls)
# T6 methodology
retr = [["sampled-RTL vs FPGA", f"{V['calib_n']} ratios, rms {V['calib_rms']*100:.1f}%, 95% PI [-2.3%,+3.4%]", "[verilator-megaboom-rtl-sampled] vs [firesim-megaboom-f2]"],
        ["known failures", "x264 +2-3% high; mcf Sur +9.0% vs F2 +4.9%", "p5-sampling"],
        ["FPGA drift check", "76.79 vs 76.81 s (+3.6e-4); same-instance repeat 5e-5", L_F2],
        ["RETRACTED: branch cost 12", "A vs A-br4 +0.44% [-0.75,+1.34]: no cycle effect", L_SAMP],
        ["RETRACTED: invariant-div xalancbmk -3.5%", "layout, not the pass", L_F2],
        ["F**ru", "= -fno-unroll-loops, not a new mechanism", "phase3 critic"],
        ["RETRACTED: mcf pSur +4.9%", "seeds " + " / ".join(f"{x:.3f}" for x in V["mcf_pSur_s"]) + ": layout", L_F2]]
emit("t6_methodology_trust", ["item", "value", "source"], retr)
# T7 sweep
sw = V["sweep"]; rows = []
for r in sw:
    row = [SHORT.get(r["bench"], r["bench"]), r["suite"], fmt(r["stock"], 2)]
    for l in ["p7F", "p7A", "p7Slc", "p7Fru", "p7lto", "p7fdo"]:
        rt = r["cfg"][l][2]; row.append(fmt(rt) if rt else "pending")
    row.append(r["cfg"]["p7F"][1]); rows.append(row)
emit("t7_full_spec_sweep", ["benchmark", "suite", "stock s", "F**", "A", "Slc", "F**ru", "LTO", "FDO", "F** source"], rows, "RUNNING " + L_F2)
# T8 combination
rows = [["leela divide: program x hw / program-only", "; ".join(f"seed{k} {v['bothp_prog']:.4f}" for k, v in V["leela_div"].items()), "-0.4%, small", L_F2],
        ["exchange2 unrolling: GCC FDO / per-loop both", "; ".join(f"{k} {v:.4f}" for k, v in V["ex2_fdo_vs_both"].items()), "FDO 0.7-1.3% ahead, n=1 FDO binary: tie within layout", L_F2],
        ["deepsjeng branch forms HP / P", f"{V['dj']['HP_P']:.4f}", "no gain (P/rev 0.9859, HP/rev 0.9888)", L_F2],
        ["leela branch forms P vs HP", "TBD", "F2 relink rows queued (qe7b/qe7c)", "p4-fpga-spec/log.md"]]
emit("t8_phase3_combination", ["comparison", "ratio", "reading", "source"], rows)
print("tables ok")
