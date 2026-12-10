#!/usr/bin/env python3
"""lksum.py [logs...]: summarize HPM logic-kernel runs (measured pass 1 = records 5848+12370):
cycles, insns, CPI, mispredicts/kinsn, I$ misses/kinsn, flushes, and checksum agreement. [verilator-megaboom-rtl-hpm]"""
import re, sys, glob, os
D = '/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial'
logs = sys.argv[1:] or sorted(glob.glob(D + '/results/rtl/lk-*.log'))
ref = None
print('%-28s %10s %9s %6s %7s %6s %6s %6s %s' % ('run', 'cycles', 'insns', 'CPI', 'misp', 'mpki', 'I$pki', 'flush', 'ck'))
for p in logs:
    t = open(p).read(); m = re.search(r'LK-END cycles=(\d+) insns=(\d+) hpm=([\d,]+)', t)
    if not m: continue
    c, i = int(m.group(1)), int(m.group(2)); h = list(map(int, m.group(3).split(',')))
    ck = ' '.join(re.findall(r'pass=1 k=\d+ .* ck=(\d+)', t)); ref = ref or ck
    print('%-28s %10d %9d %6.3f %7d %6.2f %6.2f %6d %s' % (os.path.basename(p)[3:-4], c, i, c / i, h[0], 1000 * h[0] / i,
          1000 * h[4] / i, h[3], 'ok' if ck == ref else 'DIFF'))
