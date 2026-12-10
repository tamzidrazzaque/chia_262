"""Compute every quantity used by tables, figures and numbers.md from the raw data files."""
import json, re, os, glob
from common import *

def compute():
    f = F2(); V = {"f": f}
    # ---- 1. headline per-benchmark ratios vs stock (seed-0 link order) ----
    cfgs = [("A", "p4A"), ("F**", "pFss"), ("F**ru", "pFru"), ("F**lop", "pFlop")]
    H = {}
    for b in INT10:
        H[b] = {n: f.ratio(b, l) for n, l in cfgs if f.has(b, l)}
    H["548.exchange2_r"]["Slc"] = f.ratio("548.exchange2_r", "p5_Slc")
    H["548.exchange2_r"]["F**lop+condinc"] = f.ratio("548.exchange2_r", "p6_ex2_Flopc_s0")
    V["H"] = H
    V["geo"] = {n: geomean(H[b][n] for b in INT10) for n, _ in cfgs if all(n in H[b] for b in INT10)}
    # derived, single-layout: F** geomean with exchange2 replaced by F**lop+condinc (NOT a headline)
    V["geo_derived_Fss_ex2Flopc"] = geomean([H[b]["F**"] if b != "548.exchange2_r" else H[b]["F**lop+condinc"] for b in INT10])
    V["geo_nonex2"] = {n: geomean(H[b][n] for b in INT10 if b != "548.exchange2_r") for n, _ in cfgs}
    # ---- layout (link-order) spread ----
    S = stock_seeds(f); V["stock_seeds"] = S
    LS = {}
    for b, lst in S.items():
        s0 = lst[0][1]; rs = [t / s0 for _, t in lst]
        LS[b] = dict(n=len(lst), ratios=rs, lo=min(rs), hi=max(rs), spread=max(rs) / min(rs) - 1, times=[t for _, t in lst])
    V["layout"] = LS
    # xalanc A seeds (paired same-seed A/stock) -- seed0 is p4A vs p4stock
    xb = "523.xalancbmk_r"
    xs = {0: ("p4stock", "p4A"), 1: ("xS1", "xA1"), 2: ("xS2", "xA2"), 3: ("xS3", "xA3")}
    V["xal_pairs"] = {k: (f.t(xb, a) if f.has(xb, a) else None, f.t(xb, c) if f.has(xb, c) else None) for k, (a, c) in xs.items()}
    V["xal_AS"] = {k: (c / a if a and c else None) for k, (a, c) in V["xal_pairs"].items()}
    allx = [f.t(xb, l) for l in ["p4stock", "xS1", "xS2", "xS3", "p4A", "xA1", "xA2", "xA3"] if f.has(xb, l)]
    V["xal_all_range"] = (min(allx), max(allx), max(allx) / min(allx) - 1)
    V["xal_Aonly_range"] = (lambda a: (min(a), max(a), max(a) / min(a) - 1))([f.t(xb, l) for l in ["p4A", "xA1", "xA2", "xA3"] if f.has(xb, l)])
    V["xal_A1_vs_stock0"] = f.t(xb, "xA1") / f.t(xb, "p4stock")
    # ---- 2. exchange2 seeds ----
    e = "548.exchange2_r"
    stk = {0: "p4stock", 1: "p6_ex2_S_s1", 2: "p6_ex2_S_s2"}
    cf = {"A (Anish)": {0: "p4A"}, "F**": {0: "pFss"},
          "F**lop": {0: "pFlop", 1: "p6_ex2_Flop_s1"},
          "Slt (lop0 + tree-loop-if-convert)": {0: "p6_ex2_Slt_s0", 1: "p6_ex2_Slt_s1"},
          "Slc (lop0 + condinc)": {0: "p5_Slc", 1: "p6_ex2_Slc_s1", 2: "p6_ex2_Slc_s2"},
          "F**lop+condinc": {0: "p6_ex2_Flopc_s0", 1: "p6_ex2_Flopc_s1"}}
    X = {}
    for n, d in cf.items():
        X[n] = {s: f.t(e, l) / f.t(e, stk[s]) for s, l in d.items() if f.has(e, l) and f.has(e, stk[s])}
    V["ex2"] = X
    V["ex2_lHP"] = f.ratio(e, "p6_ex2_lHP")
    r = lambda l: f.row(e, l)
    V["ex2_ipc"] = (r("p4stock")["cycles"] and float(r("p4stock")["instret"]) / float(r("p4stock")["cycles"]),
                    float(r("p5_Slc")["instret"]) / float(r("p5_Slc")["cycles"]))
    V["ex2_instret_ratio"] = float(r("p5_Slc")["instret"]) / float(r("p4stock")["instret"])
    # ---- 3. why Anish tuning hurts: leela factorial from phase2_result.json ----
    p2 = json.load(open(f"{R}/phase2_result.json")); txt = json.dumps(p2)
    m = re.search(r"divider (\d+\.\d)%, complete-peel cap (\d+\.\d)%, blanket -funroll-loops (\d+\.\d)%, branch cost 12 (-?\d+\.\d)%.*?-fira-loop-pressure (\d+\.\d)%, remaining tune table (-?\d+\.\d)%", txt)
    V["leela_shares"] = dict(divider=float(m[1]), peel=float(m[2]), unroll=float(m[3]), bc12=float(m[4]), iralp=float(m[5]), tune=float(m[6]))
    V["leela_shares_total"] = sum(V["leela_shares"].values())
    V["leela_A_sampled"] = 16.6
    lb = "541.leela_r"
    V["leela_f2"] = {n: H[lb][n] for n in H[lb]}
    V["x264_sP64"] = f.ratio("525.x264_r", "sP64")
    V["mcf_pSur_s"] = [f.ratio("505.mcf_r", "pSur")] + [f.t("505.mcf_r", l) / f.t("505.mcf_r", s) for l, s in
                       [("p6mcf_pSur_s1", "p6mcf_stock_s1"), ("p6mcf_pSur_s2", "p6mcf_stock_s2")] if f.has("505.mcf_r", l)]
    # ---- 4. train vs ref ----
    ref = {}
    for (b, size, lab), row in f.d.items():
        if size == "ref": ref.setdefault(b, {})[lab] = row["t"]
    V["ref"] = ref
    V["ex2_train_AS"] = H[e]["A"]
    V["ex2_ref_AS"] = ref[e]["p4A"] / ref[e]["p4stock"] if e in ref and "p4A" in ref[e] else None
    V["anish"] = dict(stock=919.62, A=866.27, ratio=866.27 / 919.62)  # [anish-f2], per p4-fpga-spec/log.md l.126,133
    V["p8_dirs"] = sorted(glob.glob(f"{R}/p8-generalization") + glob.glob(f"{R}/p8-bench/*"))
    # ---- 6. methodology ----
    rows = json.load(open(f"{R}/p5-sampling/results/p3_rows.json")); V["calib"] = rows
    err = [x["tool"] / x["f2"] - 1 for x in rows]
    V["calib_rms"] = (sum(x * x for x in err) / len(err)) ** .5; V["calib_n"] = len(rows)
    # ---- 7. sweep ----
    V["sweep"] = sweep(f); V["p7_controls"] = read_tsv(f"{P7}/p7_controls.tsv")
    # ---- 8. combination ----
    pad = {}
    for s in (0, 1, 2):
        sk = f"p6dcp_stock_s{s}"; pr = f"p6dcp_prog_s{s}"; bo = f"p6dcp_bothp_s{s}"
        if all(f.has(lb, x) for x in (sk, pr, bo)):
            pad[s] = dict(prog=f.t(lb, pr) / f.t(lb, sk), bothp=f.t(lb, bo) / f.t(lb, sk), bothp_prog=f.t(lb, bo) / f.t(lb, pr))
    V["leela_div"] = pad
    st = {0: "p4stock", 74: "p6exchange2_stock_s0p74", 146: "p6exchange2_stock_s0p146"}
    bt = {0: "p6exchange2_both_s0", 74: "p6exchange2_both_s0p74", 146: "p6exchange2_both_s0p146"}
    V["ex2_both_vs_stock"] = {k: f.t(e, bt[k]) / f.t(e, st[k]) for k in bt if f.has(e, bt[k]) and f.has(e, st[k])}
    V["ex2_fdo_vs_stock"] = f.ratio(e, "p6exchange2_gccfdo")
    V["ex2_fdo_vs_both"] = {k: f.t(e, "p6exchange2_gccfdo") / f.t(e, bt[k]) for k in bt if f.has(e, bt[k])}
    dj = "531.deepsjeng_r"
    V["dj"] = dict(P_rev=f.t(dj, "p6_dj_P") / f.t(dj, "p6_dj_rev"), HP_rev=f.t(dj, "p6_dj_HP") / f.t(dj, "p6_dj_rev"),
                   HP_P=f.t(dj, "p6_dj_HP") / f.t(dj, "p6_dj_P"), rev_stock=f.t(dj, "p6_dj_rev") / f.t(dj, "p4stock"))
    # p6-icache-layout xalanc candidates (rows appear when the queue finishes)
    V["xal_layout_cand"] = {l: f.t(xb, l) / f.t(xb, "p4stock") for l in f.labels() if l.startswith("p6x_") and f.has(xb, l)}
    V["n_rows"] = len(f.rows); V["labels"] = f.labels()
    return V

