#!/usr/bin/env python3
"""mkloops.py ELF OUT: read the .debug_p6 marker records of a P6_MODE=prof binary and find each candidate's static loop range
(smallest backward transfer whose [target, source] span contains the header marker, same function). No benchmark material."""
import sys, subprocess, struct, re, bisect, collections
TB = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
elf, out = sys.argv[1:3]
subprocess.run([TB + 'objcopy', '-O', 'binary', '--only-section=.debug_p6', '--set-section-flags', '.debug_p6=alloc', elf, out + '.sec'], check=True)
d = open(out + '.sec', 'rb').read(); p = 0; recs = []
while p < len(d):
    pc, kind, nin, nun, mode, eae, mg = struct.unpack_from('<QiIIiii', d, p); assert mg == 0x50365036, hex(p)
    e = d.index(b'\0', p + 32); recs.append((pc, kind, nin, nun, mode, eae, d[p + 32:e].decode())); p = e + 1
recs = [r for r in recs if r[0] > 0x1000]
idx = {}; meta = {}
for pc, k, nin, nun, mode, eae, key in recs:
    if key not in idx: idx[key] = len(idx); meta[key] = (nin, nun, mode, eae)
REG = {n: i for i, n in enumerate('zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split())}
mpc = {r[0]: r for r in recs}
rs = {}; funcs = []; cur = None; back = collections.defaultdict(list)
fn = -1
for l in subprocess.Popen([TB + 'objdump', '-d', '--no-show-raw-insn', elf], stdout=subprocess.PIPE, text=True).stdout:
    m = re.match(r'([0-9a-f]+) <(.*)>:', l)
    if m: fn += 1; funcs.append(int(m.group(1), 16)); continue
    m = re.match(r'\s+([0-9a-f]+):\t(\S+)\s*(.*)', l)
    if not m: continue
    pc = int(m.group(1), 16); op = m.group(2); ar = m.group(3)
    if pc in mpc:
        a = re.match(r'zero,(\w+),', ar); rs[pc] = REG.get(a.group(1), 0) if a else 0
    if op[0] == 'b' or op == 'j':
        t = re.search(r'([0-9a-f]+) <', ar)
        if t:
            t = int(t.group(1), 16)
            if t <= pc: back[fn].append((pc - t, t, pc))
for f in back: back[f].sort()
F = open(out, 'w'); span = {}; nr = 0; lost = 0
rr = []
for pc, k, nin, nun, mode, eae, key in recs:
    if k != 1: continue
    f = bisect.bisect_right(funcs, pc) - 1
    for s, t, b in back.get(f, []):
        if t <= pc <= b:
            rr.append((t, b, idx[key])); span[key] = max(span.get(key, 0), s + 16); break
    else: lost += 1
for key, i in idx.items():
    nin, nun, mode, eae = meta[key]; F.write('L %d %d %d %d %d %d %s\n' % (i, nin, nun, mode, eae, span.get(key, 64), key))
for pc, k, nin, nun, mode, eae, key in recs: F.write('M %x %d %d %d\n' % (pc, k, idx[key], rs.get(pc, 0)))
for t, b, i in rr: F.write('R %x %x %d\n' % (t, b, i))
print('loops %d markers %d ranges %d header-without-range %d' % (len(idx), len(recs), len(rr), lost))
