#!/usr/bin/env python3
"""relink.py BENCH LABEL SEED [--pad BYTES]: whole-TU layout control. Re-runs the link of private/build/BENCH/LABEL (link.json) with the
object files in a seeded random order (seed 0 = original order) and optionally a never-executed pad object of BYTES first.
Function bytes are unchanged; only addresses move. Output private/build/BENCH/LABEL/<exe>.sSEED[pPAD]. No benchmark material."""
import json, os, random, subprocess, sys, argparse
ap = argparse.ArgumentParser(); ap.add_argument('bench'); ap.add_argument('label'); ap.add_argument('seed', type=int); ap.add_argument('--pad', type=int, default=0)
a = ap.parse_args()
P = '/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll'
d = '%s/private/build/%s/%s' % (P, a.bench, a.label); lt = json.load(open(d + '/link.json'))
i = lt.index('-o'); exe = lt[i + 1]
objs = [x for x in lt if x.endswith('.o')]; rest = [x for x in lt if not x.endswith('.o')]
if a.seed: random.Random(a.seed).shuffle(objs)
if a.pad:
    s = '%s/private/pad%d.S' % (P, a.pad); o = s[:-2] + '.o'
    open(s, 'w').write('.text\n.globl p6_pad\np6_pad:\n' + ' .option norvc\n' + ''.join(' nop\n' for _ in range(a.pad // 4)) + (' .option rvc\n c.nop\n' if a.pad % 4 else ''))
    subprocess.run([lt[0].replace('compilers/Ptu/bin/riscv64-unknown-linux-gnu-g++', 'compilers/Ptu/bin/riscv64-unknown-linux-gnu-gcc').replace('gfortran', 'gcc'), '-c', '-march=rv64gc', '-mabi=lp64d', s, '-o', o], check=True)
    objs = [o] + objs
out = exe + '.s%d' % a.seed + ('p%d' % a.pad if a.pad else '')
oi = [k for k, x in enumerate(lt) if x.endswith('.o')]   # objects go where the original line had them (before -lm etc.)
cmd = lt[:oi[0]] + objs + [x for x in lt[oi[0]:] if not x.endswith('.o')]
cmd[cmd.index('-o') + 1] = out
r = subprocess.run(['nice', '-n', '15'] + cmd, cwd='%s/private/farm/%s' % (P, a.bench), capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-2000:])
print(out)
