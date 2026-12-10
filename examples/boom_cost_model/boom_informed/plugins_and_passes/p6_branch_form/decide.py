#!/usr/bin/env python3
"""decide.py SITES PROF[,PROF2..] POLICY OUT.dec [--feat LISTSITES]
Per-site branch-form decision for the bform plugin. No benchmark material.
SITES = marked-build site table (id TU fn ord forms=... add= lat= rec= ld= p= ...); PROF = bfprof output(s) of that build.
Policies (all choose among the forms the plugin found legal at the site; first legal if-conversion form, else M, else N):
  H   hardware only : static miss estimate min(p,1-p) from GCC's guessed edge probability x RTL refill cost 12.5 cycles
                      vs extra ops / 4-wide dispatch (+ added latency when the result is on a loop recurrence; +4 if load-fed)
  P   program only  : measured miss rate (TAGE model on the profiling input) > 10%, no cost model
  Pc  program only, counts: GCC-FDO-like bias test min(taken,not)/exec > 20% (what edge profiles alone can see)
  HP  both          : measured miss rate x measured EXPOSED cycles per miss at that site (trace model with the RTL-derived
                      core parameters) vs extra ops / 4 + recurrence latency (+ measured resolve delay if load-fed)
  ALL every legal site converted (form preference as above)
Prints per-policy coverage: share of profiled mispredicts / exposed cycles at converted sites."""
import sys, collections
REFILL = 12.5
def load_sites(p):
    S = {}
    for l in open(p):
        f = l.split(); d = dict(x.split('=', 1) for x in f[4:])
        S[int(f[0])] = dict(id=int(f[0]), tu=f[1], fn=f[2], ord=int(f[3]), forms='' if d['forms'] == '-' else d['forms'],
                            add=int(d['add']), lat=int(d['lat']), rec=int(d['rec']), ld=int(d['ld']), p=float(d['p']), pair=int(d['pair']))
    return S
def merge_feat(S, featfile):
    F = {}
    for l in open(featfile):
        f = l.split(); d = dict(x.split('=', 1) for x in f[4:]); F[(f[1], f[2], int(f[3]))] = d
    miss = 0
    for s in S.values():
        d = F.get((s['tu'], s['fn'], s['ord']))
        if d is None: miss += 1; continue
        s['crec'] = int(d.get('crec', s['rec'])); s['fbr'] = int(d.get('fbr', 0)); s['m2'] = int(d.get('m2', -1)); s['forms'] = '' if d['forms'] == '-' else d['forms']
    if miss: print('feature join: %d sites missing' % miss, file=sys.stderr)
def load_prof(ps):
    P = collections.defaultdict(lambda: [0] * 9); tot = None
    for p in ps.split(','):
        for l in open(p):
            f = l.split()
            if f[0] == 'S':
                a = P[int(f[1])]
                for i, v in enumerate(f[2:10]): a[i] += float(v)
                if len(f) > 10: a[8] = max(a[8], float(f[10]))
            elif f[0] == 'I': tot = l.strip()
    return P, tot
def stats(P, i):
    a = P.get(i)
    if not a or a[0] == 0: return None
    ex, tk, ms, te, tm, expo, rd, rdm, iv = a
    cpm = expo / tm if tm >= 30 else None
    return dict(n=ex, miss=ms, r=ms / ex, bias=min(tk, ex - tk) / ex, cpm=cpm, rdel=rd / te if te else None, ival=iv if iv > 0 else None)
def form_of(s):
    for f in 'IAS':
        if f in s['forms']: return f
    for f in 'MN':
        if f in s['forms']: return f
    return None
