#!/usr/bin/env python3
"""results/summary_table.txt: exchange2 candidates, three roles side by side. [firesim-megaboom-f2] train (n=1, layout seed 0 unless noted), [qemu-icount] train/ref insn ratios,
[model] predicted F2 ref ratio (written before any F2 ref run of the candidate), F2 ref where it exists."""
import json, os
H = "/scratch/trazzaque/SLICE/boom-research/p8-generalization"
P = json.load(open(H + "/results/model3_predictions.json"))
TR = {"A": 71.775/76.79, "Fss": 71.38/76.79, "Slc": 65.71/76.79, "Flopc": 63.91/76.79, "lHP": 64.99/76.79, "Fpg": 71.24/76.79, "gccfdo": 70.27/76.79, "both": 71.19/76.79}
REF = {"A": 866.134/907.675}
ic = {}
for l in TR:
    t, r, s = [json.load(open(f"{H}/results/qrun/{x}.json")) if os.path.exists(f"{H}/results/qrun/{x}.json") else None for x in (f"{l}.train", f"{l}.ref", "stock.train")]
    sr = json.load(open(f"{H}/results/qrun/stock.ref.json")); ss = s
    ic[l] = (t["icount"]/ss["icount"] if t else None, r["icount"]/sr["icount"] if r else None)
print("cand    F2tr   gain_tr  insn_tr insn_ref  pred_ref [bracket]        pred_gain carry  F2_ref")
for l in TR:
    p = P.get(l); g = 1 - TR[l]
    pr = f"{p['central']:.4f} [{p['lo']:.3f},{p['hi']:.3f}]" if p else "-"
    pg = f"{100*(1-p['central']):5.1f}%" if p else "-"; carry = f"{(1-p['central'])/g:5.2f}" if p else "-"
    if l in REF: pr, pg, carry = f"(F2) {REF[l]:.4f}", f"{100*(1-REF[l]):5.1f}%", f"{(1-REF[l])/g:5.2f}"
    print(f"{l:7s} {TR[l]:.4f} {100*g:5.1f}%  {ic[l][0] or 0:.4f}  {ic[l][1] or 0:.4f}  {pr:26s} {pg:>8s} {carry:>6s}  {REF.get(l,'-')}")
