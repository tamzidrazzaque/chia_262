#!/usr/bin/env python3
"""keymap.py BDPROF_DUMP DIVPROF_GLOB ELF : map bdprof site keys (GIMPLE, instrumented build) to divide PCs of an uninstrumented
build of the same source+flags, by exact per-site execution count and model-latency sum on the same input (single PCs, then
pairs of PCs inside the same function).  Prints key TAB pc[,pc] TAB n TAB lat.  No SPEC material."""
import sys, glob, subprocess, bisect, itertools
bd, dg, elf = sys.argv[1:4]
NM = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm'
a, nms = [], []
for l in subprocess.run([NM, '-n', '--defined-only', elf], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 3 and p[1] in 'tTwW': a.append(int(p[0], 16)); nms.append(p[2])
def fn(pc): i = bisect.bisect_right(a, pc) - 1; return nms[i] if i >= 0 else '?'
pcs = {}
for f in glob.glob(dg):
    for l in open(f):
        p = l.split()
        if p[0] == 'insns': continue
        pc = int(p[0], 16); x = pcs.setdefault(pc, [0, 0, int(p[1]), int(p[2])]); x[0] += int(p[3]); x[1] += int(p[4])
sites = []
for l in open(bd):
    p = l.rstrip('\n').split('\t')
    if len(p) < 15: continue
    sites.append((p[0], int(p[2]), int(p[3])))
used = set(); out = []
byfn = {}
for pc, v in pcs.items(): byfn.setdefault(fn(pc), []).append(pc)
for key, n, lat in sorted(sites, key=lambda s: -s[2]):
    if n == 0: continue
    f = key.split('|')[1]; op = key.split('|')[3]
    fn3 = {'sdiv': 4, 'udiv': 5, 'srem': 6, 'urem': 7}[op[:4]]; w32 = op.endswith('32') or op.endswith('16') or op.endswith('8')
    cand = [pc for pc in byfn.get(f, []) if pc not in used and pcs[pc][2] == fn3]
    hit = [pc for pc in cand if pcs[pc][0] == n and pcs[pc][1] == lat]
    if len(hit) >= 1: used.add(hit[0]); out.append((key, [hit[0]], n, lat, len(hit))); continue
    hit2 = [c for c in itertools.combinations(cand, 2) if pcs[c[0]][0] + pcs[c[1]][0] == n and pcs[c[0]][1] + pcs[c[1]][1] == lat] if len(cand) < 60 else []
    if hit2: used.update(hit2[0]); out.append((key, list(hit2[0]), n, lat, len(hit2))); continue
    hit3 = [c for r in (3, 4) for c in itertools.combinations(cand, r) if sum(pcs[x][0] for x in c) == n and sum(pcs[x][1] for x in c) == lat] if len(cand) < 25 else []
    if hit3: used.update(hit3[0]); out.append((key, list(hit3[0]), n, lat, len(hit3))); continue
    out.append((key, [], n, lat, 0))
for key, p, n, lat, amb in out:
    print('%s\t%s\t%d\t%d%s' % (key, ','.join('%x' % x for x in p) or '-', n, lat, '\tAMBIG%d' % amb if amb > 1 else ''))
