#!/usr/bin/env python3
"""rvs_wmstudy: warm-up / measurement-length trade-off for a matched A/B pair, from runs already simulated.

usage: rvs_wmstudy.py JOB_A.json JOB_B.json [--tag T] [--shift 0,100000,300000,...] [--truth R]

Each matched window was simulated as W warm-up + M measured instructions. Re-measuring the same runs over
[W - d, W + M) (B, the reference binary) and [W - d*rho, W + M) (A; rho = local A/B instruction ratio) trades
warm-up (W - d) for measurement length (M + d) at zero extra simulation cost. For every shift d it reports
the progress-weighted A/B cycles ratio, the paired-residual 95% half-width and the cold-start CPI bias proxy
(mean CPI over [W-d, W+M) relative to d = 0). Labels: [verilator-megaboom-rtl-sampled]. No SPEC material."""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvsample as R


def series(j, tag, sid):
    rd = os.path.join(j['work'], 'rtl' + (('-' + tag) if tag else ''))
    r = L.parse_rtl_log(os.path.join(rd, 's%03d.log' % sid))
    return r['series'] if r['end'] else None


def study(ja, jb, tag, shifts):
    pa = {s['id']: s for s in json.load(open(os.path.join(ja['work'], 'plan.json')))['samples']}
    pb = {s['id']: s for s in json.load(open(os.path.join(jb['work'], 'plan.json')))['samples']}
    Ma = json.load(open(os.path.join(ja['work'], 'plan.json')))['M']
    Mb = json.load(open(os.path.join(jb['work'], 'plan.json')))['M']
    sa = {i: series(ja, tag, i) for i in pa}; sb = {i: series(jb, tag, i) for i in pb}
    ids = sorted(i for i in pa if i in pb and sa[i] and sb[i] and pa[i].get('warm') and pb[i].get('warm'))
    out = []
    for d in shifts:
        A = []; B = []; cpa = []; cpb = []
        for i in ids:
            rho = pa[i].get('rho', 1.0)
            wa, wb = pa[i]['warm'], pb[i]['warm']
            da = int(d * rho)
            if da > wa or d > wb:
                continue
            ca = L.window_cycles(sa[i], wa - da, wa + Ma); cb = L.window_cycles(sb[i], wb - d, wb + Mb)
            if ca is None or cb is None:
                continue
            la, lb = Ma + da, Mb + d
            A.append(ca / la * rho); B.append(cb / lb)   # cycles per reference instruction
            cpa.append(ca / la); cpb.append(cb / lb)
        K = len(A)
        if K < 3:
            continue
        r = sum(A) / sum(B)
        dd = [A[k] - r * B[k] for k in range(K)]; md = sum(dd) / K
        se = (sum((x - md) ** 2 for x in dd) / (K - 1) / K) ** 0.5 / (sum(B) / K)
        _, lo, hi = L.paired_ratio(A, B)
        out.append(dict(shift=d, K=K, ratio=r, hw95=L.tq(K - 1) * se, boot=[lo, hi],
                        cpi_a=sum(cpa) / K, cpi_b=sum(cpb) / K, warm_b=min(pb[i]['warm'] for i in ids) - d, meas_b=Mb + d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ja'); ap.add_argument('jb'); ap.add_argument('--tag', default='')
    ap.add_argument('--shift', default='0,50000,100000,200000,400000,600000,800000')
    ap.add_argument('--truth', type=float)
    ap.add_argument('--json')
    a = ap.parse_args()
    ja, jb = R.load_job(a.ja), R.load_job(a.jb)
    res = study(ja, jb, a.tag, [int(x) for x in a.shift.split(',')])
    base = {}
    for r in res:
        if not base:
            base = r
        print('warm %8d meas %8d  K=%2d  A/B %.4f +-%.4f  boot [%.4f, %.4f]  CPI A %.4f (%+.1f%%) B %.4f (%+.1f%%)%s  %s' % (
            r['warm_b'], r['meas_b'], r['K'], r['ratio'], r['hw95'], r['boot'][0], r['boot'][1],
            r['cpi_a'], 100 * (r['cpi_a'] / base['cpi_a'] - 1), r['cpi_b'], 100 * (r['cpi_b'] / base['cpi_b'] - 1),
            ('  err vs truth %+.2f%%' % (100 * (r['ratio'] / a.truth - 1))) if a.truth else '', R.LABEL))
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
