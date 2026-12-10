#!/usr/bin/env python3
"""pcmp.py REFJOB.json[:rtl|rtl-hpm] JOB.json[:rtl|rtl-hpm] [--from 200000] [--ids 1,2] [--boot 2000]
Paired comparison of matched sampled windows (job matched to REF by rvsample matchto).
  pooled  = (N_job/N_ref) x (sum cycles_job / sum cycles_ref) over the common windows' [from, warm+M) regions
            (equal measured instruction counts) -- the primary whole-program estimator of p3-rtl-spec-sampling.
  matched = sum(CPI_job*rho_job) / sum(CPI_ref*rho_ref): cycles per unit of reference work at the matched points
            (rho = local marker-interval length ratio) -- the phase-local (e.g. logic-window) estimator.
  basic (reflected) bootstrap 95% CIs over windows; per-window ratios; HPM events per unit work if rtl-hpm logs.
Labels: [verilator-megaboom-rtl-sampled]; N from profile.json [qemu-icount]. Contains no SPEC material."""
import sys, os, json, argparse, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rvs'))
import rvs_lib as L
EV = ['br_mispred', 'cfi_tgt', 'dtlb', 'flush', 'icache', 'dcache']
def load(spec):
    p, _, sub = spec.partition(':'); j = json.load(open(p))
    w = j.get('work') or os.path.join(os.path.dirname(os.path.abspath(p)), j['name'])
    if not sub: sub = 'rtl-hpm' if os.path.isdir(os.path.join(w, 'rtl-hpm')) and os.listdir(os.path.join(w, 'rtl-hpm')) else 'rtl'
    plan = json.load(open(os.path.join(w, 'plan.json')))
    N = plan.get('N') or json.load(open(os.path.join(w, 'profile.json')))['icount']
    return j['name'], w, sub, plan, N
def interp(xs, ys, x):
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), list(zip(xs, ys))[1:]):
        if x1 >= x and x1 > x0: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
def wins(w, sub, plan, lo):
    out = {}
    for s in plan['samples']:
        f = os.path.join(w, sub, 's%03d.log' % s['id'])
        if not os.path.exists(f): continue
        r = L.parse_rtl_log(f)
        if not r['end']: continue
        hi = s['warm'] + s.get('len', plan['M']); c = L.window_cycles(r['series'], lo, hi)
        if c is None: continue
        ev = None
        if r.get('hpm'):
            ins = [0] + [t[1] for t in r['series'][:len(r['hpm'])]]; ev = []
            for e in range(6):
                v = [0] + [h[e] for h in r['hpm']]; a, b = interp(ins, v, lo), interp(ins, v, hi)
                ev.append((b - a) if a is not None and b is not None else float('nan'))
        out[s['id']] = dict(c=c, n=hi - lo, rho=s.get('rho', 1.0), ev=ev)
    return out
ap = argparse.ArgumentParser(); ap.add_argument('ref'); ap.add_argument('job'); ap.add_argument('--from', dest='lo', type=int, default=200000)
ap.add_argument('--ids', default=''); ap.add_argument('--boot', type=int, default=2000); ap.add_argument('--json'); ap.add_argument('--ref-rho1', action='store_true', help='reference is the stock binary of its own plan: rho_ref = 1')
a = ap.parse_args()
nr, wr, sr, pr, Nr = load(a.ref); nj, wj, sj, pj, Nj = load(a.job)
R, J = wins(wr, sr, pr, a.lo), wins(wj, sj, pj, a.lo)
ids = sorted(set(R) & set(J))
if a.ids: ids = [i for i in ids if i in set(int(x) for x in a.ids.split(','))]
K = len(ids)
if K == 0: print('no common windows'); sys.exit()
cr = np.array([R[i]['c'] for i in ids]); cj = np.array([J[i]['c'] for i in ids])
nr_ = np.array([R[i]['n'] for i in ids]); nj_ = np.array([J[i]['n'] for i in ids])
rr = np.array([1.0 if a.ref_rho1 else R[i]['rho'] for i in ids]); rj = np.array([J[i]['rho'] for i in ids])
def est(ix):
    pooled = (Nj / Nr) * (cj[ix].sum() / nj_[ix].sum()) / (cr[ix].sum() / nr_[ix].sum())
    matched = (cj[ix] / nj_[ix] * rj[ix]).sum() / (cr[ix] / nr_[ix] * rr[ix]).sum()
    return pooled, matched
p0, m0 = est(np.arange(K)); rng = np.random.default_rng(1)
bs = np.array([est(rng.integers(0, K, K)) for _ in range(a.boot)])
q = np.percentile(bs, [2.5, 97.5], axis=0)
print('%s / %s  K=%d  [%s vs %s]  N ratio %.5f  [verilator-megaboom-rtl-sampled]' % (nj, nr, K, sj, sr, Nj / Nr))
print('  pooled  %.4f  basic95 [%.4f, %.4f]' % (p0, 2 * p0 - q[1][0], 2 * p0 - q[0][0]))
print('  matched %.4f  basic95 [%.4f, %.4f]' % (m0, 2 * m0 - q[1][1], 2 * m0 - q[0][1]))
for k, i in enumerate(ids):
    line = '   s%03d CPI %.3f -> %.3f  rho %.3f -> %.3f  ratio(work) %.3f' % (i, cr[k] / nr_[k], cj[k] / nj_[k], rr[k], rj[k], (cj[k] / nj_[k] * rj[k]) / (cr[k] / nr_[k] * rr[k]))
    for nm, W in (('ref', R), ('job', J)):
        ev = W[i]['ev']
        if ev: line += '  %s misp/ki %.2f I$/ki %.2f' % (nm, 1000 * ev[0] / W[i]['n'], 1000 * ev[4] / W[i]['n'])
    print(line)
if a.json: json.dump(dict(ref=nr, job=nj, K=K, ids=ids, pooled=p0, matched=m0, ci_pooled=[2 * p0 - q[1][0], 2 * p0 - q[0][0]],
                        ci_matched=[2 * m0 - q[1][1], 2 * m0 - q[0][1]]), open(a.json, 'w'), indent=1)
