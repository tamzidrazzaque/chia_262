#!/usr/bin/env python3
"""topsites.py SITES PROF[,..] FEAT [N] [DEC...]: hottest mispredicting sites with features, model rates and which decision files pick them."""
import sys
sys.argv, args = [sys.argv[0]], sys.argv[1:]
exec(open(__file__.replace('topsites.py', 'decide.py')).read().split('def main')[0])
S = load_sites(args[0]); P, tot = load_prof(args[1]); merge_feat(S, args[2]); N = int(args[3]) if len(args) > 3 else 25
decs = {d: set(' '.join(l.split()[:3]) for l in open(d)) for d in args[4:]}
tm = sum(a[2] for a in P.values())
rows = sorted(((a[2], i) for i, a in P.items()), reverse=True)[:N]
for m, i in rows:
    a = P[i]; s = S.get(i)
    k = s and '%s %s %d' % (s['tu'], s['fn'], s['ord'])
    picks = ''.join(d.split('_')[-1][0:3].replace('.de', '') + ' ' for d in decs if k in decs[d])
    print('%5.2f%% id %6d n %.2e r %.3f cpm %5.1f rdel %5.1f | %-28s forms=%-3s add=%s lat=%s crec=%s | %s' % (100 * m / tm, i, a[0], a[2] / a[0],
          a[5] / a[4] if a[4] else -1, a[6] / a[3] if a[3] else -1, (s['fn'][:28] if s else '-'), s['forms'] if s else '', s and s['add'], s and s['lat'], s and s.get('crec'), picks))
