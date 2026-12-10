#!/usr/bin/env python3
"""Write p8-generalization/fpga_requests.json: exchange2 REFRATE F2 requests (format as p6-*: label, priority, binaries{bench:{exe,sha256,helpers,validated}}, size=ref).
Binaries are private copies (private/exe/LABEL) of exes that already have F2 TRAIN rows; sha256 recomputed here; QEMU ref validation read from results/qrun/LABEL.ref.json.
Predictions: results/model3_predictions.json (written before any F2 ref run of the candidate) [model]. No SPEC material in this file."""
import json, hashlib, os
H = "/scratch/trazzaque/SLICE/boom-research/p8-generalization"
EX = json.load(open(H + "/private/exes.json"))
PRED = json.load(open(H + "/results/model3_predictions.json")) if os.path.exists(H + "/results/model3_predictions.json") else {}
# (request label, exe key, priority, F2 train row it pairs with, layout, why)
E = [
 ("p8r_Slc_s0",   "Slc",    1, "c8j01 p5_Slc 65.71 s (0.8557)", "seed0 (== p4stock layout)", "best static candidate on train; ref tests the function-mix carry (new_solver 10.2% -> 4.1% of insns)"),
 ("p8r_S_s1",     "S1",     1, "baj01 p6_ex2_S_s1 76.78 s", "seed1 stock relink (layout control for Slc_s1)", "stock layout control at ref: pairs with p8r_Slc_s1 and with the existing c5j01 (s0) ref row"),
 ("p8r_Slc_s1",   "Slc1",   1, "baj02 p6_ex2_Slc_s1 65.12 s", "seed1", "layout replicate of the Slc ref ratio: ref/stock must be taken at the SAME seed (S_s1)"),
 ("p8r_Fss_s0",   "Fss",    2, "c7aj01 pFss 71.38 s (0.9296)", "seed0", "F** (A + divider rule + peel cap 128): unroll-family carry test; A ref is known (0.9542)"),
 ("p8r_Flopc_s0", "Flopc",  2, "baj09 p6_ex2_Flopc_s0 63.91 s (0.8323)", "seed0", "best train candidate; logic-solver mispredict fix on top of F**"),
 ("p8r_lHP_s0",   "lHP",    2, "eaj04 p6_ex2_lHP 64.99 s (0.8464)", "seed0", "bform per-site decisions from the TEST-input profile: the only candidate whose search input (test) differs from both train and ref"),
 ("p8r_both_s0",  "both",   3, "taj03 p6exchange2_both_s0 71.19 s (0.9271)", "seed0", "trip-count/FDO-style policy from the TEST profile: held-out profile at ref"),
 ("p8r_gccfdo_s0","gccfdo", 3, "taj05 p6exchange2_gccfdo 70.27 s (0.9151)", "seed0", "existing-GCC mechanism (F** + -fprofile-use, TEST profile): novelty control at ref"),
 ("p8r_Fpg_s0",   "Fpg",    3, "cgj07 Fpg 71.24 s (0.9278)", "seed0", "veto list derived from the TRAIN run: ref is the held-out test of an in-sample train result"),
 ("p8r_Flopc_s1", "Flopc1", 3, "baj04 p6_ex2_Flopc_s1 63.34 s", "seed1", "layout replicate for Flopc"),
]
out = []
for lab, key, pri, pair, lay, why in E:
    x = EX[key]; r = json.load(open(f"{H}/results/qrun/{key}.ref.json")) if os.path.exists(f"{H}/results/qrun/{key}.ref.json") else None
    t = json.load(open(f"{H}/results/qrun/{key}.train.json")) if os.path.exists(f"{H}/results/qrun/{key}.train.json") else None
    sha = hashlib.sha256(open(x["exe"], "rb").read()).hexdigest(); assert sha == x["sha256"]
    if not (r and r.get("specdiff") == "PASS" and r.get("sha256") == sha): print("NOT VALIDATED ON REF YET:", lab); continue
    p = PRED.get(key) or PRED.get(key.rstrip('0123456789').replace('Slc','Slc') if key in ('Slc1','Flopc1') else key) or ({'central': 1.0, 'lo': 0.985, 'hi': 1.015} if key == 'S1' else None)
    out.append({
        "label": lab, "priority": pri, "size": "ref", "benchmarks": ["548.exchange2_r"],
        "binaries": {"548.exchange2_r": {"exe": x["exe"], "sha256": sha, "helpers": {},
            "validated": f"QEMU-user REFRATE (puzzle arg 6): exit 0, SPEC specdiff PASS vs refrate/output/s.txt, {r['icount']} insns [qemu-icount]"
                         + (f"; train {t['icount']} insns specdiff {t['specdiff']}" if t else "")}},
        "stage_hint": "code/pseudo_rundir.sh LABEL 548.exchange2_r EXE SHA p4stock ref (BASE=p4stock, SIZE=ref); command line './exchange2_r 6'; same exe as the F2 TRAIN row below",
        "pairs_with_f2_train_row": pair, "layout_control": lay, "why": why,
        "compare_to_existing_ref_rows": "c5j01 p4stock ref 907.68 s (seed0), c5j02 p4A ref 866.14 s",
        "expected_target_seconds": round(907.7 * (p["central"] if p else 0.95)),
        "predicted_ratio_vs_stock_ref": ({"548.exchange2_r": p["central"], "bracket": [p["lo"], p["hi"]]} if p else {"548.exchange2_r": None}),
        "prediction_basis": "results/model3_predictions.json: two-region model (stock CPI per region fitted to the two stock F2 rows, exact ref function mix [qemu-icount], candidate F2 train time); written before any F2 ref run of this binary" if p else "see log.md PRE-REGISTRATION (Slc: after QEMU ref)",
    })

