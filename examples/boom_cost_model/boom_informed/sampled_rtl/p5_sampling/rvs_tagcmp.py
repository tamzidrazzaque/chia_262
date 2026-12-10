#!/usr/bin/env python3
"""rvs_tagcmp: paired comparison of the same sampled windows simulated on several simulator configurations (tags).

usage: rvs_tagcmp.py GROUP.json --tags ,m1f,a5f,m1w [--from 200000] [--json out.json]
('' = the untagged primary run, rtl/). For each tag: windows complete in BOTH binaries for EVERY listed tag are used,
so all configurations are compared on the identical window set. Prints per config: CPI of ref and variant (pooled
cycles / insns over the measured region), the pooled ratio (sum N_i CPI_i weighting as rvs_group pool, restricted to the
common windows), and the per-window CPI ratios. Also scales the full-sample primary CPI by the same-window CPI factor
(config/primary) to give a whole-run absolute CPI estimate per config.
Label: [verilator-megaboom-rtl-sampled]. Contains no SPEC material."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rvs_group as G


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('group'); ap.add_argument('--tags', default=',m1f')
    ap.add_argument('--from', dest='lo', type=int, default=200000); ap.add_argument('--json')
    a = ap.parse_args()
    g = json.load(open(a.group)); g.setdefault('jobs', {}); g.setdefault('jobdir', os.path.dirname(os.path.abspath(a.group))); tags = a.tags.split(',')
    v = g['variants'][0]; out = dict(group=g['name'], variant=v, tags={}, label='[verilator-megaboom-rtl-sampled]')
    rows = {}
    for inv in g['inv']:
        jr, jv = G.job(g, inv, g['ref']), G.job(g, inv, v)
        Nr = json.load(open(os.path.join(jr['work'], 'profile.json')))['icount']
        Nv = json.load(open(os.path.join(jv['work'], 'profile.json')))['icount']
        rows[inv] = dict(Nr=Nr, Nv=Nv, r={t: G.window_rows(jr, a.lo, t) for t in tags}, v={t: G.window_rows(jv, a.lo, t) for t in tags})
    full = {}
    for inv, R in rows.items():
        rr, rv = R['r'][''] if '' in R['r'] else G.window_rows(G.job(g, inv, g['ref']), a.lo, ''), \
                 R['v'][''] if '' in R['v'] else G.window_rows(G.job(g, inv, v), a.lo, '')
        ids = sorted(set(rr) & set(rv))
        full[inv] = (sum(rr[i][0] for i in ids) / sum(rr[i][1] for i in ids), sum(rv[i][0] for i in ids) / sum(rv[i][1] for i in ids))
    for t in tags:
        Tr = Tv = Sr = Sv = 0.0; wins = []
        for inv, R in rows.items():
            ids = set.intersection(*[set(R['r'][x]) & set(R['v'][x]) for x in tags])
            ids = sorted(ids)
            if not ids:
                continue
            cr = sum(R['r'][t][i][0] for i in ids) / sum(R['r'][t][i][1] for i in ids)
            cv = sum(R['v'][t][i][0] for i in ids) / sum(R['v'][t][i][1] for i in ids)
            # same-window factor vs primary for whole-run CPI scaling
            pr = sum(R['r'][''][i][0] for i in ids) / sum(R['r'][''][i][1] for i in ids) if '' in tags else None
            pv = sum(R['v'][''][i][0] for i in ids) / sum(R['v'][''][i][1] for i in ids) if '' in tags else None
            Tr += R['Nr'] * cr; Tv += R['Nv'] * cv
            if pr:
                Sr += R['Nr'] * full[inv][0] * cr / pr; Sv += R['Nv'] * full[inv][1] * cv / pv
            wins += ['%s:%d %.3f' % (inv, i, (R['v'][t][i][0] / R['v'][t][i][1]) / (R['r'][t][i][0] / R['r'][t][i][1])) for i in ids]
        if not wins:
            print('%s tag %-4s: no common windows' % (g['name'], t or 'prim')); continue
        Nr = sum(R['Nr'] for R in rows.values()); Nv = sum(R['Nv'] for R in rows.values())
        o = dict(ratio=Tv / Tr, cpi_ref=Tr / Nr, cpi_var=Tv / Nv, n_windows=len(wins), windows=wins)
        if Sr:
            o.update(cpi_ref_wholerun=Sr / Nr, cpi_var_wholerun=Sv / Nv, cycles_ref_wholerun=Sr, cycles_var_wholerun=Sv)
        out['tags'][t or 'prim'] = o
        print('%s tag %-4s K=%d  CPI %s %.4f  %s %.4f  ratio %.4f%s  | %s' % (
            g['name'], t or 'prim', len(wins), g['ref'], o['cpi_ref'], v, o['cpi_var'], o['ratio'],
            ('  whole-run CPI est %.4f / %.4f' % (o['cpi_ref_wholerun'], o['cpi_var_wholerun'])) if Sr else '',
            ' '.join(wins)))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
