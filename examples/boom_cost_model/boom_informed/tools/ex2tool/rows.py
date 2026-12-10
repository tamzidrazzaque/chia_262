#!/usr/bin/env python3
"""rows.py JOB [JOB...] [--ids 0,7,...]: per-window matched ratio vs the p3 stock windows + HPM events per kilo-instruction
(misp = branch mispredicts, cfi = target mispredicts, flush, I$ miss, D$ miss) and the two-stratum whole-program estimate
[verilator-megaboom-rtl-sampled]. JOB may be a p6 job json path (read-only) or a name under jobs/."""
import sys, os, json
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('EX2_DIR', D)
sys.path.insert(0, D + '/code'); sys.path.insert(0, D)
import importlib.util
sys.path.insert(0, '/scratch/trazzaque/SLICE/boom-research/p8-loop/code')
sp = importlib.util.spec_from_file_location('uloop_ex2', D + '/code/uloop_ex2/__init__.py'); X = importlib.util.module_from_spec(sp); sp.loader.exec_module(X)
ids = None
args = sys.argv[1:]
if '--ids' in args:
    i = args.index('--ids'); ids = set(int(x) for x in args[i + 1].split(',')); del args[i:i + 2]
for j in args:
    if os.path.exists(j):          # external (p6) job json: use its work dir
        w = os.path.join(os.path.dirname(os.path.abspath(j)), json.load(open(j))['name']); name = '../../../p6-branch-form/jobs/' + os.path.basename(w)
        rows = X.window_rows(os.path.relpath(w, X.EX2 + '/jobs'), ids or set(range(16)))
    else:
        rows = X.window_rows(j, ids or set(range(16)))
    print('== %s' % j)
    for i in sorted(rows):
        r = rows[i]; h = r['hpm_per_ki'] or [None] * 6
        f = lambda v: '%.2f' % v if v is not None else '  - '
        print('  s%03d %s ratio %.3f  CPI %.3f  misp/ki %s cfi %s flush %s I$ %s D$ %s' % (i, 'L' if i in X.LOGIC_IDS else 'B', r['ratio'], r['cpi'], f(h[0]), f(h[1]), f(h[3]), f(h[4]), f(h[5])))
    if all(i in rows for i in X.LOGIC_IDS) and any(i not in X.LOGIC_IDS for i in rows):
        v, B, L = X.stratified(rows); ci = X.boot_ci(rows)
        print('  two-stratum whole %.4f [%.4f, %.4f]  (brute %.4f, logic %.4f)' % (v, ci[0], ci[1], B, L))
