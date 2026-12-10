#!/usr/bin/env python3
"""stockbuild.py BENCH REFBUILD LABEL [--jobs 3]: replay the compile+link lines of a finished SPEC build (its make.out) with the
SAME compiler and flags, keeping the objects, so that relink.py can produce whole-TU link-order layout seeds of that exact
binary. Writes private/build/BENCH/LABEL/{<exe>.LABEL, link.json}. Seed 0 must reproduce the reference .text (checked by caller).
No benchmark material."""
import argparse, concurrent.futures as cf, json, os, shlex, subprocess
P = '/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll'
ap = argparse.ArgumentParser(); ap.add_argument('bench'); ap.add_argument('ref'); ap.add_argument('label'); ap.add_argument('--jobs', type=int, default=3)
a = ap.parse_args(); b = a.bench
mk = os.path.join(a.ref, 'make.x264_r.out' if b.startswith('525') else 'make.out')
lines = [shlex.split(l.strip()) for l in open(mk, errors='replace') if 'riscv64-unknown-linux-gnu-g' in l.split(' ')[0]]
comp = [t for t in lines if '-c' in t]; link = [t for t in lines if '-c' not in t][-1]
farm = '%s/private/farm/%s' % (P, b); out = '%s/private/build/%s/%s' % (P, b, a.label); od = out + '/obj'
os.makedirs(od, exist_ok=True)
def one(t):
    o = t[t.index('-o') + 1]; cp = os.path.join(od, o.replace('/', '__'))
    if not os.path.exists(cp):
        tt = list(t); tt[tt.index('-o') + 1] = cp + '.tmp.o'
        r = subprocess.run(['nice', '-n', '15'] + tt, cwd=farm, stderr=subprocess.PIPE, text=True, errors='replace')
        if r.returncode: raise SystemExit('compile failed %s\n%s' % (o, r.stderr[-1500:]))
        os.rename(cp + '.tmp.o', cp)
    return o, cp
with cf.ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(one, comp))
exe = os.path.join(out, b.split('.')[1] + '.' + a.label)
lt = [res.get(x, x) for x in link]; lt[lt.index('-o') + 1] = exe
json.dump(lt, open(out + '/link.json', 'w'))
r = subprocess.run(['nice', '-n', '15'] + lt, cwd=farm, capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stderr[-2000:])
print(exe)
