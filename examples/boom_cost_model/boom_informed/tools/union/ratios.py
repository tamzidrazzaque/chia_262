#!/usr/bin/env python3
"""ratios.py : tables for the union stream. Sources: p4 fpga_results.tsv [firesim-megaboom-f2] (read-only), state/val/*.json [qemu-icount]. One label per column."""
import csv, glob, json, math, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p9lib import P, INT
T = "/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv"
f2 = collections.defaultdict(dict)
for r in csv.reader(open(T), delimiter='\t'):
    if not r or r[0].startswith('#') or r[0] == 'job' or r[2] != 'train' or r[11] != 'PASS': continue
    f2[r[1]].setdefault(r[3], float(r[5]))
def gm(v): v = [x for x in v if x]; return math.exp(sum(map(math.log, v)) / len(v)) if v else None
def f(x): return "-" if x is None else f"{x:.4f}"
print("== F2 TRAIN s0 ratios vs p4stock [firesim-megaboom-f2] (n=1 per binary; layout noise: see log.md)")
cols = ["pFss", "pFru", "p4A", "pMhw"] + [l for l in sorted({l for b in f2.values() for l in b}) if l.startswith("p9")]
print("bench\t" + "\t".join(cols) + "\tbest-F2-row(label)")
tot = collections.defaultdict(list)
for b in INT:
    st = f2[b]["p4stock"]; row = [b]
    for c in cols:
        v = f2[b].get(c); row.append(f(v / st if v else None)); tot[c].append(v / st if v else None)
    best = min(((v / st, l) for l, v in f2[b].items() if not l.startswith("p9")), default=None)
    row.append(f"{best[0]:.4f}({best[1]})")
    print("\t".join(row))
print("geomean\t" + "\t".join(f(gm(tot[c])) for c in cols))
print("\n== exact dynamic instruction counts, train [qemu-icount]")
ic = {}
for lab in sorted(os.listdir(f"{P}/state/val")):
    for b in INT:
        d = json.load(open(f"{P}/state/val/{lab}/{b}.json")) if os.path.exists(f"{P}/state/val/{lab}/{b}.json") else {}
        if d.get("icount"): ic[(lab, b)] = d["icount"]
labs = sorted({l for l, _ in ic})
print("bench\t" + "\t".join(labs) + "\t" + "\t".join(l + "/stock" for l in labs if l != "p7stock"))
rt = collections.defaultdict(list)
for b in INT:
    s = ic.get(("p7stock", b)); row = [b] + [str(ic.get((l, b), "-")) for l in labs]
    for l in labs:
        if l == "p7stock": continue
        v = ic.get((l, b)); r = v / s if v and s else None; row.append(f(r)); rt[l].append(r)
    print("\t".join(row))
print("geomean\t" + "\t" * len(labs) + "\t".join(f(gm(rt[l])) for l in labs if l != "p7stock"))
