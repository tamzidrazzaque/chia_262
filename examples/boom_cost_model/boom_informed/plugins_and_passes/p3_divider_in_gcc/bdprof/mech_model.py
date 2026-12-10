#!/usr/bin/env python3
"""mech_model.py DETAIL_JSON [mispredict=10] : per program, model divider cycles that each mechanism could remove
at runtime-divisor sites, from the bdprof operand profile.  Label: [model] (RTL closed-form latencies x profiled
operands); it assumes each divide's latency is fully exposed (upper bound; OoO overlap hides part of it).

 P-boom  : quotient-0 fast path where the boom_divfast gate fires (signed/unsigned, div/mod);
           saving = lat_q0 - q0 - mp*min(q0, n-q0) - n*1 (guard)   (pessimistic random-pattern mispredicts)
 P-gcc   : the same transform restricted to what GCC FDO's mod_subtract does (unsigned TRUNC_MOD, q0+q1 >= 50%)
 V-gcc   : GCC FDO divmod_fixed_value (top divisor >= 50%): saving ~= top_frac * (avg_lat - c), c = 1 for a power
           of two, 9 for a multiply-high sequence (RTL: 7-13 dependent latency)
"""
import json, sys, collections

det = json.load(open(sys.argv[1]))
mp = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
tot = collections.defaultdict(collections.Counter)
for key, s in det.items():
    prog = key.split("|")[0]
    fl = s["flags"]
    n = s["n"]
    t = tot[prog]
    if fl & 4:
        t["const_hw_cyc"] += s["lat"]  # what these would cost as HW divides (int_div too low)
        continue
    t["rt_cyc"] += s["lat"]
    t["rt_n"] += n
    q0, lq0 = s["q0"], s["lat_q0"]
    gain = lq0 - q0 - mp * min(q0, n - q0) - n
    S0 = lq0 / q0 if q0 else 66
    gate = q0 * (S0 - 1) - 14 * min(q0, n - q0) - n > 0
    if gate and gain > 0:
        t["P_boom"] += gain
    if (fl & 2) and not (fl & 1) and (q0 + s["q1"]) * 2 >= n and gain > 0:
        t["P_gcc"] += gain
    top = s["top"]
    if top:
        v, c = top[0]
        if c * 2 >= n:
            cc = 1 if v and (abs(v) & (abs(v) - 1)) == 0 else 9
            t["V_gcc"] += max(0.0, c * (s["lat"] / n - cc))
print(f"{'prog':18s} {'rt_divs':>12s} {'rt_cyc':>14s} {'P_boom':>12s} {'P_gcc':>12s} {'V_gcc':>12s} {'const_as_HW':>14s}")
for p, t in sorted(tot.items()):
    print(f"{p:18s} {t['rt_n']:12,.0f} {t['rt_cyc']:14,.0f} {t['P_boom']:12,.0f} {t['P_gcc']:12,.0f} {t['V_gcc']:12,.0f} {t['const_hw_cyc']:14,.0f}")
