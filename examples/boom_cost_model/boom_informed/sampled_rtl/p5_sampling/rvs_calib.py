#!/usr/bin/env python3
"""rvs_calib: calibrate the sampled-RTL estimator against FPGA ground truth.

usage: rvs_calib.py --f2 fpga_results.tsv --entry BENCH:VAR:REF:POOL.json[:from] ... [--json out.json]
F2 TSV columns: job bench size label rc real_s user_s sys_s cycles instret ipc spec_verify (labels p4<VAR>).
POOL.json from `rvs_group.py pool --json` (ratio VAR/REF; for VAR/REF other than X/stock the pool file must
contain both X/stock entries: the ratio is formed from them).
For each entry: tool ratio, F2 ratio (cycles), error e = ln(tool/F2), whether the basic CI covers F2, and the
absolute per-binary error of predicted total cycles (N x sampled CPI) vs F2 cycles.
Summary: mean/sd of e, t-based 95% prediction interval for a new benchmark (mean +- t sd sqrt(1+1/n)).
Contains no SPEC material."""
import argparse, json, math, re, sys

T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131}


def f2_table(p, size='train'):
    t = {}
    for ln in open(p):
        if ln.startswith('#') or ln.startswith('job'):
            continue
        f = ln.rstrip('\n').split('\t')
        if len(f) < 12 or f[4] != '0' or f[11] != 'PASS' or f[2] != size:
            continue
        # first PASS row per (bench, label) wins (later rows of the same binary are platform-drift controls)
        t.setdefault((f[1].split('.')[1].replace('_r', ''), re.sub('^p[45]_?|^p(?=[A-Z])', '', f[3])), int(f[8]))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--f2', required=True); ap.add_argument('--entry', action='append', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    f2 = f2_table(a.f2)
    rows = []
    for e in a.entry:
        parts = e.split(':')
        bench, var, ref, pj = parts[:4]
        lo = int(parts[4]) if len(parts) > 4 else 200000
        P = {r['variant']: r for r in json.load(open(pj))['results'] if r['from_'] == lo}
        if (bench, var) not in f2 or (bench, ref) not in f2 or var not in P:
            print('skip %s (missing F2 or pool)' % e); continue
        truth = f2[(bench, var)] / f2[(bench, ref)]
        r = P[var]
        if ref == 'stock':
            tool, lo_, hi_ = r['ratio'], r['basic'][0], r['basic'][1]
        else:
            q = P[ref]
            tool = r['ratio'] / q['ratio']
            # conservative interval: combine relative half-widths in quadrature (paired resampling not available here)
            hw = math.hypot((r['basic'][1] - r['basic'][0]) / 2 / r['ratio'], (q['basic'][1] - q['basic'][0]) / 2 / q['ratio'])
            lo_, hi_ = tool * (1 - hw), tool * (1 + hw)
        err = math.log(tool / truth)
        abs_v = r['cpi_var'] * sum(i['Nv'] for i in r['inv']) / f2[(bench, var)]
        abs_r = r['cpi_ref'] * sum(i['Nr'] for i in r['inv']) / f2[(bench, 'stock')]
        rows.append(dict(bench=bench, var=var, ref=ref, tool=tool, ci=[lo_, hi_], f2=truth, err=err,
                         covered=lo_ <= truth <= hi_, abs_cycles_var=abs_v, abs_cycles_ref=abs_r, pool=pj, frm=lo))
        print('%-10s %s/%s tool %.4f [%.4f, %.4f]  F2 %.4f  err %+.2f%%  %s  | predicted cycles / F2: %s %.3f, stock %.3f' % (
            bench, var, ref, tool, lo_, hi_, truth, 100 * err, 'covered' if lo_ <= truth <= hi_ else 'MISSED',
            var, abs_v, abs_r))
    es = [r['err'] for r in rows]
    n = len(es)
    if n >= 2:
        m = sum(es) / n; sd = (sum((x - m) ** 2 for x in es) / (n - 1)) ** 0.5
        t = T975.get(n - 1, 2.0)
        pi = [m - t * sd * (1 + 1 / n) ** 0.5, m + t * sd * (1 + 1 / n) ** 0.5]
        rms = (sum(x * x for x in es) / n) ** 0.5
        cov = sum(r['covered'] for r in rows)
        print('n=%d  mean err %+.2f%%  sd %.2f%%  rms %.2f%%  max |err| %.2f%%  bootstrap-CI coverage %d/%d' % (
            n, 100 * m, 100 * sd, 100 * rms, 100 * max(abs(x) for x in es), cov, n))
        print('calibrated 95%% prediction interval for a new benchmark: tool/F2 in [%.4f, %.4f]  (exp of [%+.2f%%, %+.2f%%])' % (
            math.exp(pi[0]), math.exp(pi[1]), 100 * pi[0], 100 * pi[1]))
        summ = dict(n=n, mean=m, sd=sd, rms=rms, pi95=pi, coverage=[cov, n])
    else:
        summ = {}
    if a.json:
        json.dump(dict(rows=rows, summary=summ), open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