def sweep(f):
    """Rows of the p7 full-SPEC sweep: measured p7 rows + intrate rows reused from p4 (labelled), pending otherwise."""
    res = [r for r in read_tsv(f"{P7}/p7_results.tsv")]
    meas = {}
    for r in res:
        if r["status"] == "PASS" and r["control"] == "0" and r["real_s"] not in ("NA", ""):
            meas.setdefault((r["bench"], r["label"]), float(r["real_s"]))
    reused = {}
    for r in read_tsv(f"{P7}/p7_exclusions.tsv"):
        if r["status"] == "reused":
            m = re.match(r"p4 (\S+) (\S+) ([\d.]+)s", r["reason"])
            if m: reused[(r["bench"], r["label"])] = (float(m[3]), f"reused p4 {m[1]} {m[2]}")
    labels = ["p7F", "p7A", "p7Slc", "p7Fru", "p7lto", "p7fdo"]
    out = []
    for b in INT10 + FP13:
        def get(l):
            if (b, l) in meas: return meas[(b, l)], "measured (p7 instance)"
            if (b, l) in reused: return reused[(b, l)]
            return None, "pending"
        st, sts = get("p7stock")
        if st is None and b in INT10 and f.has(b, "p4stock"): st, sts = f.t(b, "p4stock"), "p4stock (sha256-identical to p7stock)"
        row = dict(bench=b, suite="intrate" if b in INT10 else "fprate", stock=st, stock_src=sts, cfg={})
        for l in labels:
            t, s = get(l); row["cfg"][l] = (t, s, (t / st) if (t and st) else None)
        out.append(row)
    return out
