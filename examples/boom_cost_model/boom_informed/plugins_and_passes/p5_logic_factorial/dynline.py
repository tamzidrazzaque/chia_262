#!/usr/bin/env python3
"""dynline.py X.edl X.bp : dynamic instructions, cond-branch executions and [model] TAGE misses per source line of the
kernel TU (objdump -d -l address->line map x bpstat TB/branch counts). [qemu-icount] / [model]"""
import re, sys, collections
edl, bp = sys.argv[1], sys.argv[2]
a2l = {}; order = []; ln = None
for l in open(edl):
    m = re.match(r'^\S*ex2l\.F90:(\d+)', l)
    if m: ln = int(m.group(1)); continue
    if re.match(r'^\S+:\d+', l) and 'ex2l' not in l: ln = None; continue
    m = re.match(r'^\s+([0-9a-f]+):\s+([0-9a-f]+)\s', l)
    if m: a = int(m.group(1), 16); a2l[a] = ln; order.append(a)
nxt = {order[i]: order[i + 1] for i in range(len(order) - 1)}
ins = collections.Counter(); br = collections.Counter(); ms = collections.Counter()
for l in open(bp):
    p = l.split()
    if p[0] == 'T':
        pc, n, c = int(p[1], 16), int(p[2]), int(p[3])
        for _ in range(n):
            if pc not in a2l: break
            if a2l[pc] is not None: ins[a2l[pc]] += c
            pc = nxt.get(pc, -1)
    elif p[0] == 'B':
        pc = int(p[1], 16)
        if a2l.get(pc) is not None: br[a2l[pc]] += int(p[2]); ms[a2l[pc]] += int(p[4])
for k in sorted(ins): print(k, ins[k], br[k], ms[k])
