#!/usr/bin/env python3
"""rktab.py LOG... : per-element cycles/instructions/mispredicts of rtl-kernel logs (mean of the timed slices 1..3), ratio vs v=stock."""
import re, sys, collections
T = collections.OrderedDict()
for f in sys.argv[1:]:
    for l in open(f):
        m = re.match(r'RK k=(\S+) v=(\S+) cyc=(\S+) ins=(\S+) mp=(\S+) br=(\S+) ok=(\d)', l)
        if not m: continue
        g = lambda i: [int(x) for x in m.group(i).split(',')][1:]
        T.setdefault(m.group(1), collections.OrderedDict()).setdefault(m.group(2), []).append((sum(g(3)) / 3, sum(g(4)) / 3, sum(g(5)) / 3, m.group(7), f[-6:-4]))
for k, vs in T.items():
    ref = 'stock' if 'stock' in vs else list(vs)[0]; st = [x[0] for x in vs[ref]]
    print(k)
    for v, xs in vs.items():
        print('  %-10s ' % v + '   '.join('%s cyc %7.0f ins %6.0f mp %5.1f r %.3f ok%s' % (x[4], x[0], x[1], x[2], x[0] / st[i], x[3]) for i, x in enumerate(xs)))