# ---- mid-size benchmark: 541.leela_r REF (cheapest mid-size ref: ~1655 target-s each) -- only when QEMU ref validated (results/qleela/KEY.ref.json)
LE = json.load(open(H + "/private/leela_exes.json")) if os.path.exists(H + "/private/leela_exes.json") else {}
LL = [("p8r_leela_stock_s0", "stock_s0", 4, 1.0, [0.985, 1.015], "padded stock (p6-divide-context pad control): pairs with F2 train rows dpj01 275.06 s",
       "seed0 pad control, same objects as the fdofdiv exe"),
      ("p8r_leela_fdofdiv_s0", "fdofdiv_s0", 4, 0.980, [0.960, 1.000], "GCC FDO from the TEST profile + FP-divider move (p6-divide-context): F2 train fdofdiv/stock 0.982/0.967/0.974 (s0/s1/s2), rows dfj02/dfj04/dfj06",
       "seed0; paired with p8r_leela_stock_s0 (same pad layout)")]
for lab, key, pri, pr, br, pair, lay in LL:
    qf = f"{H}/results/qleela/{key}.ref.json"
    if key not in LE or not os.path.exists(qf): print("NOT VALIDATED ON REF YET:", lab); continue
    r = json.load(open(qf)); x = LE[key]; sha = hashlib.sha256(open(x["exe"], "rb").read()).hexdigest(); assert sha == x["sha256"] == r["sha256"]
    if r["specdiff"] != "PASS" or r["rc"] != 0: print("REF VALIDATION FAILED:", lab); continue
    out.append({"label": lab, "priority": pri, "size": "ref", "benchmarks": ["541.leela_r"],
        "binaries": {"541.leela_r": {"exe": x["exe"], "sha256": sha, "helpers": {},
            "validated": f"QEMU-user REFRATE (ref.sgf): exit 0, SPEC specdiff PASS vs refrate/output/ref.out, {r['icount']} insns [qemu-icount]"}},
        "stage_hint": "code/pseudo_rundir.sh LABEL 541.leela_r EXE SHA p4stock ref", "pairs_with_f2_train_row": pair, "layout_control": lay,
        "why": "mid-size ref (leela ~9 h wall each): held-out-profile (TEST) candidate; tests whether a 2.5-3% train gain survives the ref input",
        "compare_to_existing_ref_rows": "none on F2 yet (QEMU ref: p4stock 2435.84e9 insns, p4A 2557.94e9)",
        "expected_target_seconds": round(1655 * pr), "predicted_ratio_vs_stock_ref": {"541.leela_r": pr, "bracket": br},
        "prediction_basis": "log.md PRE-REGISTRATION 4 (written before any F2 ref run): carry 0.7-1.0 of the train effect; leela function mix is input-stable"})
json.dump(out, open(H + "/fpga_requests.json", "w"), indent=1)
print(len(out), "requests written;", sum(o["expected_target_seconds"] for o in out), "target-s total")
