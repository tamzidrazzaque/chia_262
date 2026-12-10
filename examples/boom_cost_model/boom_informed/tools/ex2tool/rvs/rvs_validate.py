#!/usr/bin/env python3
"""rvs_validate: compare sampled RTL estimates against a full RTL run of the same binary.

Inputs: a job (with plan.json and rtl/ results from `rvsample.py run`) and the RTL log of a full run restored at
instruction 0 (same binary).  Reports
  * truth: total user cycles of the full run, and its CPI over every planned window (warm, in-context),
  * the sampled estimate and its CI, the error vs truth,
  * warm-up bias curve: CPI of the cold-restored run vs the full run over the same instructions, for windows
    starting x instructions after the checkpoint (x = 0, W/8, ..., W),
  * offline sampling-error study: repeated systematic samples drawn from the full-run series (no warm-up bias)
    for several K and M, giving the empirical sampling error distribution.
Contains no SPEC material."""
import argparse, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job'); ap.add_argument('full_log')
    ap.add_argument('--full-icount0', type=int, default=0, help='icount of the full-run checkpoint')
    ap.add_argument('--tag', default='')
    ap.add_argument('--trials', type=int, default=2000)
    a = ap.parse_args()
    j = json.load(open(a.job))
    work = os.path.join(os.path.dirname(os.path.abspath(a.job)), j['name'])
    plan = json.load(open(os.path.join(work, 'plan.json')))
    full = L.parse_rtl_log(a.full_log)
    assert full['end'] and full['end']['reason'] == 'exit', 'full run did not exit cleanly'
    fs = full['series']
    T = int(full['end']['ucyc']); Nf = int(full['end']['uins'])
    out = dict(truth_cycles=T, truth_insns=Nf, truth_cpi=T / Nf)
    rd = os.path.join(work, 'rtl' + (('-' + a.tag) if a.tag else ''))
    M = plan['M']; W = plan['W']
    rows = []
    fr = [k / 8 for k in range(9)]
    bias = {f: [] for f in fr}
    for s in plan['samples']:
        r = L.parse_rtl_log(os.path.join(rd, 's%03d.log' % s['id']))
        if not r['end'] or 'warm' not in s:
            continue
        base = s['ckpt'] - a.full_icount0
        w = s['warm']
        cold = L.window_cycles(r['series'], w, w + M)
        warm = L.window_cycles(fs, base + w, base + w + M)
        rows.append(dict(id=s['id'], start=s['start'], cold_cpi=cold / M, warm_cpi=warm / M))
        for f in fr:
            x = int(f * w)
            c = L.window_cycles(r['series'], x, x + M); t = L.window_cycles(fs, base + x, base + x + M)
            if c and t:
                bias[f].append(c / t - 1)
    out['windows'] = rows
    cold = [r['cold_cpi'] for r in rows]; warm = [r['warm_cpi'] for r in rows]
    est = sum(cold) / len(cold); est_w = sum(warm) / len(warm)
    se = L.systematic_se(cold)
    out.update(K=len(rows), W=W, M=M, est_cpi=est, est_cpi_hw95=L.tq(len(cold) - 1) * se, est_cycles=est * Nf,
               err_vs_truth=est * Nf / T - 1, warm_windows_est_err=est_w * Nf / T - 1)
    out['warmup_bias_mean'] = {('%.3f' % f): (sum(v) / len(v) if v else None) for f, v in bias.items()}
    out['warmup_bias_maxabs'] = {('%.3f' % f): (max(abs(x) for x in v) if v else None) for f, v in bias.items()}
    # offline sampling study on the full series
    rng = random.Random(3)
    study = {}
    for Ms in (20000, 50000, 100000):
        for K in (5, 10, 20, 40):
            errs = []; cover = 0
            for t in range(a.trials):
                xs = []
                span = Nf - Ms
                for k in range(K):
                    s0 = int(span * (k + rng.random()) / K)
                    xs.append(L.window_cycles(fs, s0, s0 + Ms) / Ms)
                m = sum(xs) / K
                hw = L.tq(K - 1) * L.systematic_se(xs)
                e = m * Nf / T - 1
                errs.append(e)
                if abs(m * Nf - T) <= hw * Nf:
                    cover += 1
            errs.sort()
            study['M%d_K%d' % (Ms, K)] = dict(rms=math.sqrt(sum(e * e for e in errs) / len(errs)),
                                             p95abs=sorted(abs(e) for e in errs)[int(0.95 * len(errs))],
                                             ci_coverage=cover / a.trials)
    out['offline_sampling'] = study
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
