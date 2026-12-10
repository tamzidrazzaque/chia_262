#!/usr/bin/env python3
"""Two-region carry model for exchange2 [model] x [qemu-icount] x [firesim-megaboom-f2].
Regions: B = __brute_force_* (digits_2, brute, covered), L = everything else. Stock CPI per region (cB, cL) is fitted exactly to the two stock F2 rows
(train, ref). For a candidate with F2 TRAIN ratio r_tr and exact per-region instruction counts (train and ref), the unknown CPI change is attributed to
  M1: region L only, M2: region B only, M3: both regions by the same factor.
and the ref ratio is predicted. Validated out of sample on A (F2 ref known). Nothing here is fitted to a candidate's ref time."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from funcshare import profile, H
F2 = {"train": {"stock": (76.79e9, 148.4944e9), "A": (71.77e9, 151.0459e9)},
      "ref": {"stock": (907.675e9, 1947.605e9), "A": (866.134e9, 1972.092e9)}}
TR = {"stock": 1.0, "A": 71.775/76.79, "Fss": 71.38/76.79, "Fru": 74.80/76.79, "Flop": 69.67/76.79, "Slc": 65.71/76.79, "Flopc": 63.91/76.79 * 1.0,
      "lHP": 64.99/76.79, "Fpg": 71.24/76.79, "gccfdo": 70.27/76.79, "both": 71.19/76.79, "lto": 75.25/76.79}
def regions(lab, sz):
    N, t = profile(lab, sz)
    B = sum(w for f, w in t.items() if "brute_force" in f); return B, N - B
def fit_stock():
    Btr, Ltr = regions("stock", "train"); Br, Lr = regions("stock", "ref")
    ct, cr = 76.79e9, 907.675e9
    # solve [Btr Ltr; Br Lr] [cB cL] = [ct cr]
    det = Btr * Lr - Ltr * Br
    cB = (ct * Lr - Ltr * cr) / det; cL = (Btr * cr - Br * ct) / det
    return cB, cL, (Btr, Ltr, Br, Lr)
def predict(lab, cB, cL, rtr):
    Bt, Lt = regions(lab, "train"); Br, Lr = regions(lab, "ref")
    ct = rtr * 76.79e9
    out = {}
    kL = (ct - Bt * cB) / (Lt * cL); out["M1_L_only"] = (Br * cB + Lr * cL * kL, kL)
    kB = (ct - Lt * cL) / (Bt * cB); out["M2_B_only"] = (Br * cB * kB + Lr * cL, kB)
    k = ct / (Bt * cB + Lt * cL); out["M3_uniform"] = (k * (Br * cB + Lr * cL), k)
    return out
if __name__ == "__main__":
    cB, cL, R = fit_stock()
    print(f"stock fit: cB={cB:.4f} cL={cL:.4f}  L share of time train {R[1]*cL/76.79e9:.3f} ref {R[3]*cL/907.675e9:.3f}")
    labs = sys.argv[1:] or ["A", "Fss", "Slc", "Flopc", "lHP", "Fpg", "gccfdo", "both", "lto"]
    for lab in labs:
        if not (os.path.exists(f"{H}/private/run/{lab}.ref/bp") and os.path.exists(f"{H}/private/run/{lab}.train/bp")): print(lab, "pending"); continue
        p = predict(lab, cB, cL, TR[lab])
        s = " ".join(f"{m}={v[0]/907.675e9:.4f}(k={v[1]:.3f})" for m, v in p.items())
        print(f"{lab:7s} train F2 {TR[lab]:.4f} -> ref pred {s}")
