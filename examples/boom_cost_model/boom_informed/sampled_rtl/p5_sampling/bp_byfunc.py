#!/usr/bin/env python3
"""bp_byfunc.py BPSTAT.out ELF: per-function conditional branches, taken, software-TAGE misses [model] from a bpstat output. No SPEC material."""
import sys, subprocess, bisect, collections
out, elf = sys.argv[1:3]
NM = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm'
s = sorted((int(a, 16), n) for a, t, n in (l.split(None, 2) for l in subprocess.run([NM, '-n', elf], capture_output=True, text=True).stdout.splitlines() if len(l.split()) == 3) if t in 'tTwW')
ad = [x[0] for x in s]; agg = collections.defaultdict(lambda: [0, 0, 0])
ti = collections.Counter()
for l in open(out):
    p = l.split()
    if p[0] == 'B':
        pc = int(p[1], 16); f = s[bisect.bisect_right(ad, pc) - 1][1]
        for k in range(3): agg[f][k] += int(p[2 + k] if k < 2 else p[4])
    elif p[0] == 'T':
        pc = int(p[1], 16); f = s[bisect.bisect_right(ad, pc) - 1][1]; ti[f] += int(p[2]) * int(p[3])
for f, v in sorted(agg.items(), key=lambda x: -x[1][2])[:12]:
    print('%-28s insns %14d br %13d taken %13d tage_miss %12d' % (f[:28], ti[f], *v))
