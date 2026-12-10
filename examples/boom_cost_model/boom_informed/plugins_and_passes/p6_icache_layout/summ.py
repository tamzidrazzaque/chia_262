#!/usr/bin/env python3
"""summ.py FILE... : one line per rvfront result: insns, I$ miss/ki (random repl.), JALR mp/ki, ebtb alias/ki, JAL+taken-branch
BTB-miss bubbles/ki, and the model front-end cost in cycles/ki = 15*JALRmp + 12*I$miss + 2*bubbles (weights: HPM mispredict
penalty 15 cyc, L2-hit refill ~12 cyc, f3 redirect ~2 cyc). [model]"""
import re, sys, os
print('%-28s %14s %7s %7s %7s %7s %8s' % ('layout', 'insns', 'I$/ki', 'JALR/ki', 'ealias', 'bub/ki', 'fe_cyc/ki'))
for p in sys.argv[1:]:
    try: d = dict(re.findall(r'(\w+) ([\d.]+)', open(p).read())); n = int(d['insns'])
    except Exception: continue
    k = n / 1000
    im, jm, ea = int(d['icache_miss_rand']) / k, (int(d['jalr_mp']) + int(d['ret_mp'])) / k, int(d['jalr_ealias']) / k
    bb = (int(d['jal_btbmiss']) + int(d['br_taken_btbmiss'])) / k
    print('%-28s %14d %7.3f %7.3f %7.3f %7.3f %8.2f' % (os.path.relpath(p)[-28:], n, im, jm, ea, bb, 15 * jm + 12 * im + 2 * bb))
