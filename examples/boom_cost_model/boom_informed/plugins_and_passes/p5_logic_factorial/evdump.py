#!/usr/bin/env python3
"""evdump.py JOB.json[:sub] [--ids ..] : per-window CPI and all 6 HPM events per 1k insns over [200k, warm+M).
Events: br_mispred cfi_tgt dtlb flush icache dcache. [verilator-megaboom-rtl-hpm-sampled windows]"""
import sys, os, json, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rvs'))
import rvs_lib as L
sys.argv, args = sys.argv[:1], sys.argv[1:]
ids = None
if '--ids' in args: i = args.index('--ids'); ids = set(map(int, args[i+1].split(','))); args = args[:i] + args[i+2:]
def interp(xs, ys, x):
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), list(zip(xs, ys))[1:]):
        if x1 >= x and x1 > x0: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
for spec in args:
    p, _, sub = spec.partition(':'); sub = sub or 'rtl-hpm'; j = json.load(open(p))
    w = j.get('work') or os.path.join(os.path.dirname(os.path.abspath(p)), j['name']); plan = json.load(open(os.path.join(w, 'plan.json')))
    for s in plan['samples']:
        if ids and s['id'] not in ids: continue
        f = os.path.join(w, sub, 's%03d.log' % s['id'])
        if not os.path.exists(f): continue
        r = L.parse_rtl_log(f)
        if not r['end'] or not r.get('hpm'): continue
        lo, hi = 200000, s['warm'] + s.get('len', plan['M']); c = L.window_cycles(r['series'], lo, hi)
        ins = [0] + [t[1] for t in r['series'][:len(r['hpm'])]]
        ev = [(interp(ins, [0] + [h[e] for h in r['hpm']], hi) - interp(ins, [0] + [h[e] for h in r['hpm']], lo)) * 1000 / (hi - lo) for e in range(6)]
        print('%-14s s%03d CPI %.4f  misp %.2f cfi %.2f dtlb %.2f flush %.3f I$ %.3f D$ %.3f' % (j['name'], s['id'], c / (hi - lo), *ev))
