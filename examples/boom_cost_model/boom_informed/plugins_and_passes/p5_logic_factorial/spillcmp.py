#!/usr/bin/env python3
"""spillcmp.py OBJDUMP EXE_A EXE_B [top]: per-function insns and sp-relative loads/stores, A vs B, sorted by growth. [static-asm]"""
import sys, subprocess, re, collections
def stats(od, exe):
    F = collections.defaultdict(lambda: [0, 0, 0]); fn = None
    for ln in subprocess.run([od, '-d', '--no-show-raw-insn', exe], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'^[0-9a-f]+ <(.+)>:', ln)
        if m: fn = m.group(1); continue
        m = re.match(r'^\s+[0-9a-f]+:\s+(\S+)\s*(.*)', ln)
        if m and fn:
            F[fn][0] += 1; op, a = m.group(1), m.group(2)
            if re.search(r'\(sp\)', a):
                if re.match(r'(c\.)?(ld|lw|fld|flw|lbu|lhu|lh|lb|lwu)(sp)?$', op): F[fn][1] += 1
                elif re.match(r'(c\.)?(sd|sw|fsd|fsw|sb|sh)(sp)?$', op): F[fn][2] += 1
    return F
od, a, b = sys.argv[1:4]; top = int(sys.argv[4]) if len(sys.argv) > 4 else 15
A, B = stats(od, a), stats(od, b)
ta = [sum(v[i] for v in A.values()) for i in range(3)]; tb = [sum(v[i] for v in B.values()) for i in range(3)]
print('TOTAL insns %d -> %d  sp-loads %d -> %d  sp-stores %d -> %d' % (ta[0], tb[0], ta[1], tb[1], ta[2], tb[2]))
ks = sorted(set(A) | set(B), key=lambda k: -(B[k][1] + B[k][2] - A[k][1] - A[k][2]))
for k in ks[:top]: print('%-50s insns %6d -> %6d  spld %5d -> %5d  spst %5d -> %5d' % (k[:50], A[k][0], B[k][0], A[k][1], B[k][1], A[k][2], B[k][2]))
