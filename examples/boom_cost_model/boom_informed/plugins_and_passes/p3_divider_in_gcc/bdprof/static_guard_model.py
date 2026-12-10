#!/usr/bin/env python3
"""static_guard_model.py BDP_SITES_TSV [mispredict=10] : [model] net divider-cycle effect of a profile-free
quotient-0 guard on every runtime-divisor site (boom_divfast static=1), from bdprof per-site operand profiles.
saving = cycles of q0 executions - 1 cycle each (fast arm); cost = 1 cycle/exec (cmp+branch, upper bound)
+ mispredict * min(q0, 1-q0) * n (pattern-free mispredict bound).  Also reports the profile-gated (P) variant."""
import sys, collections
f = sys.argv[1]; mp = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
hdr = None; agg = collections.defaultdict(lambda: collections.Counter())
for l in open(f):
    p = l.rstrip("\n").split("\t")
    if hdr is None: hdr = {k: i for i, k in enumerate(p)}; continue
    kind = p[hdr["kind"]]
    if kind.endswith("c"): continue           # constant divisor: expanded, not a HW divide
    n = float(p[hdr["n"]]); lat = float(p[hdr["lat_sum"]]); q0 = float(p[hdr["q0_frac"]]) * n
    lq0 = float(p[hdr["lat_q0_share"]]) * lat
    prog = p[hdr["prog"]].split("_r_")[0]
    save = lq0 - q0; cost = n + mp * min(q0, n - q0)
    a = agg[prog]
    a["n"] += n; a["lat"] += lat; a["save"] += save; a["cost"] += cost
    a["lose_sites"] += (save < cost); a["sites"] += 1
    if save > cost: a["P_net"] += save - cost
    else: a["lose_cyc"] += cost - save
print(f"# mispredict={mp}  [model] divider-latency cycles (exposed-latency upper bound), train")
print(f"{'prog':10s} {'rt_divs':>10s} {'div_cyc':>10s} {'S_save':>10s} {'S_cost':>10s} {'S_net':>10s} {'P_net':>10s} losing_sites")
for prog, a in sorted(agg.items()):
    print(f"{prog:10s} {a['n']:10.3g} {a['lat']:10.3g} {a['save']:10.3g} {a['cost']:10.3g} {a['save']-a['cost']:10.3g} {a['P_net']:10.3g} {int(a['lose_sites'])}/{int(a['sites'])} ({a['lose_cyc']:.3g} cyc)")
