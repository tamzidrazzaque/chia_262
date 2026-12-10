#!/usr/bin/env python3
"""relink.py BUILDDIR EXENAME SEED OUT : layout control. Re-runs the SPEC link line found in BUILDDIR/make.out with the object
files in a seeded random order (seed 0 = original order, seed -1 = reversed). Identical objects => identical instruction
stream; only code addresses change. No SPEC material in this script."""
import sys, os, random, shlex, subprocess
bd, exe, seed, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), os.path.abspath(sys.argv[4])
line = [l for l in open(os.path.join(bd, 'make.out')) if ' -o %s' % exe in l and '.o ' in l][-1]
tok = shlex.split(line); objs = [i for i, t in enumerate(tok) if t.endswith('.o')]
names = [tok[i] for i in objs]
if seed == -1: names = names[::-1]
elif seed > 0: random.Random(seed).shuffle(names)
for i, n in zip(objs, names): tok[i] = n
k = tok.index('-o'); tok[k + 1] = out
subprocess.run(tok, cwd=bd, check=True, stderr=subprocess.DEVNULL)
print('relinked seed %d: %s' % (seed, ' '.join(os.path.basename(n) for n in names)))
