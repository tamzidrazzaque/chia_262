#!/usr/bin/env python3
"""F2 TRAIN ratios vs p4stock per benchmark for the main labels (read-only tsv). [firesim-megaboom-f2], n=1 per cell unless noted. Geomean over benchmarks with both."""
import csv, math, collections
T = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv"
rows = [r for r in csv.reader(open(T), delimiter="\t") if r and not r[0].startswith("#")]
H = rows[0]; rows = [dict(zip(H, r)) for r in rows[1:] if r[H.index("spec_verify")] == "PASS"]
d = collections.defaultdict(dict)
for r in rows:
    if r["size"] == "train": d[r["bench"]].setdefault(r["label"], float(r["real_s"]))
labs = ["p4A", "pFss", "pFru", "pFlop", "p5_Slc", "p4lto", "pSur", "pMhw", "pFmut2"]
print("bench".ljust(18) + " ".join(l.rjust(7) for l in labs))
gm = {l: [] for l in labs}
for b in sorted(d):
    s = d[b].get("p4stock")
    if not s: continue
    out = []
    for l in labs:
        v = d[b].get(l)
        out.append(f"{v/s:7.4f}" if v else "      -"); 
        if v: gm[l].append(v / s)
    print(b.ljust(18) + " ".join(out))
print("geomean(n)".ljust(18) + " ".join(f"{math.exp(sum(map(math.log,gm[l]))/len(gm[l])):.4f}({len(gm[l])})".rjust(7) for l in labs if gm[l]))