def main():
    sites, prof, pol, out = sys.argv[1:5]
    S = load_sites(sites); P, tot = load_prof(prof)
    if '--feat' in sys.argv: merge_feat(S, sys.argv[sys.argv.index('--feat') + 1])
    totmiss = sum(a[2] for a in P.values()); totexp = sum(a[5] / a[4] * a[2] for a in P.values() if a[4] >= 30)
    dec = []; cm = ce = 0; nform = collections.Counter()
    for i, s in S.items():
        f = form_of(s)
        if not f:
            if s['pair'] or '--chain' not in sys.argv: continue
            f = 'C'; s = dict(s, add=4, lat=4, crec=0)   # may become a hammock once its successors are converted
        if s['pair']:
            A, B = stats(P, (1 << 19) | i), stats(P, (1 << 19) | (i + 1)); st = None
            if A:
                mA, mB = A['miss'], (B['miss'] if B else 0)
                rr = (min(mA, mB) if f == 'N' else mA + mB) / A['n']
                st = dict(n=A['n'], miss=mA + mB, r=rr, bias=A['bias'], cpm=A['cpm'] or (B and B['cpm']), rdel=A['rdel'])
        else: st = stats(P, i)
        cost = s['add'] / 4.0 + (max(s['lat'] - 1, 0) if s.get('crec', s['rec']) else 0)
        if pol == 'HP4' and s.get('crec', s['rec']):
            # exposed slack of the carried cycle: if consecutive executions of this site are far apart (measured cycles between
            # them on the modelled core), the added select latency hides under the rest of the iteration
            iv = None
            stt = stats(P, i) if not s['pair'] else None
            if stt and stt['ival']: iv = stt['ival']
            lat_add = max(s['lat'] - 1, 0)
            if iv is not None: cost = s['add'] / 4.0 + max(0.0, lat_add - max(0.0, iv - 2 * lat_add) / 2.0)
        reloc = s.get('fbr') and f in 'SC'   # accumulations (I/A) merge many misses into one consumer: not a relocation      # selected value feeds a branch/return: conversion only relocates the miss
        if pol == 'ALL': go = True
        elif pol == 'H':
            rs = min(s['p'], 1 - s['p']) if s['p'] >= 0 else 0.5
            go = rs * REFILL > cost
        elif st is None: go = False
        elif pol == 'P': go = st['r'] > 0.10
        elif pol == 'Pc': go = st['bias'] > 0.20
        elif pol in ('HP2', 'HP3', 'HP4') and f == 'M':
            # merge: one branch replaces two; it resolves only when BOTH conditions are known, so every remaining miss of the
            # merged branch pays the later resolution (measured resolve delay of the second branch) - hardware exposure term
            byord = {(x['tu'], x['fn'], x['ord']): x for x in S.values()}
            p2 = byord.get((s['tu'], s['fn'], s.get('m2', -1))); st2 = stats(P, p2['id']) if p2 else None
            if st2 is None: go = False
            else:
                cpm = st['cpm'] or REFILL; m1, m2 = st['miss'], st2['miss']
                merged = max(m1, m2)                                   # the merged branch is at least as hard as the harder one
                late = max(0.0, (st2['rdel'] or 0) - (st['rdel'] or 0))
                gain = cpm * (m1 + m2 - merged) - merged * late - st['n'] * cost
                go = gain > 0
        elif pol in ('HP', 'HPr', 'HP2', 'HP3', 'HPc', 'HP4'):
            cpm = st['cpm'] if (st['cpm'] is not None and pol != 'HPc') else 15.0   # HPc: HPM-fitted constant, no per-site exposure
            # a late-resolving condition is put on the carried cycle only when the condition itself is carried (crec)
            extra = cost + (max(st['rdel'] - 3, 0) if (s.get('crec') and st['rdel'] and pol not in ('HPc', 'HP4')) else 0)
            if pol in ('HP3', 'HP4') and f in 'SA' and st['rdel']:
                # run-ahead forfeited: a predicted branch lets consumers proceed before a slow (cache-missing) condition resolves;
                # the select makes them wait for it. Charged when the measured resolve delay exceeds the exposed miss cost.
                extra += max(0.0, st['rdel'] - cpm) * (1 - st['r'])
            go = st['r'] * cpm > extra and st['n'] > 0 and not (pol in ('HPr', 'HP2', 'HP3', 'HP4') and reloc)
        else: sys.exit('policy?')
        if go:
            dec.append('%s %s %d %s' % (s['tu'], s['fn'], s['ord'], f)); nform[f] += 1
            if st: cm += st['miss']; ce += (st['cpm'] or 0) * st['miss'] if st['cpm'] is not None else 0
    open(out, 'w').write('\n'.join(dec) + '\n')
    print('%s %s: %d sites %s | covers %.1f%% of model misses, %.1f%% of exposed-miss cycles | %s' % (
        out, pol, len(dec), dict(nform), 100 * cm / max(totmiss, 1), 100 * ce / max(totexp, 1), tot))
main()
