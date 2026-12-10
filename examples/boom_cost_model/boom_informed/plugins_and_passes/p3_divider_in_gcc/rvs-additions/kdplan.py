#!/usr/bin/env python3
"""kdplan.py JOB_A JOB_B --n K --unit U --warm W --maxlen L --seed S
Matched work units restricted to one program phase: units of U consecutive marker hits whose length is <= L
instructions in BOTH binaries (nab: consecutive root kd-tree searches, i.e. the nblist search phase). Units are
chosen systematically over the eligible unit list. Writes plan.json (method 'units') for both jobs, so
rvsample.py ckpt/build/run/paircompare work unchanged. (p3-divider-in-gcc addition; no SPEC material.)"""
import argparse, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rvsample as R
ap = argparse.ArgumentParser()
ap.add_argument('ja'); ap.add_argument('jb')
ap.add_argument('--n', type=int, default=10); ap.add_argument('--unit', type=int, default=1)
ap.add_argument('--warm', type=int, default=400000); ap.add_argument('--maxlen', type=int, default=300000)
ap.add_argument('--seed', type=int, default=11); ap.add_argument('--tick', type=int, default=20000)
a = ap.parse_args()
ja, jb = R.load_job(a.ja), R.load_job(a.jb)
pa, pb = R.read_markers(ja), R.read_markers(jb)
assert len(pa) == len(pb) and all(x[0] == y[0] for x, y in zip(pa, pb))
el = [i for i in range(len(pa) - a.unit)
      if pa[i + a.unit][1] - pa[i][1] <= a.maxlen and pb[i + a.unit][1] - pb[i][1] <= a.maxlen and pa[i][1] > a.warm]
rng = random.Random(a.seed)
ch = []
for k in range(a.n):
    lo, hi = len(el) * k // a.n, len(el) * (k + 1) // a.n
    ch.append(el[lo + rng.randrange(hi - lo)])
print('eligible units %d of %d (unit=%d hits, maxlen %d)' % (len(el), len(pa) - a.unit, a.unit, a.maxlen))
for j, p in ((ja, pa), (jb, pb)):
    prof = json.load(open(os.path.join(j['work'], 'profile.json')))
    S = [dict(id=n, unit=p[i][0], start=p[i][1], len=p[i + a.unit][1] - p[i][1], ckpt_req=p[i][1] - a.warm,
              stratum=n, weight=1.0 / a.n) for n, i in enumerate(ch)]
    plan = dict(method='units', N=prof['icount'], W=a.warm, M=0, K=len(S), seed=a.seed, samples=S, tick=a.tick,
                mevery=1, unit=a.unit, units_total=len(pa) - 1, eligible=len(el))
    json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
    print(j['name'], [(s['unit'], s['len']) for s in S])
