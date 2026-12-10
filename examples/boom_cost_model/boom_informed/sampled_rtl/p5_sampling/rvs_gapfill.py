#!/usr/bin/env python3
"""rvs_gapfill: extra markers for windows whose matching bracket is too wide (p5-sampling "gap rule").

A window whose two bracketing common program points are far apart (bracket_ref > --thr instructions, default 50M) can be
mapped into a different sub-phase of the variant (seen on two benchmarks during validation). This picks extra marker
functions that are dense INSIDE the gap and have IDENTICAL whole-run entry counts in the reference and in every variant
(counted from each binary's profile/bbmap.txt), so their hits become common program points.

usage: rvs_gapfill.py GROUP.json INV [--thr 50000000] [--n 4] [--minper 10]
Prints the gap windows, the chosen extra markers and the full marker list (old markers whose counts matched + new).
Requires profile/bbmap.txt + bbv.txt for the reference and bbmap.txt for each variant (rvsample.py profile --interval).
Contains no SPEC material."""
import argparse, collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rvs_group as G


def entries(work, sym):
    tbs = {}
    for ln in open(os.path.join(work, 'profile', 'bbmap.txt')):
        idx, pc, n, c = ln.split()
        tbs[int(idx)] = (int(pc, 16), int(n), int(c))
    a2n = {v: k for k, v in sym.items()}
    tot, etb = collections.Counter(), {}
    for idx, (pc, n, c) in tbs.items():
        if pc in a2n:
            etb[idx] = a2n[pc]; tot[a2n[pc]] += c // n
    return tot, etb, tbs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('group'); ap.add_argument('inv')
    ap.add_argument('--thr', type=int, default=50_000_000); ap.add_argument('--n', type=int, default=4)
    ap.add_argument('--minper', type=int, default=10); ap.add_argument('--interval', type=int, default=100_000_000)
    a = ap.parse_args()
    g = json.load(open(a.group)); g.setdefault('jobs', {}); g.setdefault('jobdir', os.path.dirname(os.path.abspath(a.group)))
    jr = G.job(g, a.inv, g['ref'])
    syms = {v: G.symtab(G.job(g, a.inv, v)['exe']) for v in [g['ref']] + g['variants']}
    common = set.intersection(*[set(s) for s in syms.values()])
    tot_r, etb_r, tbs_r = entries(jr['work'], {f: syms[g['ref']][f] for f in common})
    same = set(f for f in common if tot_r[f] > 0)
    for v in g['variants']:
        tv, _, _ = entries(G.job(g, a.inv, v)['work'], {f: syms[v][f] for f in common})
        same = {f for f in same if tv[f] == tot_r[f]}
    # gap windows (from the first variant's matched plan) -> reference BBV intervals to cover
    pv = json.load(open(os.path.join(G.job(g, a.inv, g['variants'][0])['work'], 'plan.json')))
    pr = {s['id']: s for s in json.load(open(os.path.join(jr['work'], 'plan.json')))['samples']}
    need = set()
    for s in pv['samples']:
        if s['bracket_ref'] > a.thr:
            t = pr[s['id']]['start']
            k0, k1 = max(0, (t - s['bracket_ref']) // a.interval), (t + s['bracket_ref']) // a.interval
            need |= set(range(k0, k1 + 1))
            print('gap window %d: start %d bracket %d -> intervals %d..%d' % (s['id'], t, s['bracket_ref'], k0, k1))
    if not need:
        print('no gap windows'); return
    per = collections.defaultdict(collections.Counter)
    for k, ln in enumerate(open(os.path.join(jr['work'], 'profile', 'bbv.txt'))):
        if k not in need:
            continue
        for tok in ln.split():
            if tok.startswith(':'):
                _, idx, c = tok.split(':'); idx = int(idx)
                f = etb_r.get(idx)
                if f in same:
                    per[f][k] += int(c) // tbs_r[idx][1]
    cover = {f: {k for k, c in per[f].items() if c >= a.minper} for f in per}
    old = json.load(open(os.path.join(jr['work'], 'markers.json')))['markers']
    chosen, covered = [], set()
    while len(chosen) < a.n:
        best = max((f for f in cover if f not in chosen and f not in old), key=lambda f: (len(cover[f] - covered), sum(per[f].values())), default=None)
        if best is None or not (cover[best] - covered):
            break
        chosen.append(best); covered |= cover[best]
    print('gap intervals %d, covered %d by %s' % (len(need), len(covered & need),
          ', '.join('%s(%d entries in gap, %d total)' % (f, sum(per[f].values()), tot_r[f]) for f in chosen)))
    keep = [f for f in old if f in same]
    print('MARKERS ' + ','.join(keep + chosen))


if __name__ == '__main__':
    main()
