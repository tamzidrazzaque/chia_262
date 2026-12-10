#!/usr/bin/env python3
"""rk2_table.py LOG [LOG...]: table of v2 (fresh-operand) RTL kernel logs.
Per (kernel, variant): mean over timed slices 1..P-1 (slice 0 = warmup) of cycles, instret, mispredicts; per log
(layout) columns; ratio of each variant vs the first variant (stock). Also the min/max over slices."""
import re, sys
from collections import OrderedDict
def parse(p):
    d = OrderedDict()
    for ln in open(p):
        if not ln.startswith('RK k='): continue
        kv = dict(x.split('=', 1) for x in ln.split()[1:])
        f = lambda k: [int(x) for x in kv[k].split(',')]
        d[(kv['k'], kv['v'])] = dict(cyc=f('cyc'), ins=f('ins'), mp=f('mp'), ok=kv['ok'])
    return d
logs = [parse(p) for p in sys.argv[1:]]
keys = list(logs[0])
kern = list(OrderedDict((k, 1) for k, _ in keys))
vars_ = list(OrderedDict((v, 1) for _, v in keys))
m = lambda xs: sum(xs[1:]) / len(xs[1:])
print('%-14s %-8s ' % ('kernel', 'variant') + ' '.join('%22s' % ('L%d cyc[min..max] ratio' % i) for i in range(len(logs))) + '   ins     mp/call  ok')
for k in kern:
    base = [m(L[(k, vars_[0])]['cyc']) for L in logs]
    for v in vars_:
        if (k, v) not in logs[0]: continue
        cols = []
        for i, L in enumerate(logs):
            e = L[(k, v)]; c = m(e['cyc'])
            cols.append('%7.0f[%d..%d] %5.3f' % (c, min(e['cyc'][1:]), max(e['cyc'][1:]), c / base[i]))
        e = logs[0][(k, v)]
        print('%-14s %-8s %s %7.0f %7.1f  %s' % (k, v, ' '.join('%22s' % c for c in cols), m(e['ins']), m(e['mp']),
              ''.join(L[(k, v)]['ok'] for L in logs)))
