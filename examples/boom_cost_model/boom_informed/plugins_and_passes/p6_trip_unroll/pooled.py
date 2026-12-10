#!/usr/bin/env python3
"""pooled.py JOB_A.json JOB_B.json [--from 200000] [--rtl-a rtl] [--rtl-b rtl] [--na N] [--nb N] [--boot 2000]

Pooled matched-window estimator of cycles(A)/cycles(B) for two sampled jobs (rvsample matched plans):
  ratio = (N_A / N_B) x (sum_w cyc_A[lo, end) / sum_w ins_A[lo, end)) / (same for B)
N = exact whole-run instruction counts from each job's profile.json unless --na/--nb are given. Windows are
paired by sample id; the 95% CI is the basic (reflected) bootstrap over windows. When the RTL logs carry HPM
counters (rvs_hpm stub) it also prints events per kilo-instruction of each binary and the A/B ratio of events
per unit of work (events_A/ins_A x N_A) / (events_B/ins_B x N_B) with the same bootstrap.
Per-window ratios are printed. Labels: [verilator-megaboom-rtl-sampled] ([qemu-icount] for N). No SPEC material.
"""
import argparse, json, os, random, sys
sys.path.insert(0, '/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll/work/rvs/code')
import rvs_lib as L
EV = ['br_mispred', 'cfi_tgt_mispred', 'dtlb_miss', 'flush', 'icache_miss', 'dcache_miss']


def interp(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x1 >= x and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


def windows(jf, rtl, lo):
    j = json.load(open(jf))
    work = j.get('work') or os.path.join(os.path.dirname(os.path.abspath(jf)), j['name'])
    plan = json.load(open(os.path.join(work, 'plan.json')))
    prof = json.load(open(os.path.join(work, 'profile.json')))
    out = {}
    for s in plan['samples']:
        if not s.get('warm'):
            continue
        r = L.parse_rtl_log(os.path.join(work, rtl, 's%03d.log' % s['id']))
        if not r['end'] or not r['series']:
            continue
        hi = s['warm'] + s.get('len', plan['M'])
        a, b = L.window_cycles(r['series'], lo, hi), None
        if a is None:
            continue
        ev = None
        if r['hpm'] and len(r['hpm']) >= len(r['series']) - 1:
            pts = [[(0, 0)] + [(sr[1], h[k]) for sr, h in zip(r['series'], r['hpm'])] for k in range(len(r['hpm'][0]))]
            v0 = [interp(p, lo) for p in pts]; v1 = [interp(p, hi) for p in pts]
            if None not in v0 and None not in v1:
                ev = [y - x for x, y in zip(v0, v1)]
        out[s['id']] = (a, hi - lo, ev)
    return out, prof['icount'], j['name']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ja'); ap.add_argument('jb')
    ap.add_argument('--from', dest='lo', type=int, default=200000)
    ap.add_argument('--rtl-a', default='rtl'); ap.add_argument('--rtl-b', default='rtl')
    ap.add_argument('--na', type=float); ap.add_argument('--nb', type=float)
    ap.add_argument('--boot', type=int, default=2000); ap.add_argument('--json')
    a = ap.parse_args()
    wa, na, nma = windows(a.ja, a.rtl_a, a.lo)
    wb, nb, nmb = windows(a.jb, a.rtl_b, a.lo)
    na = a.na or na; nb = a.nb or nb
    ids = sorted(set(wa) & set(wb))
    if not ids:
        sys.exit('no common finished windows')

    def est(sel):
        ca = sum(wa[i][0] for i in sel); ia = sum(wa[i][1] for i in sel)
        cb = sum(wb[i][0] for i in sel); ib = sum(wb[i][1] for i in sel)
        return (na / nb) * (ca / ia) / (cb / ib)

    def boot(f):
        rng = random.Random(7); xs = []
        for _ in range(a.boot):
            sel = [rng.choice(ids) for _ in ids]
            v = f(sel)
            if v is not None:
                xs.append(v)
        xs.sort(); p = f(ids)
        lo_, hi_ = xs[int(0.025 * len(xs))], xs[int(0.975 * len(xs)) - 1]
        return p, 2 * p - hi_, 2 * p - lo_
    p, l, h = boot(est)
    res = {'a': nma, 'b': nmb, 'n': len(ids), 'from': a.lo, 'NA': na, 'NB': nb, 'ratio': p, 'basic95': [l, h]}
    print('%s / %s  K=%d from=%d  N_A/N_B=%.5f  cycles ratio %.4f  basic95 [%.4f, %.4f]  [verilator-megaboom-rtl-sampled]'
          % (nma, nmb, len(ids), a.lo, na / nb, p, l, h))
    print('  CPI A %.4f  B %.4f' % (sum(wa[i][0] for i in ids) / sum(wa[i][1] for i in ids),
                                     sum(wb[i][0] for i in ids) / sum(wb[i][1] for i in ids)))
    print('  per-window CPI ratio:', ' '.join('s%d:%.3f' % (i, (wa[i][0] / wa[i][1]) / (wb[i][0] / wb[i][1])) for i in ids))
    hp = [i for i in ids if wa[i][2] and wb[i][2]]
    if hp:
        res['events'] = {}
        print('  HPM (K=%d)  event: PKI_A  PKI_B  per-work ratio A/B [basic95]' % len(hp))
        for k, e in enumerate(EV):
            pa = 1000 * sum(wa[i][2][k] for i in hp) / sum(wa[i][1] for i in hp)
            pb = 1000 * sum(wb[i][2][k] for i in hp) / sum(wb[i][1] for i in hp)

            def f(sel, k=k):
                ia = sum(wa[i][1] for i in sel); ib = sum(wb[i][1] for i in sel)
                eb = sum(wb[i][2][k] for i in sel)
                if eb == 0:
                    return None
                return (sum(wa[i][2][k] for i in sel) / ia * na) / (eb / ib * nb)
            ids_save = ids[:]
            ids[:] = hp
            try:
                q = boot(f) if pb > 0 else (None, None, None)
            finally:
                ids[:] = ids_save
            res['events'][e] = {'pki_a': pa, 'pki_b': pb, 'work_ratio': q}
            print('    %-16s %8.3f %8.3f   %s' % (e, pa, pb, '%.3f [%.3f, %.3f]' % q if q[0] else '-'))
        # cycles attributable to the mispredict / I$ difference at nominal costs, per stock kilo-instruction
        print('  per-window PKI (A/B) br_mispred:', ' '.join('s%d:%.2f/%.2f' % (i, 1000 * wa[i][2][0] / wa[i][1], 1000 * wb[i][2][0] / wb[i][1]) for i in hp))
        print('  per-window PKI (A/B) icache_miss:', ' '.join('s%d:%.2f/%.2f' % (i, 1000 * wa[i][2][4] / wa[i][1], 1000 * wb[i][2][4] / wb[i][1]) for i in hp))
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
