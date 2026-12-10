#!/usr/bin/env python3
"""rvandi_agg.py OUT_PREFIX ELF: summarize librvandi_any output (andi rd,rs,{1,3,7} followed by beqz/bnez rd = GCC runtime-unroll
remainder dispatch with factor 2/4/8). Per site: function, factor, entries, mean n, H(n mod factor) from the histogram,
P(n mod f == previous) (only for factor 8: same8 column). Labels [qemu-icount]. Contains no SPEC material."""
import sys, glob, math, subprocess, re, bisect
pre, elf = sys.argv[1], sys.argv[2]
OD = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump'
dis = subprocess.run([OD, '-d', '-C', elf], capture_output=True, text=True).stdout.splitlines()
ins, fn, cur = {}, {}, None; order = []
for l in dis:
    m = re.match(r'^([0-9a-f]+) <(.*)>:', l)
    if m: cur = m.group(2); continue
    m = re.match(r'\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)', l)
    if m: a = int(m.group(1), 16); ins[a] = (m.group(2), m.group(3)); fn[a] = cur; order.append(a)
nxt = {a: b for a, b in zip(order, order[1:])}
rows = []
for f in [g for g in glob.glob(pre + '.*') if g.rsplit('.', 1)[1].isdigit()]:
    for l in open(f):
        p = l.split(); pc, n, same, same8 = int(p[0], 16), int(p[1]), int(p[2]), int(p[3])
        h = {int(a): int(b) for a, b in (x.split(':') for x in p[5:])}
        op, args = ins.get(pc, ('?', ''))
        if not op.endswith('andi'): continue
        a = [x.strip() for x in args.split(',')]; f_ = int(a[-1]) + 1; rd = a[0]
        o2, a2 = ins.get(nxt.get(pc, -1), ('?', ''))
        if not (o2 in ('beqz', 'bnez', 'c.beqz', 'c.bnez') and a2.split(',')[0].strip() == rd): continue
        hm = {}
        for v, c in h.items():
            if v < 4095: hm[v % f_] = hm.get(v % f_, 0) + c
        t = sum(hm.values()); H = -sum(c / t * math.log2(c / t) for c in hm.values() if c) if t else float('nan')
        mean = sum(v * c for v, c in h.items() if v < 4095) / t if t else float('nan')
        rows.append((n, fn[pc], pc, f_, mean, H, same / n, (t / n) if n else 0))
rows.sort(reverse=True); tot = sum(r[0] for r in rows)
print('%-34s %6s %3s %12s %8s %7s %7s' % ('function', 'pc', 'f', 'entries', 'mean_n', 'H(bits)', 'same_n'))
for r in rows[:15]: print('%-34s %6x %3d %12d %8.1f %7.2f %7.3f' % (r[1][:34], r[2], r[3], r[0], r[4], r[5], r[6]))
hi = sum(r[0] for r in rows if r[5] >= 1.0)
print('TOTAL dispatch sites %d, entries %d; entries at sites with H >= 1 bit: %d' % (len(rows), tot, hi))
