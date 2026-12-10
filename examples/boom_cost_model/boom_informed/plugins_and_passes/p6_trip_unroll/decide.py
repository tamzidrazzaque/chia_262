#!/usr/bin/env python3
"""decide.py PROFILE.json OUTDIR [--cpi X] [--imiss P]
Per-loop runtime-unroll decisions from a p6prof profile (rolled P6_MODE=prof binary, profiling input) for these policies:
  none  : keep every runtime-trip loop rolled                          (= F**ru / -fno-unroll-loops for these loops)
  all   : GCC's own factor everywhere                                  (= F** blanket -funroll-loops)
  fdo   : GCC's profile rule: unroll (GCC factor) only loops executed in the profile whose MEAN trip count >= 2*factor
  prog  : program-only: the factor in {1,2,4,8} that minimises dynamic instructions (trip distribution, no hardware cost)
  both  : the factor that minimises modelled cycles = 15*dMispredicts(what-if MegaBOOM TAGE, incl. dispatch + after-loop)
          + b*dInstructions (+ I$ term), b fitted on ub4 RTL (results/cost_fit_ub4.json)
  hwpred: hardware-only twin of 'both': same cycle model, but mispredicts from a STATIC prior instead of the profile
          (rolled exit: 1 per entry; dispatch: (F-1)/F per entry, i.e. n%F unknown), trips from GCC's static guess (none: 10)
Writes OUTDIR/<policy>.dec ("key factor") and OUTDIR/summary.json with per-loop rows. [model] over [qemu-icount] profile data."""
import json, sys, os, argparse
ap = argparse.ArgumentParser(); ap.add_argument('prof'); ap.add_argument('out')
ap.add_argument('--alpha', type=float, default=0.4); ap.add_argument('--k', type=float, default=4)
ap.add_argument('--imiss', type=float, default=0.0, help='L1I miss probability per newly touched hot 64-B line per entry')
ap.add_argument('--fit', default='/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll/results/cost_fit_ub4.json')
a = ap.parse_args()
fit = json.load(open(a.fit)); B, MP, MD = fit['b'], fit['mp'], fit['md']
d = json.load(open(a.prof)); os.makedirs(a.out, exist_ok=True)
FAC = [2, 4, 8]
pol = {p: {} for p in ['none', 'all', 'fdo', 'prog', 'both', 'hwpred']}
rows = []
tot = {p: [0.0, 0.0] for p in pol}   # (dcyc, dins) vs none
for l in d['loops']:
    k, E, I, g = l['key'], l['entries'], l['iters'], l['nunr']
    def dI(fi):
        F = FAC[fi]
        removed = l['xR'] - l['xU'][fi]
        return -removed * (1 + a.alpha) + l['chain'][fi] + a.k * E
    def dM(fi):
        return (l['mU'][fi] + l['postU'][fi] - l['mR'] - l['postR']), l['dU'][fi]
    def icache(fi):
        F = FAC[fi]; lines = (F - 1) * l['ninsns'] * 3.3 / 64
        return E * lines * a.imiss * 17.0
    def cyc(fi):
        ml, md = dM(fi); return MP * ml + MD * md + B * dI(fi) + icache(fi)
    cand = [fi for fi in range(3) if FAC[fi] <= g]
    pol['none'][k] = 1; pol['all'][k] = g
    pol['fdo'][k] = g if (E and I / E >= 2 * g) else 1
    bi = min(cand, key=dI, default=None); pol['prog'][k] = FAC[bi] if bi is not None and dI(bi) < 0 else 1
    bc = min(cand, key=cyc, default=None); pol['both'][k] = FAC[bc] if bc is not None and cyc(bc) < 0 else 1
    # hardware-only: static prior, 10 trips per entry (GCC's default guess when nothing is known)
    def hwc(fi, T=10.0):
        F = FAC[fi]; return MD * (F - 1) / F - MP * 0.0 + B * (-(T - T / F) * (1 + a.alpha) + (F - 1) / 2 + a.k) + (F - 1) * l['ninsns'] * 3.3 / 64 * a.imiss * 17
    bh = min(cand, key=hwc, default=None); pol['hwpred'][k] = FAC[bh] if bh is not None and hwc(bh) < 0 else 1
    r = {'key': k, 'E': E, 'trips': I / max(1, E), 'mean_n': l['sumn'] / max(1, E), 'same_n': l['same'] / max(1, E - 1),
         'same8': l['same8'] / max(1, E - 1), 'gcc': g, 'ninsns': l['ninsns'],
         'dI': [dI(i) for i in range(3)], 'dM': [dM(i) for i in range(3)], 'dcyc': [cyc(i) for i in range(3)],
         'dec': {p: pol[p][k] for p in pol}}
    rows.append(r)
    for p in pol:
        f = pol[p][k]
        if f > 1:
            fi = FAC.index(f); tot[p][0] += cyc(fi); tot[p][1] += dI(fi)
for p in pol:
    with open(os.path.join(a.out, p + '.dec'), 'w') as f:
        for k, v in sorted(pol[p].items()): f.write('%s %d\n' % (k, v))
json.dump({'insns': d['insns'], 'mis_model': d['mis'], 'policy_total_vs_none': tot, 'rows': rows, 'params': vars(a)},
          open(os.path.join(a.out, 'summary.json'), 'w'), indent=0)
rows.sort(key=lambda r: -r['E'])
print('profile insns %.3fe9, model mispredicts R/U2/U4/U8 %s' % (d['insns'] / 1e9, d['mis']))
print('%-46s %10s %6s %6s %5s %5s | %8s %8s %8s | %s' % ('loop', 'entries', 'trips', 'n', 'sameN', 's8', 'dcyc2/E', 'dcyc4/E', 'dcyc8/E', 'none all fdo prog both hw'))
for r in rows[:30]:
    E = max(1, r['E'])
    print('%-46s %10d %6.1f %6.1f %5.2f %5.2f | %8.2f %8.2f %8.2f | %s' % (r['key'][:46], r['E'], r['trips'], r['mean_n'], r['same_n'], r['same8'],
          *[x / E for x in r['dcyc']], ' '.join(str(r['dec'][p]) for p in ['none', 'all', 'fdo', 'prog', 'both', 'hwpred'])))
print('modelled whole-profile change vs none (cycles, instructions):')
for p in pol: print('  %-6s dcyc %+.4e (%+.3f%% of insns)  dins %+.4e' % (p, tot[p][0], 100 * tot[p][0] / d['insns'], tot[p][1]))
