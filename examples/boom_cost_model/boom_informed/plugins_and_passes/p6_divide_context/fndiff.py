#!/usr/bin/env python3
"""fndiff.py ELF_A ELF_B : functions whose instruction sequences (mnemonic + operands, PC-relative targets normalised) differ."""
import sys, subprocess, re, hashlib
OD = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump'
def fns(e):
    out = subprocess.run([OD, '-d', '--no-show-raw-insn', e], capture_output=True, text=True).stdout
    F = {}; cur = None
    for l in out.splitlines():
        m = re.match(r'^[0-9a-f]+ <(.+)>:$', l)
        if m: cur = m.group(1); F[cur] = []; continue
        m = re.match(r'^\s+[0-9a-f]+:\s+(.*)$', l)
        if m and cur:
            t = re.sub(r'\b(0x)?[0-9a-f]{4,}\b', 'H', m.group(1)); t = re.sub(r'#.*', '', t); t = re.sub(r'<([^>+]+)\+0x[0-9a-f]+>', r'<\1+off>', t)
            F[cur].append(t.strip())
    return F
a, b = fns(sys.argv[1]), fns(sys.argv[2])
d = [f for f in set(a) | set(b) if a.get(f) != b.get(f)]
print('functions %d vs %d; differing %d' % (len(a), len(b), len(d)))
for f in sorted(d, key=lambda f: -len(b.get(f, [])))[:20]:
    print('  %-60s %5d -> %5d insns' % (f[:60], len(a.get(f, [])), len(b.get(f, []))))
