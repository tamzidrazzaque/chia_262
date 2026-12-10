#!/usr/bin/env python3
"""Train-vs-ref analysis from the F2 result tsv (read-only). [firesim-megaboom-f2]. Prints ratios vs the benchmark's first p4stock row
(train) and, for ref, vs the ref p4stock row. Layout seeds are folded in as separate rows (label suffix)."""
import csv, collections, statistics as st
T = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv"
rows = [r for r in csv.reader(open(T), delimiter="\t") if r and not r[0].startswith("#")]
H = rows[0]; rows = [dict(zip(H, r)) for r in rows[1:]]
rows = [r for r in rows if r["spec_verify"] == "PASS"]
def sec(r): return float(r["real_s"])
stock = collections.defaultdict(list)
for r in rows:
    if r["label"] in ("p4stock",): stock[(r["bench"], r["size"])].append(r)
print("stock repeats:")
for k, v in sorted(stock.items()): print(" ", k, [r["real_s"] for r in v])
print("\nA ref vs train, exchange2:")
def get(b, s, l): return [r for r in rows if r["bench"] == b and r["size"] == s and r["label"] == l][0]
for s in ("train", "ref"):
    a, b = get("548.exchange2_r", s, "p4A"), get("548.exchange2_r", s, "p4stock")
    t = sec(a) / sec(b); n = int(a["instret"]) / int(b["instret"]); ipc = float(a["ipc"]) / float(b["ipc"])
    print(f"  {s}: time {t:.4f} instret {n:.4f} IPC {ipc:.4f}  stock cycles {int(b['cycles'])/1e9:.2f}e9 instret {int(b['instret'])/1e9:.1f}e9")
tr = sec(get("548.exchange2_r","train","p4A"))/sec(get("548.exchange2_r","train","p4stock"))
rf = sec(get("548.exchange2_r","ref","p4A"))/sec(get("548.exchange2_r","ref","p4stock"))
print(f"  gain train {100*(1-tr):.2f}%  ref {100*(1-rf):.2f}%  carry {(1-rf)/(1-tr):.3f}")
# cycle decomposition: train time = a*N*CPI ; where did the extra 1.9 pp go? CPI change
for s in ("train","ref"):
    a, b = get("548.exchange2_r", s, "p4A"), get("548.exchange2_r", s, "p4stock")
    dN = int(a["instret"]) / int(b["instret"]) - 1; dC = int(a["cycles"]) / int(b["cycles"]) - 1
    print(f"  {s}: dInsns {100*dN:+.2f}%  dCycles {100*dC:+.2f}%  dCPI {100*((1+dC)/(1+dN)-1):+.2f}%")
print("\nTrain candidate ratios for exchange2 (vs mean of 3 p4stock-identical rows):")
base = [sec(r) for r in rows if r["bench"]=="548.exchange2_r" and r["size"]=="train" and r["label"] in ("p4stock","p6_ex2_S_s1")]
b0 = st.mean(base[:3]) if base else 0
for r in rows:
    if r["bench"]=="548.exchange2_r" and r["size"]=="train": print(f"  {r['label']:22s} {sec(r):7.2f} {sec(r)/b0:.4f} IPC {r['ipc']}")
