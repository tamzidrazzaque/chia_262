#!/usr/bin/env python3
"""uctparse.py DUMP : statistics of a uctdump child-list dump (no SPEC material)."""
import struct, sys, statistics as S
def load(p):
    f = open(p, 'rb'); calls = []
    while True:
        h = f.read(24)
        if len(h) < 24: break
        tag, a1, k = struct.unpack('<QQQ', h); ch = []
        ok = True
        for i in range(k):
            r = f.read(40)
            if len(r) < 40: ok = False; break
            a = struct.unpack('<Q', r[:8])[0]; move, bw, vis, rw, rv = struct.unpack('<5i', r[8:28]); ch.append((a, move, bw, vis, rw, rv, r[28]))
        if not ok: break
        calls.append((a1, ch))
    return calls
if __name__ == '__main__':
    calls = load(sys.argv[1])
    n = [len(c) for _, c in calls]; print('calls', len(calls), 'children mean %.1f median %d max %d' % (S.mean(n), S.median(n), max(n)))
    allc = [x for _, c in calls for x in c]
    print('valid %.3f  visits>0 %.3f  ravevisits>0 %.3f' % (sum(x[6] for x in allc) / len(allc), sum(x[3] > 0 for x in allc) / len(allc), sum(x[5] > 0 for x in allc) / len(allc)))
    vis = [x[3] for x in allc if x[3] > 0]
    print('visits median %d mean %.1f; win q0 %.3f' % (S.median(vis), S.mean(vis), sum(1000 * x[2] < x[3] for x in allc if x[3] > 0) / len(vis)))
    gaps = [c[i + 1][0] - c[i][0] for _, c in calls for i in range(len(c) - 1)]
    print('addr gap median %d, |gap|<=128: %.3f' % (S.median(gaps), sum(abs(g) <= 128 for g in gaps) / len(gaps)))
