#!/usr/bin/env python3
"""mbgen.py OUT.S : brute-phase microkernels (no SPEC code). Each kernel kX(int *buf, const unsigned char *rnd, long n, int *base)
runs n iterations of: 10 independent read-modify-write updates (lw; addiw -10; sw) on consecutive words + one
data-dependent branch on rnd[i] (taken with prob p, set by the harness). Variants differ ONLY in static order:
  IL  interleaved in pairs with 3 reused regs (stock-GCC/B0 order), branch operand load LAST
  IE  interleaved, branch operand load FIRST
  GL  grouped: 10 loads, 10 addiw, 10 sw (renamed regs, Bren order), branch operand load LAST
  GE  grouped, branch operand load FIRST
All kernels are assembled with .option norvc (4-byte encodings) so only the order differs."""

import sys
out = []
def emit(s): out.append(s)
G = ['t1', 't2', 't3', 't4', 't5', 't6', 's2', 's3', 's4', 's5']
def body(kind, early):
    b = []
    if early: b.append('lbu t0,0(a1)')
    if kind == 'I':
        regs = ['a5', 'a6']
        for k in range(0, 10, 2):
            b += ['lw a5,%d(a0)' % (4 * k), 'lw a6,%d(a0)' % (4 * k + 4), 'addiw a5,a5,-10', 'addiw a6,a6,-10',
                  'sw a5,%d(a0)' % (4 * k), 'sw a6,%d(a0)' % (4 * k + 4)]
    else:
        b += ['lw %s,%d(a0)' % (G[k], 4 * k) for k in range(10)]
        b += ['addiw %s,%s,-10' % (G[k], G[k]) for k in range(10)]
        b += ['sw %s,%d(a0)' % (G[k], 4 * k) for k in range(10)]
    if not early: b.append('lbu t0,0(a1)')
    return b
emit('  .text\n  .option norvc')
for name, kind, early in [('IL', 'I', 0), ('IE', 'I', 1), ('GL', 'G', 0), ('GE', 'G', 1)]:
    emit('  .globl k%s\n  .balign 64\nk%s:' % (name, name))
    emit('  addi sp,sp,-32\n  sd s2,0(sp)\n  sd s3,8(sp)\n  sd s4,16(sp)\n  sd s5,24(sp)\n  li a7,0')
    emit('  .balign 16\n1:')
    for i in body(kind, early): emit('  ' + i)
    emit('  addi a1,a1,1\n  beqz t0,2f\n  addi a7,a7,1\n2:')
    emit('  addi a0,a0,64\n  sub t0,a0,a3\n  andi t0,t0,1023\n  bnez t0,3f\n  mv a0,a3\n3:')   # buf wraps every 16 iters of 64 B? (1024 B)
    emit('  addi a2,a2,-1\n  bnez a2,1b')
    emit('  ld s2,0(sp)\n  ld s3,8(sp)\n  ld s4,16(sp)\n  ld s5,24(sp)\n  addi sp,sp,32\n  mv a0,a7\n  ret')
open(sys.argv[1], 'w').write('\n'.join(out) + '\n')
