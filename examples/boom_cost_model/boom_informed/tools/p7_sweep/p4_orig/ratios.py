#!/usr/bin/env python3
"""ratios.py JOBPREFIX... : rows of results/fpga_results.tsv whose job id starts with a prefix, with
time ratio vs the first p4stock row of the same benchmark and size. [firesim-megaboom-f2]"""
import sys
P = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec"
rows = [l.rstrip("\n").split("\t") for l in open(f"{P}/results/fpga_results.tsv") if not l.startswith(("#", "job\t"))]
base = {}
for r in rows:
    if r[3] == "p4stock" and r[11] == "PASS":
        base.setdefault((r[1], r[2]), r)
pre = tuple(sys.argv[1:]) or ("",)
print("job\tbench\tsize\tlabel\treal_s\tinstret\tspec\tratio_vs_p4stock\tp4stock_job")
for r in rows:
    if not r[0].startswith(pre):
        continue
    b = base.get((r[1], r[2]))
    try:
        ratio = f"{float(r[5]) / float(b[5]):.4f}" if b else "NA"
    except ValueError:
        ratio = "NA"
    print("\t".join([r[0], r[1], r[2], r[3], r[5], r[9], r[11], ratio, b[0] if b else "-"]))
