#!/usr/bin/env python3
"""attrib.py EXE TAB : attribute rvfront per-PC JALR mispredicts and per-line I$ misses to functions (nm). [model]"""
import sys, subprocess, bisect, collections
exe, tab = sys.argv[1], sys.argv[2]
NM = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm'
syms = []
for l in subprocess.run([NM, '-C', '--defined-only', '-S', exe], capture_output=True, text=True).stdout.splitlines():
    p = l.split(None, 3)
    if len(p) == 4 and p[2] in 'tTwW': syms.append((int(p[0], 16), int(p[1], 16), p[3]))
syms.sort(); addrs = [s[0] for s in syms]
def fn(a):
    i = bisect.bisect_right(addrs, a) - 1
    return syms[i][2] if i >= 0 and a < syms[i][0] + max(syms[i][1], 2) else '?'
J = []; Lm = collections.Counter(); Fm = collections.Counter()
for l in open(tab):
    p = l.split()
    if p[0] == 'J': J.append((int(p[3]), int(p[2]), int(p[1], 16)))
    else: a = int(p[1], 16); Lm[a] += int(p[2]); Fm[fn(a)] += int(p[2])
J.sort(reverse=True); tot = sum(j[0] for j in J)
print('JALR mispredicts total', tot, 'sites', len(J))
for mp, ex, pc in J[:25]:
    print('  %8d / %8d  pc %x  bank %d set %3d  %s' % (mp, ex, pc, (pc >> 3) & 1, (pc >> 4) & 127, fn(pc)[:90]))
print('I$ misses total', sum(Lm.values()))
for f, m in Fm.most_common(15): print('  %8d  %s' % (m, f[:100]))
