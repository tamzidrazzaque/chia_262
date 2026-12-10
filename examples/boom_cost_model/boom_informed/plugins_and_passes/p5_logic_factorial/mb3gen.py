#!/usr/bin/env python3
"""mb3gen.py OUT.S : phase-2 microkernels separating (a) the program-order position of the branch-slice producer from
(b) the number of older memory ops ahead of it. No stores (not memory-throughput bound). No SPEC code.
Every iteration: 6-op xorshift into s6 (same in all kernels), 30 filler slots, one producer, one data-dependent branch,
loop overhead. Fillers: 'A' = independent addi on 10 rotating regs; 'L' = independent lw (results dead, a5/a6).
  P0   producer lbu first, 30 ALU
  P15  15 ALU, lbu, 15 ALU
  P30  30 ALU, lbu last
  M10L 30 fillers with 10 lw (every 3rd slot), lbu last
  M20L 30 fillers with 20 lw, lbu last
  M20E lbu first, then the M20L fillers
  A0   ALU producer 'and t0,s6,a1' first (s6 ready early), 30 ALU    (a1 = mask: 3 rand, 0 zero)
  A30  30 ALU, ALU producer last
.option norvc (4-byte encodings)."""
import sys
o = []
def e(s): o.append(s)
R = ['t1', 't2', 't3', 't4', 't5', 't6', 's2', 's3', 's4', 's5']
def fill(nload):
    b, li, ai = [], 0, 0
    pat = {0: '', 10: 'AAL', 20: 'ALL'}[nload]
    for k in range(30):
        if pat and pat[k % 3] == 'L':
            b.append('lw %s,%d(a0)' % ('a5' if li % 2 == 0 else 'a6', 4 * (li % 16))); li += 1
        else:
            b.append('addi %s,%s,1' % (R[ai % 10], R[ai % 10])); ai += 1
    return b
XS = ['slli t0,s6,13', 'xor s6,s6,t0', 'srli t0,s6,7', 'xor s6,s6,t0', 'slli t0,s6,17', 'xor s6,s6,t0']
LB, AB = 'lbu t0,0(a1)', 'and t0,s6,a1'
K = [('P0', [LB] + fill(0), 1), ('P15', fill(0)[:15] + [LB] + fill(0)[15:], 1), ('P30', fill(0) + [LB], 1),
     ('M10L', fill(10) + [LB], 1), ('M20L', fill(20) + [LB], 1), ('M20E', [LB] + fill(20), 1),
     ('A0', [AB] + fill(0), 0), ('A30', fill(0) + [AB], 0)]
e('  .text\n  .option norvc')
for name, body, tbl in K:
    e('  .globl k%s\n  .balign 64\nk%s:' % (name, name))
    e('  addi sp,sp,-64\n  sd s2,0(sp)\n  sd s3,8(sp)\n  sd s4,16(sp)\n  sd s5,24(sp)\n  sd s6,32(sp)\n  li a7,0')
    e('  li s6,0x2545F4914F6CDD1D\n  xor s6,s6,a2')
    e('  .balign 16\n1:')
    for i in XS + body: e('  ' + i)
    e(('  addi a1,a1,1\n' if tbl else '  nop\n') + '  beqz t0,2f\n  addi a7,a7,1\n2:')
    e('  addi a0,a0,64\n  sub t0,a0,a3\n  andi t0,t0,1023\n  bnez t0,3f\n  mv a0,a3\n3:')
    e('  addi a2,a2,-1\n  bnez a2,1b')
    e('  ld s2,0(sp)\n  ld s3,8(sp)\n  ld s4,16(sp)\n  ld s5,24(sp)\n  ld s6,32(sp)\n  addi sp,sp,64\n  mv a0,a7\n  ret')
open(sys.argv[1], 'w').write('\n'.join(o) + '\n')
open(sys.argv[1] + '.names', 'w').write(' '.join('%s:%d' % (n, t) for n, _, t in K) + '\n')
