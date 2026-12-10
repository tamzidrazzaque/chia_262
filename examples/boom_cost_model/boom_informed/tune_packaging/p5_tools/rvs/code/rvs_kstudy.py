#!/usr/bin/env python3
"""rvs_kstudy: stability of a sampled A/B cycles ratio versus the number of matched windows K.

usage: rvs_kstudy.py JOB_A.json JOB_B.json --truth R [--groups 'g=RX;...' --fp FA,FB] [--from 200000]
                     [--seg 100000] [--ks 4,8,12] [--trials 400]

Draws random subsets of K of the simulated matched windows (without replacement) and reports, for each K, the
mean, rms error and 95% spread of (a) the progress-weighted matched ratio over [FROM, W+M) and (b) with
--groups, the rvs_fstrat function-group regression estimate (spike counts reused from fstrat_cache.json).
Labels: [verilator-megaboom-rtl-sampled]; the truth must come from an independent full measurement.
Contains no SPEC material."""
import argparse, collections, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvsample as R
import rvs_fstrat as F
import rvs_funcprof


def matched_vals(ja, jb, lo):
    pla = json.load(open(os.path.join(ja['work'], 'plan.json'))); plb = json.load(open(os.path.join(jb['work'], 'plan.json')))
    pa = {s['id']: s for s in pla['samples']}; pb = {s['id']: s for s in plb['samples']}
    out = {}
    for i in pa:
        if i not in pb or not pa[i].get('warm') or not pb[i].get('warm'):
            continue
        ra = L.parse_rtl_log(os.path.join(ja['work'], 'rtl', 's%03d.log' % i))
        rb = L.parse_rtl_log(os.path.join(jb['work'], 'rtl', 's%03d.log' % i))
        if not ra['end'] or not rb['end']:
            continue
        rho = pa[i].get('rho', 1.0) / pb[i].get('rho', 1.0)
        ea = pa[i]['warm'] + pa[i].get('len', pla['M']); eb = pb[i]['warm'] + pb[i].get('len', plb['M'])
        ca = L.window_cycles(ra['series'], lo, ea); cb = L.window_cycles(rb['series'], lo, eb)
        if ca is None or cb is None:
            continue
        out[i] = (ca / (ea - lo) * rho, cb / (eb - lo))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ja'); ap.add_argument('jb'); ap.add_argument('--truth', type=float, required=True)
    ap.add_argument('--groups'); ap.add_argument('--fp')
    ap.add_argument('--from', dest='lo', type=int, default=200000); ap.add_argument('--seg', type=int, default=100000)
    ap.add_argument('--ks', default='4,8,12'); ap.add_argument('--trials', type=int, default=400)
    ap.add_argument('--json')
    a = ap.parse_args()
    ja, jb = R.load_job(a.ja), R.load_job(a.jb)
    mv = matched_vals(ja, jb, a.lo)
    fs = None
    if a.groups:
        groups = [(kv.split('=', 1)[0], re.compile(kv.split('=', 1)[1])) for kv in a.groups.split(';') if kv]
        gn = [g for g, _ in groups] + ['other']
        fs = []
        for j, fpj in zip((ja, jb), a.fp.split(',')):
            _, cnt = rvs_funcprof.funcprof(fpj)
            Ng = collections.Counter()
            for f, n in cnt.items():
                Ng[F.group_of(f, groups)] += n
            X, y, wid = F.design(F.window_data(j, a.lo, a.seg), groups, gn)
            fs.append((np.array([Ng[g] for g in gn], float), X, y, wid))
    ids = sorted(mv)
    if fs:
        ids = [i for i in ids if i in set(fs[0][3].tolist()) and i in set(fs[1][3].tolist())]
    rng = np.random.default_rng(7)
    res = []
    for K in [int(x) for x in a.ks.split(',')]:
        if K > len(ids):
            continue
        m_est = []; f_est = []
        for _ in range(a.trials):
            sub = rng.choice(ids, K, replace=False)
            A = sum(mv[i][0] for i in sub); B = sum(mv[i][1] for i in sub)
            m_est.append(A / B)
            if fs:
                c = []
                for N, X, y, wid in fs:
                    b, _, _ = F.wfit(X, y, np.isin(wid, sub).astype(float))
                    c.append(N @ b)
                f_est.append(c[0] / c[1])
        row = dict(K=K, n_windows=len(ids))
        for nm, e in (('matched', m_est), ('fstrat', f_est)):
            if not e:
                continue
            e = np.array(e); err = e / a.truth - 1
            row[nm] = dict(mean=float(e.mean()), rms_err=float(np.sqrt((err ** 2).mean())), bias=float(err.mean()),
                           p2_5=float(np.percentile(e, 2.5)), p97_5=float(np.percentile(e, 97.5)))
            print('K=%2d/%d %-8s mean %.4f  bias %+.2f%%  rms err %.2f%%  95%% of estimates in [%.4f, %.4f]  %s' % (
                K, len(ids), nm, e.mean(), 100 * err.mean(), 100 * row[nm]['rms_err'], row[nm]['p2_5'], row[nm]['p97_5'], R.LABEL))
        res.append(row)
    print('note: subsets of a finite pool (without replacement) understate the spread as K approaches the pool size')
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
