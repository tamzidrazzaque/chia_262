#!/usr/bin/env python3
"""rvs_sens: estimator comparison and sensitivity table for a matched A/B pair of sampled jobs.

usage: rvs_sens.py JOB_A.json JOB_B.json --fp FP_A.json,FP_B.json --groups 'g1=RX;g2=RX' [--groups2 ...]
                   [--from 200000,300000,500000,800000] [--merge 1,2] [--boot 1000] [--json out.json]

For every (from, merge, grouping) cut of the already simulated windows (no new simulation; spike segment
counts come from fstrat_cache.json, merged `merge` at a time) it prints
  pooled  : (N_A / N_B) x (pooled sampled CPI_A / pooled sampled CPI_B); N = exact whole-run instruction count
            [qemu-icount], CPI over all measured segments of the common windows. The simplest estimator.
  fstrat  : function-group regression (rvs_fstrat.wfit): sum_g N_g CPI_g.
  for both: leave-one-window-out range and a paired bootstrap 95% CI (percentile and basic/reflected).
Labels: ratios [verilator-megaboom-rtl-sampled] (instruction counts [qemu-icount]). Contains no SPEC material."""
import argparse, collections, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvs_funcprof
import rvs_fstrat as F
import rvsample as R


def rows_for(j, lo_keep, merge):
    """[(sid, [(cycles, {func: n})...])] from the cached 100k-segment spike counts (any cached lo <= lo_keep)"""
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    cache = json.load(open(os.path.join(j['work'], 'fstrat_cache.json')))
    out = []
    for s in plan['samples']:
        r = L.parse_rtl_log(os.path.join(j['work'], 'rtl', 's%03d.log' % s['id']))
        if not r['end'] or not s.get('warm'):
            continue
        hi = s['warm'] + s.get('len', plan['M'])
        ks = [k for k in cache if k.startswith('%d:' % s['id']) and int(k.split(':')[2]) == hi
              and int(k.split(':')[1]) <= lo_keep]
        if not ks:
            continue
        k = sorted(ks, key=lambda k: (int(k.split(':')[3]), -int(k.split(':')[1])))[0]
        a = int(k.split(':')[1]); rows = []
        for fc in cache[k]:
            n = sum(fc.values()); c = L.window_cycles(r['series'], a, a + n)
            if a >= lo_keep and c is not None:
                rows.append((c, fc))
            a += n
        if merge > 1:
            mr = []
            for i in range(0, len(rows), merge):
                ch = rows[i:i + merge]; fc = collections.Counter()
                for _, f in ch:
                    fc.update(f)
                mr.append((sum(c for c, _ in ch), dict(fc)))
            rows = mr
        out.append((s['id'], rows))
    return out


def prep(j, fpj, groups, gnames, lo, merge):
    _, cnt = rvs_funcprof.funcprof(fpj)
    Ng = collections.Counter()
    for f, n in cnt.items():
        Ng[F.group_of(f, groups)] += n
    N = np.array([Ng[g] for g in gnames], float)
    X, y, wid = F.design(rows_for(j, lo, merge), groups, gnames)
    return N, X, y, wid


def estimates(res, ids):
    mult = collections.Counter(ids)
    pooled = []; fst = []
    for N, X, y, wid in res:
        w = np.array([mult.get(x, 0) for x in wid], float)
        pooled.append(N.sum() * (y * w).sum() / (X.sum(1) * w).sum())
        b, _, _ = F.wfit(X, y, w)
        fst.append(float(N @ b))
    return pooled[0] / pooled[1], fst[0] / fst[1]


def analyse(ja, jb, fpa, fpb, groups, lo, merge, boot, seed=1):
    gnames = [g for g, _ in groups] + ['other']
    res = [prep(ja, fpa, groups, gnames, lo, merge), prep(jb, fpb, groups, gnames, lo, merge)]
    common = sorted(set(res[0][3].tolist()) & set(res[1][3].tolist()))
    p, f = estimates(res, common)
    loo = np.array([estimates(res, [c for c in common if c != x]) for x in common])
    rng = np.random.default_rng(seed)
    bs = np.array([estimates(res, rng.choice(common, len(common), replace=True).tolist()) for _ in range(boot)])
    out = dict(K=len(common), nseg=int(np.isin(res[0][3], common).sum()))
    for k, (name, v) in enumerate((('pooled', p), ('fstrat', f))):
        q = np.percentile(bs[:, k], [2.5, 97.5])
        out[name] = dict(r=v, loo=[float(loo[:, k].min()), float(loo[:, k].max())],
                         pct=[float(q[0]), float(q[1])], basic=[float(2 * v - q[1]), float(2 * v - q[0])])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs', nargs=2); ap.add_argument('--fp', required=True)
    ap.add_argument('--groups', action='append', required=True, help="'g1=RX;g2=RX' (repeat for variants; '' = none)")
    ap.add_argument('--from', dest='lo', default='200000,300000,500000,800000')
    ap.add_argument('--merge', default='1,2'); ap.add_argument('--boot', type=int, default=1000)
    ap.add_argument('--truth', type=float); ap.add_argument('--json')
    a = ap.parse_args()
    ja, jb = [R.load_job(p) for p in a.jobs]
    fpa, fpb = a.fp.split(',')
    tab = []
    for gs in a.groups:
        groups = [(kv.split('=', 1)[0], re.compile(kv.split('=', 1)[1])) for kv in gs.split(';') if kv]
        for lo in [int(x) for x in a.lo.split(',')]:
            for m in [int(x) for x in a.merge.split(',')]:
                o = analyse(ja, jb, fpa, fpb, groups, lo, m, a.boot)
                o.update(groups=gs, lo=lo, merge=m); tab.append(o)
                tr = ('  truth %.4f' % a.truth) if a.truth else ''
                print('groups=%-40s from=%7d seg=%6d K=%2d | pooled %.4f loo[%.4f,%.4f] pct[%.4f,%.4f] basic[%.4f,%.4f]'
                      ' | fstrat %.4f loo[%.4f,%.4f] pct[%.4f,%.4f] basic[%.4f,%.4f]%s' % (
                          (gs or '(none)')[:40], lo, 100000 * m, o['K'], o['pooled']['r'], *o['pooled']['loo'],
                          *o['pooled']['pct'], *o['pooled']['basic'], o['fstrat']['r'], *o['fstrat']['loo'],
                          *o['fstrat']['pct'], *o['fstrat']['basic'], tr), flush=True)
    if a.json:
        json.dump(dict(jobs=a.jobs, truth=a.truth, label=R.LABEL, table=tab), open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
