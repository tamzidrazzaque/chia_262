#!/usr/bin/env python3
"""x264ksum.py: satd_16x16 RTL kernel results (reps 1-3 timed, rep 0 warm-up): cycles per call, insns per call. [verilator-megaboom-rtl-hpm]"""
import re, glob, os, collections
D = '/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/results/rtl/'
r = collections.defaultdict(list)
for p in sorted(glob.glob(D + 'x264k-*.log')):
    n = os.path.basename(p)[6:-4]; v, pad = n.rsplit('-', 1)
    for m in re.finditer(r'X264K rep=(\d+) calls=(\d+) cyc=(\d+) ins=(\d+) chk=(\d+)', open(p).read()):
        if int(m.group(1)) > 0: r[v].append((pad, int(m.group(3)) / int(m.group(2)), int(m.group(4)) / int(m.group(2)), m.group(5)))
for v in sorted(r, key=lambda v: sum(x[1] for x in r[v]) / len(r[v])):
    c = [x[1] for x in r[v]]
    print('%-14s cyc/call %7.1f [%.1f..%.1f] n=%d  insns/call %6.0f  chk %s' % (v, sum(c) / len(c), min(c), max(c), len(c), r[v][0][2], ','.join(sorted(set(x[3] for x in r[v])))))
