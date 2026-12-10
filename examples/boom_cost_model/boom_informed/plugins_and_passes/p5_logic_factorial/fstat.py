#!/usr/bin/env python3
"""fstat.py OBJDUMP EXE SYMBOL...: static stats of functions [static-asm]: addr, bytes, insns, RVC count, cond branches,
branch targets mod 8/16, 4B insns straddling 8B banks / 16B packets. No SPEC material is printed."""
import sys, subprocess, re
od, exe, syms = sys.argv[1], sys.argv[2], sys.argv[3:]
txt = subprocess.run([od, '-d', '--no-show-raw-insn', exe], capture_output=True, text=True).stdout
# need raw for sizes: use show-raw-insn
txt = subprocess.run([od, '-d', exe], capture_output=True, text=True).stdout
fn = None; F = {}
for ln in txt.splitlines():
    m = re.match(r'^([0-9a-f]+) <(.+)>:', ln)
    if m: fn = m.group(2); F[fn] = []; continue
    m = re.match(r'^\s+([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)', ln)
    if m and fn: F[fn].append((int(m.group(1), 16), len(m.group(2)) // 2, m.group(3), m.group(4)))
for s in syms:
    for k in F:
        if k.startswith(s):
            I = F[k]; a0 = I[0][0]; nb = I[-1][0] + I[-1][1] - a0
            rvc = sum(1 for i in I if i[1] == 2); cb = [i for i in I if i[2] in ('beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu','c.beqz','c.bnez')]
            st8 = sum(1 for i in I if i[1] == 4 and (i[0] % 8) == 6); st16 = sum(1 for i in I if i[1] == 4 and (i[0] % 16) == 14)
            tg = []
            for i in I:
                if i[2] in [c[2] for c in cb] or i[2] in ('j', 'c.j'):
                    m = re.search(r'([0-9a-f]+) <', i[3])
                    if m: tg.append(int(m.group(1), 16))
            t8 = sum(1 for t in tg if t % 8 >= 6) ; 
            print('%-40s @%x bytes %5d insns %5d rvc %4d (%.0f%%) condbr %4d straddle8 %3d straddle16 %3d tgts %d tgt_in_last2B_of_bank %d' % (
                k[:40], a0, nb, len(I), rvc, 100*rvc/len(I), len(cb), st8, st16, len(tg), t8))
