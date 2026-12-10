#!/usr/bin/env python3
"""mb4gen.py OUT.S : backlog test. Does the cost of a mispredict depend on the branch producer waiting behind a backlog
in ITS OWN issue resource (memory), versus a backlog elsewhere (multiplier chain)? No stores, no SPEC code.
  LBE  lbu first, then 30 independent lw      (memory-throughput bound, no stores)
  LBL  30 independent lw, lbu last
  MBE  lbu first, then a 6-long dependent mul chain (carried across iterations) + 24 addi  (multiplier-latency bound)
  MBL  same, lbu last
.option norvc."""
import sys
o = []; e = o.append
R = ['t1', 't2', 't3', 't4', 't5', 't6', 's2', 's3', 's4', 's5']
LW = ['lw %s,%d(a0)' % ('a5' if k % 2 == 0 else 'a6', 4 * (k % 16)) for k in range(30)]
MU = []
for k in range(30):
    MU.append('mul s7,s7,s8' if k % 5 == 0 and k < 30 else 'addi %s,%s,1' % (R[k % 10], R[k % 10]))
MU = [x for x in MU]; nm = sum(1 for x in MU if x.startswith('mul'))
LB = 'lbu t0,0(a1)'
K = [('LBE', [LB] + LW), ('LBL', LW + [LB]), ('MBE', [LB] + MU), ('MBL', MU + [LB])]
e('  .text\n  .option norvc')
for name, body in K:
    e('  .globl k%s\n  .balign 64\nk%s:' % (name, name))
    e('  addi sp,sp,-64\n  sd s2,0(sp)\n  sd s3,8(sp)\n  sd s4,16(sp)\n  sd s5,24(sp)\n  sd s7,32(sp)\n  sd s8,40(sp)\n  li a7,0\n  li s7,3\n  li s8,5')
    e('  .balign 16\n1:')
    for i in body: e('  ' + i)
    e('  addi a1,a1,1\n  beqz t0,2f\n  addi a7,a7,1\n2:')
    e('  addi a0,a0,64\n  sub t0,a0,a3\n  andi t0,t0,1023\n  bnez t0,3f\n  mv a0,a3\n3:')
    e('  addi a2,a2,-1\n  bnez a2,1b')
    e('  ld s2,0(sp)\n  ld s3,8(sp)\n  ld s4,16(sp)\n  ld s5,24(sp)\n  ld s7,32(sp)\n  ld s8,40(sp)\n  addi sp,sp,64\n  mv a0,a7\n  ret')
open(sys.argv[1], 'w').write('\n'.join(o) + '\n')
print('muls per iteration', nm)
