#!/usr/bin/env python3
"""compare.py: per-window matched ratios vs p3 stock windows + HPM, plain two-stratum whole (0.244 logic + 0.756 brute) with bootstrap CI,
fraction of condinc win recovered. [verilator-megaboom-rtl-sampled] ratios; [verilator-megaboom-rtl-hpm] mispredicts/ki. No SPEC material."""
import os, sys, json, math, random
D = "/scratch/trazzaque/SLICE/boom-research/p10-ifconv"; os.environ["EX2_DIR"] = D
sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p8-loop/code"); sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r/code"); sys.path.insert(0, "/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r/code/rvs")
import importlib.util
sp = importlib.util.spec_from_file_location("u", "/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r/code/uloop_ex2/__init__.py")
X = importlib.util.module_from_spec(sp); sp.loader.exec_module(X)
LG = (0, 7, 12); BR = (1, 9, 4, 10); SH = 0.244
V = ["Sl", "Slt", "Sl_m12", "Sl_m12_fdo", "Slc"]
rows = {v: X.window_rows(v + "_s0", set(LG + BR)) for v in V}
def strat(r, pick_l=LG, pick_b=BR, geo=False):
    l = [r[i]["ratio"] for i in pick_l]; b = [r[i]["ratio"] for i in pick_b]
    L = math.exp(sum(map(math.log, l)) / len(l)) if geo else sum(l) / len(l)
    B = sum(b) / len(b); return SH * L + (1 - SH) * B, L, B
rng = random.Random(1)
def boot(r, f, n=4000):
    out = []
    for _ in range(n):
        pl = [rng.choice(LG) for _ in LG]; pb = [rng.choice(BR) for _ in BR]
        out.append(f(r, pl, pb))
    out.sort(); return out[int(.025 * n)], out[int(.975 * n)]
res = {}
print("window ratios vs stock (matched cycles per unit stock work) and misp/ki [verilator-megaboom-rtl-sampled]/[verilator-megaboom-rtl-hpm]")
for v in V:
    r = rows[v]; assert all(i in r for i in LG + BR), (v, sorted(r))
    print("== %s" % v)
    for i in LG + BR:
        h = r[i]["hpm_per_ki"]
        print("  s%03d %s ratio %.3f CPI %.3f rho %.3f misp/ki %s" % (i, "L" if i in LG else "B", r[i]["ratio"], r[i]["cpi"], r[i]["rho"], "%.2f" % h[0] if h else "-"))
    w, L, B = strat(r); wg = strat(r, geo=True)[0]; ci = boot(r, lambda r, a, b: strat(r, a, b)[0])
    res[v] = dict(whole=w, whole_geo=wg, logic=L, brute=B, ci=ci,
                  logic_misp=sum(r[i]["hpm_per_ki"][0] for i in LG) / 3, brute_misp=sum(r[i]["hpm_per_ki"][0] for i in BR) / 4,
                  logic_cpi=sum(r[i]["cpi"] for i in LG) / 3, brute_cpi=sum(r[i]["cpi"] for i in BR) / 4)
    print("  whole %.4f [%.4f,%.4f] (geo-logic %.4f) logic %.4f brute %.4f | logic misp/ki %.2f brute %.2f | CPI logic %.3f brute %.3f" % (w, ci[0], ci[1], wg, L, B, res[v]["logic_misp"], res[v]["brute_misp"], res[v]["logic_cpi"], res[v]["brute_cpi"]))
wc, wl = res["Slc"]["whole"], res["Sl"]["whole"]
print("\nfraction of condinc win recovered (1-whole_X)/(1-whole_Slc); increment over lop0 (Sl-X)/(Sl-Slc); |whole_X-whole_Slc|")
for v in V:
    w = res[v]["whole"]
    def f(r, a, b, v=v):
        return (1 - strat(r, a, b)[0])
    # bootstrap fraction jointly
    fr = []
    for _ in range(4000):
        pl = [rng.choice(LG) for _ in LG]; pb = [rng.choice(BR) for _ in BR]
        x = strat(rows[v], pl, pb)[0]; c = strat(rows["Slc"], pl, pb)[0]; fr.append((1 - x) / (1 - c))
    fr.sort(); res[v]["frac"] = (1 - w) / (1 - wc); res[v]["frac_ci"] = (fr[100], fr[3900])
    res[v]["incr"] = (wl - w) / (wl - wc); res[v]["gap"] = w - wc
    print("  %-11s whole %.4f frac %.2f [%.2f,%.2f] incr %.2f gap-to-Slc %+.4f" % (v, w, res[v]["frac"], fr[100], fr[3900], res[v]["incr"], res[v]["gap"]))
json.dump(res, open(D + "/results/sampled_compare.json", "w"), indent=1)
print("\ncalibrated p8 estimator (logic stratum anchored to Slc F2 0.381, brute x1.0034) [verilator-megaboom-rtl-sampled]")
cal = {}
for v in V:
    w, B, Lr = X.stratified(rows[v]); ci = X.boot_ci(rows[v]); cal[v] = w
    print("  %-11s cal-whole %.4f [%.4f,%.4f] brute %.4f logic %.4f" % (v, w, ci[0], ci[1], B, Lr))
cc = cal["Slc"]
for v in V: print("  %-11s frac-recovered(cal) %.2f" % (v, (1 - cal[v]) / (1 - cc)))
