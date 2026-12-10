#!/usr/bin/env python3
"""Per-benchmark F2 ratios vs p4stock from p4 fpga_results.tsv (read-only). [firesim-megaboom-f2], TRAIN, s0 layout, n=1/binary."""
import csv, math, collections, sys
T="/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv"
INT=["500.perlbench_r","502.gcc_r","505.mcf_r","520.omnetpp_r","523.xalancbmk_r","525.x264_r","531.deepsjeng_r","541.leela_r","548.exchange2_r","557.xz_r"]
d=collections.defaultdict(dict)
for r in csv.reader(open(T),delimiter='\t'):
    if not r or r[0].startswith('#') or r[0]=='job' or r[2]!='train' or r[11]!='PASS': continue
    d[r[1]].setdefault(r[3],float(r[5]))
cols=sys.argv[1:] or ["pFss","pFru","p4A","pMhw","pFlop","pSur","pFmut2"]
print("bench\tstock_s\t"+"\t".join(cols))
g=collections.defaultdict(list)
for b in INT:
    st=d[b]['p4stock']; row=[b,"%.2f"%st]
    for c in cols:
        v=d[b].get(c)
        row.append("%.4f"%(v/st) if v else "-")
        if v: g[c].append(v/st)
    print("\t".join(row))
print("geomean\t\t"+"\t".join("%.4f(n=%d)"%(math.exp(sum(map(math.log,g[c]))/len(g[c])),len(g[c])) if g[c] else "-" for c in cols))
