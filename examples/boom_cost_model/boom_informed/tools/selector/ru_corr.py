#!/usr/bin/env python3
"""ru_corr.py: rank correlation of the R-RU2 model ratio (model cycles of the no-veto exe F / veto exe U1, TEST input [model]) with the measured F2 ratio pFss->pFru
(veto cycles / no-veto cycles, TRAIN [firesim-megaboom-f2]). A perfect model: model ratio r_m = F/U1 and F2 ratio r_f = U1/F -> strong NEGATIVE correlation of r_m with r_f (equivalently positive with 1/r_f).
IN-SAMPLE (R-RU2 was defined after seeing the F2 direction); no fitting; 10 benchmarks."""
import json, statistics as st, sys
sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p11-selector/code")
R = "/scratch/trazzaque/SLICE/boom-research"; H = f"{R}/p11-selector"
d = json.load(open(f"{H}/results/selector_decisions.json"))
rows = [l.rstrip("\n").split("\t") for l in open(f"{R}/p4-fpga-spec/results/fpga_results.tsv") if not l.startswith("#")][1:]
t = {(r[1], r[3]): float(r[5]) for r in rows if r[2] == "train" and r[4] == "0" and r[11] == "PASS"}
B = list(d)
m = [d[b]["ru2_model_ratio_F_over_U1"] for b in B]; f = [t[(b, "pFss")] / t[(b, "pFru")] for b in B]   # F / U1 time ratio measured (same orientation as model)
def rk(v): s = sorted(v); return [s.index(x) + 1 for x in v]
n = len(B); rho = 1 - 6 * sum((a - b) ** 2 for a, b in zip(rk(m), rk(f))) / (n * (n * n - 1))
print("model F/U1 (test, [model]) vs F2 F/U1 (train, [firesim-megaboom-f2]) n=10 benchmarks: Spearman %.3f Pearson %.3f" % (rho, st.correlation(m, f)))
for b, x, y in zip(B, m, f): print(f"{b:18s} model {x:.4f}  F2 {y:.4f}")
# same for the instruction-saving proxy R-RU: saving vs F2
s = [d[b]["ru_saving"] for b in B]; g = [t[(b, "pFru")] / t[(b, "pFss")] for b in B]
rho2 = 1 - 6 * sum((a - b) ** 2 for a, b in zip(rk(s), rk(g))) / (n * (n * n - 1))
print("R-RU proxy: instruction saving of unrolling (test) vs F2 veto cost pFru/pFss: Spearman %.3f Pearson %.3f" % (rho2, st.correlation(s, g)))
