#!/usr/bin/env python3
"""Candidate ref-ratio predictions [model]x[qemu-icount]x[firesim-megaboom-f2 train+ref of A and stock].
 logic-type candidates (Slc, Flopc, lHP, Flop: the change is in new_solver mispredicts): CPI change in region L only (M1).
 unroll/param-type candidates (Fss, Fru, Fpg, both, gccfdo, lto): the CPI change is split between regions B and L in the proportion measured for A
   (A: kB=0.9618, kL=0.7948 from the exact two-row solve), scaled by one factor lambda fitted to the candidate's F2 train time.
 bracket: logic-type [family, M1+0.01]; family-type [min(M3,fam), max(M1,fam)] (M2 = B-only is excluded as implausible by the A solve: kL<kB). Prediction is made BEFORE any F2 ref run of the candidate. stock cB,cL from the two stock F2 rows."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model2 import *
cB, cL, R = fit_stock()
kBA, kLA = 0.9618, 0.7948
S0 = 76.79e9
# F2 train time ratios vs stock s0 (p4stock row 76.79 s; layout seed 0)
TRAIN = {"Fss": 71.38, "Fru": 74.80, "Flop": 69.67, "Slc": 65.71, "Flopc": 63.91, "lHP": 64.99, "Fpg": 71.24, "gccfdo": 70.27, "both": 71.19, "lto": 75.25}
TYPE = {"Slc": "L", "Flopc": "L", "lHP": "L", "Flop": "L", "Fss": "F", "Fru": "F", "Fpg": "F", "both": "F", "gccfdo": "F", "lto": "F"}
def pred(lab):
    Bt, Lt = regions(lab, "train"); Br, Lr = regions(lab, "ref"); ct = TRAIN[lab] * 1e9
    out = {}
    kL = (ct - Bt * cB) / (Lt * cL); out["M1"] = Br * cB + Lr * cL * kL
    kB = (ct - Lt * cL) / (Bt * cB); out["M2"] = Br * cB * kB + Lr * cL
    k = ct / (Bt * cB + Lt * cL); out["M3"] = k * (Br * cB + Lr * cL)
    # family: kB=1-lam*(1-kBA), kL=1-lam*(1-kLA)
    a = Bt * cB * (1 - kBA) + Lt * cL * (1 - kLA); lam = (Bt * cB + Lt * cL - ct) / a
    out["fam"] = Br * cB * (1 - lam * (1 - kBA)) + Lr * cL * (1 - lam * (1 - kLA))
    return {m: v / 907.675e9 for m, v in out.items()}
if __name__ == "__main__":
    res = {}
    for lab in sys.argv[1:] or list(TRAIN):
        if not os.path.exists(f"{H}/private/run/{lab}.ref/bp"): print(lab, "pending"); continue
        p = pred(lab); c = p["M1"] if TYPE[lab] == "L" else p["fam"]
        lo, hi = ((p["fam"], p["M1"] + 0.01) if TYPE[lab] == "L" else (min(p["M3"], p["fam"]), max(p["M1"], p["fam"])))
        res[lab] = {"central": round(c, 4), "lo": round(lo, 4), "hi": round(hi, 4), "all": {k: round(v, 4) for k, v in p.items()}}
        print(f"{lab:7s} train {TRAIN[lab]/76.79:.4f} -> ref central {c:.4f} bracket [{lo:.4f},{hi:.4f}]  {res[lab]['all']}")
    json.dump(res, open(H + "/results/model3_predictions.json", "w"), indent=1)
