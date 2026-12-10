#!/usr/bin/env python3
"""exchange2 candidate/stock instruction ratios, train vs ref [qemu-icount], plus F2 train time ratio for reference [firesim-megaboom-f2]."""
import json, glob, os
H = "/scratch/trazzaque/SLICE/boom-research/p8-generalization"
R = {}
for f in glob.glob(H + "/results/qrun/*.json"):
    d = json.load(open(f))
    if "icount" in d: R[(d["label"], d["size"])] = d
f2tr = {"stock": 1.0, "A": .9347, "Fss": .9296, "Fru": .9741, "Flop": .9073, "Slc": .8557, "Flopc": .8323, "lHP": .8464, "Fpg": .9278,
        "lto": .9800, "gccfdo": .9151, "both": .9271}
print(f"{'label':8s} {'trainN(e9)':>10s} {'refN(e9)':>10s} {'tr/stock':>9s} {'ref/stock':>9s} {'delta_pp':>8s} {'cmp_tr':>6s} {'cmp_ref':>6s} {'F2tr_t':>7s}")
for l in ["stock", "A", "Fss", "Fru", "Flop", "Slc", "Flopc", "lHP", "Fpg", "lto", "gccfdo", "both"]:
    t, r = R.get((l, "train")), R.get((l, "ref"))
    ts, rs = R.get(("stock", "train")), R.get(("stock", "ref"))
    row = f"{l:8s} "
    row += f"{t['icount']/1e9:10.2f} " if t else f"{'-':>10s} "
    row += f"{r['icount']/1e9:10.2f} " if r else f"{'-':>10s} "
    rt = t["icount"] / ts["icount"] if t and ts else None
    rr = r["icount"] / rs["icount"] if r and rs else None
    row += f"{rt:9.4f} " if rt else f"{'-':>9s} "
    row += f"{rr:9.4f} " if rr else f"{'-':>9s} "
    row += f"{100*(rr-rt):8.2f} " if rt and rr else f"{'-':>8s} "
    row += f"{t['specdiff']:>6s} " if t else f"{'-':>6s} "
    row += f"{r['specdiff']:>6s} " if r else f"{'-':>6s} "
    row += f"{f2tr.get(l,0):7.4f}"
    print(row)
