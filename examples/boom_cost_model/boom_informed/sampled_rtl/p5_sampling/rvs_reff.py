#!/usr/bin/env python3
"""rvs_reff: random-effects calibration of the sampled-RTL ratio estimator against F2.

Model on log errors e = ln(tool) - ln(F2):  e_bv = mu + b_b + eps_bv, b_b ~ N(0, tau^2) (benchmark), eps ~ N(0, s^2).
The tool rows of one benchmark share the stock reference windows and code, so they are not independent; the
prediction interval for a NEW benchmark/variant is mu +- t_{B-1} sqrt(tau^2 + s^2 + se(mu)^2), with mu the mean of
benchmark means (each benchmark weighted once). Validation: leave-one-BENCHMARK-out coverage.

usage: rvs_reff.py ROWS.json [--json out]     ROWS.json: [{bench, var, ref, tool, f2, set}, ...]
Contains no SPEC material."""
import argparse, json, math, sys
from collections import defaultdict

T975 = {1: 12.71, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 20: 2.086, 30: 2.042}


def t975(df):
    if df in T975:
        return T975[df]
    k = max(x for x in T975 if x <= df)
    return T975[k]


def fit(rows):
    g = defaultdict(list)
    for r in rows:
        g[r['bench']].append(math.log(r['tool']) - math.log(r['f2']))
    B = len(g); n = sum(len(v) for v in g.values())
    means = {b: sum(v) / len(v) for b, v in g.items()}
    mu = sum(means.values()) / B
    # within-benchmark variance (pooled)
    ssw = sum((x - means[b]) ** 2 for b, v in g.items() for x in v); dfw = n - B
    s2 = ssw / dfw if dfw > 0 else 0.0
    # between: var of benchmark means minus the within part each mean carries
    vm = sum((m - mu) ** 2 for m in means.values()) / (B - 1) if B > 1 else 0.0
    hm = sum(1.0 / len(v) for v in g.values()) / B
    tau2 = max(0.0, vm - s2 * hm)
    se2 = vm / B
    half = t975(B - 1) * math.sqrt(tau2 + s2 + se2)
    return dict(B=B, n=n, mu=mu, tau=math.sqrt(tau2), s=math.sqrt(s2), sd_bench_means=math.sqrt(vm),
                pi=[math.exp(mu - half), math.exp(mu + half)], rms=math.sqrt(sum(x * x for v in g.values() for x in v) / n))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('rows'); ap.add_argument('--json')
    ap.add_argument('--sets', default='', help='comma list of row sets to include (default all)')
    a = ap.parse_args()
    rows = json.load(open(a.rows))
    if a.sets:
        keep = set(a.sets.split(',')); rows = [r for r in rows if r.get('set') in keep]
    f = fit(rows)
    cov = 0; tot = 0; per = []
    for b in sorted(set(r['bench'] for r in rows)):
        fb = fit([r for r in rows if r['bench'] != b])
        for r in rows:
            if r['bench'] == b:
                q = r['tool'] / r['f2']; inside = fb['pi'][0] <= q <= fb['pi'][1]
                cov += inside; tot += 1
                if not inside:
                    per.append('%s %s/%s %.4f' % (b, r['var'], r['ref'], q))
    sign = [r for r in rows if (r['tool'] - 1) * (r['f2'] - 1) <= 0]
    small = [r for r in rows if abs(r['f2'] - 1) < 0.015]
    out = dict(fit=f, loo_bench_coverage='%d/%d' % (cov, tot), loo_misses=per,
               sign_wrong=['%s %s/%s tool %.4f f2 %.4f' % (r['bench'], r['var'], r['ref'], r['tool'], r['f2']) for r in sign],
               n_small_effect=len(small),
               small_effect_rows=['%s %s/%s tool %.4f f2 %.4f' % (r['bench'], r['var'], r['ref'], r['tool'], r['f2']) for r in small])
    print('rows n=%d benchmarks B=%d  mean err %+.2f%%  tau(bench) %.2f%%  s(within) %.2f%%  rms %.2f%%' % (
        f['n'], f['B'], 100 * f['mu'], 100 * f['tau'], 100 * f['s'], 100 * f['rms']))
    print('95%% PI tool/F2 for a new benchmark/variant: [%.4f, %.4f]  (%+.2f%%, %+.2f%%)' % (
        f['pi'][0], f['pi'][1], 100 * (f['pi'][0] - 1), 100 * (f['pi'][1] - 1)))
    print('leave-one-benchmark-out coverage %s %s' % (out['loo_bench_coverage'], per))
    print('sign wrong: %s' % out['sign_wrong'])
    print('rows with |F2-1| < 1.5%%: %d %s' % (len(small), out['small_effect_rows']))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
