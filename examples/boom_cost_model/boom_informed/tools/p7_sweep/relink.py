#!/usr/bin/env python3
"""relink.py BUILD_DIR OUT_EXE SEED [--exe-name NAME] : whole-TU layout control. Re-runs the final link command recorded
in BUILD_DIR/make.out with the object files (.o) in a seeded random order (seed 0 = original order), so every function
keeps its code but moves to a different address/alignment/cache set. Archives and flags keep their positions.
Prints the sha256 of the result. Contains no benchmark material."""
import hashlib, os, random, shlex, subprocess, sys
bd, out, seed = sys.argv[1], os.path.abspath(sys.argv[2]), int(sys.argv[3])
name = sys.argv[5] if len(sys.argv) > 5 and sys.argv[4] == '--exe-name' else None
link = None
# p7 changes: multi-target benchmarks log each exe in make.<name>.out; lines shlex cannot parse (Fortran
# build lines with unbalanced quotes) are skipped (they are never the link line). Seed 0 must still reproduce the exe.
mf = os.path.join(bd, 'make.out')
if name and os.path.exists(os.path.join(bd, f'make.{name}.out')):
    mf = os.path.join(bd, f'make.{name}.out')
for ln in open(mf, errors='replace'):
    try:
        t = shlex.split(ln)
    except ValueError:
        continue
    if '-o' in t and t[0].endswith(('g++', 'gcc', 'gfortran')) and sum(x.endswith('.o') for x in t) > 1 and '-c' not in t:
        if name is None or t[t.index('-o') + 1] == name: link = t
if link is None: sys.exit('no link line found')
pos = [i for i, x in enumerate(link) if x.endswith('.o')]
objs = [link[i] for i in pos]
if seed: random.Random(seed).shuffle(objs)
for i, o in zip(pos, objs): link[i] = o
link[link.index('-o') + 1] = out
os.makedirs(os.path.dirname(out), exist_ok=True)
subprocess.run(link, cwd=bd, check=True)
print(out, hashlib.sha256(open(out, 'rb').read()).hexdigest(), 'objs', len(objs), 'seed', seed)
