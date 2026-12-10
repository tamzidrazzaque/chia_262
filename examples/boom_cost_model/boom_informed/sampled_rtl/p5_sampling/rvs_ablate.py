#!/usr/bin/env python3
"""rvs_ablate: which information predicts a variant/stock cycle ratio on the target? (program-only / hardware-only / both)

usage: rvs_ablate.py ROWS.json [--json out] [--margin 0.015]
ROWS.json rows: bench, var, tool (pooled sampled-RTL ratio), icount (exact instruction ratio), f2 (FPGA cycle ratio)
Estimators of ln(f2):
  null          0 (every variant equals stock)
  program-only  ln(icount): how the program's dynamic instruction count reacts; no hardware model
  static        leave-one-benchmark-out mean ln(f2) of the same variant (fixed effect per compiler setting)
  hardware-only ln(tool/icount): sampled-RTL CPI ratio with no dynamic-count information
  both          ln(tool): exact counts x sampled RTL CPI
Errors, rank/sign skill, paired benchmark-bootstrap of rms differences; then the per-benchmark selection experiment:
choose one variant (or stock) per benchmark by each estimator, score the choice with f2. Contains no SPEC material."""
import argparse, json, math, random
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('rows'); ap.add_argument('--json'); ap.add_argument('--margin', type=float, default=0.015)
    ap.add_argument('--vars', default=''); ap.add_argument('--benches', default=''); ap.add_argument('--boot', type=int, default=5000)
    a = ap.parse_args()
    rows = [r for r in json.load(open(a.rows)) if r.get('f2')]
    if a.vars: rows = [r for r in rows if r['var'] in a.vars.split(',')]
    if a.benches: rows = [r for r in rows if r['bench'] in a.benches.split(',')]
    byvar = defaultdict(list)
    for r in rows: byvar[r['var']].append(r)
    for r in rows:
        y = math.log(r['f2']); ot = [math.log(q['f2']) for q in byvar[r['var']] if q['bench'] != r['bench']]
        r['y'] = y
        r['p'] = {'null': 0.0, 'program-only': math.log(r['icount']), 'hardware-only': math.log(r['tool'] / r['icount']),
                  'static': sum(ot) / len(ot) if ot else 0.0, 'both': math.log(r['tool'])}
    E = ['null', 'static', 'program-only', 'hardware-only', 'both']
    rms = lambda rs, e: math.sqrt(sum((r['p'][e] - r['y']) ** 2 for r in rs) / len(rs))
    out = dict(n=len(rows), est={})
    bens = sorted(set(r['bench'] for r in rows)); g = {b: [r for r in rows if r['bench'] == b] for b in bens}
    rng = random.Random(1); bs = defaultdict(list)
    for _ in range(a.boot):
        s = [r for b in (rng.choice(bens) for _ in bens) for r in g[b]]
        for e in E: bs[e].append(rms(s, e) - rms(s, 'both'))
    print('n=%d rows, %d benchmarks' % (len(rows), len(bens)))
    for e in E:
        sg = [r for r in rows if abs(r['y']) > a.margin]
        ok = sum((r['p'][e] > 0) == (r['y'] > 0) and r['p'][e] != 0 for r in sg)
        mx = max(rows, key=lambda r: abs(r['p'][e] - r['y'])); d = sorted(bs[e])
        my = sum(r['y'] for r in rows) / len(rows); mp = sum(r['p'][e] for r in rows) / len(rows)
        sx = math.sqrt(sum((r['p'][e] - mp) ** 2 for r in rows)); sy = math.sqrt(sum((r['y'] - my) ** 2 for r in rows))
        cor = sum((r['p'][e] - mp) * (r['y'] - my) for r in rows) / (sx * sy) if sx else float('nan')
        out['est'][e] = dict(rms=rms(rows, e), max=abs(mx['p'][e] - mx['y']), sign='%d/%d' % (ok, len(sg)), corr=cor,
                             drms_vs_both_ci=[d[int(.025 * len(d))], d[int(.975 * len(d))]])
        print('%-14s rms %.2f%%  max %.2f%% (%s %s)  sign(|F2|>%.1f%%) %s  corr %.2f  rms-rms(both) CI [%+.2f, %+.2f]%%' % (
            e, 100 * rms(rows, e), 100 * abs(mx['p'][e] - mx['y']), mx['bench'], mx['var'], 100 * a.margin, out['est'][e]['sign'], cor, 100 * d[int(.025 * len(d))], 100 * d[int(.975 * len(d))]))
    # selection among the variants available for ALL listed benchmarks
    vs = sorted(v for v in byvar if set(q['bench'] for q in byvar[v]) == set(bens))
    if vs:
        val = {(r['bench'], r['var']): r for r in rows}
        sel = {}
        def score(ch): return math.exp(sum(val[(b, v)]['y'] if v != 'stock' else 0.0 for b, v in ch.items()) / len(bens))
        def loo_static():
            ch = {}
            for b in bens:
                best, bv = 0.0, 'stock'
                for v in vs:
                    m = sum(val[(q, v)]['y'] for q in bens if q != b) / (len(bens) - 1)
                    if m < best: best, bv = m, v
                ch[b] = bv
            return ch
        sel['static (LOO best single setting)'] = loo_static()
        for e, mg in (('program-only', 0.0), ('hardware-only', 0.0), ('both', 0.0), ('both', a.margin)):
            ch = {}
            for b in bens:
                v = min(vs, key=lambda v: val[(b, v)]['p'][e]); ch[b] = v if val[(b, v)]['p'][e] < -mg else 'stock'
            sel[e + (' (margin %.1f%%)' % (100 * mg) if mg else '')] = ch
        ch = {}
        for b in bens:
            v = min(vs, key=lambda v: val[(b, v)]['y']); ch[b] = v if val[(b, v)]['y'] < 0 else 'stock'
        sel['oracle (F2)'] = ch
        print('selection among stock + %s on %s' % (vs, bens)); out['select'] = {}
        for v in vs:
            s = math.exp(sum(val[(b, v)]['y'] for b in bens) / len(bens)); print('  fixed %-8s geomean F2 %.4f' % (v, s)); out['select']['fixed ' + v] = dict(geomean=s)
        ot = {k: score(c) for k, c in sel.items()}
        for k, c in sel.items():
            # worst regret against oracle
            rg = max((val[(b, c[b])]['y'] if c[b] != 'stock' else 0) - (val[(b, sel['oracle (F2)'][b])]['y'] if sel['oracle (F2)'][b] != 'stock' else 0) for b in bens)
            print('  %-34s geomean F2 %.4f  max regret %.2f%%  %s' % (k, ot[k], 100 * rg, c)); out['select'][k] = dict(geomean=ot[k], max_regret=rg, choice=c)
    if a.json: json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
