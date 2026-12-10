#!/usr/bin/env python3
"""applied.py MAKE.ERR SITES PROF FEAT [N]: sites the bform plugin actually converted (verbose log), ranked by profiled misses."""
import sys, re
sys.argv, a = [sys.argv[0]], sys.argv[1:]
exec(open(__file__.replace('applied.py', 'decide.py')).read().split('def main')[0])
S = load_sites(a[1]); P, _ = load_prof(a[2]); merge_feat(S, a[3]); N = int(a[4]) if len(a) > 4 else 15
key = {(s['tu'], s['fn'], s['ord']): s for s in S.values()}
tm = sum(x[2] for x in P.values()); rows = []
for l in open(a[0], errors='ignore'):
    m = re.match(r'bform: (\S+) (\S+) ord (\d+) form (\S+) applied', l)
    if not m: continue
    s = key.get((m.group(1), m.group(2), int(m.group(3))))
    if not s: continue
    i = s['id']; x = P.get(i) or P.get((1 << 19) | i)
    if x: rows.append((x[2], s, x, m.group(4)))
rows.sort(key=lambda r: -r[0]); tot = sum(r[0] for r in rows)
print('converted sites with profile: %d, holding %.1f%% of model misses' % (len(rows), 100 * tot / tm))
for m, s, x, f in rows[:N]:
    print('%5.2f%% %-30s ord %4d form %-5s n %.2e r %.3f cpm %5.1f rdel %5.1f add %d crec %s fbr %s' % (100 * m / tm, s['fn'][:30], s['ord'], f, x[0], x[2] / x[0], x[5] / x[4] if x[4] else -1, x[6] / x[3] if x[3] else -1, s['add'], s.get('crec'), s.get('fbr')))
