#!/usr/bin/env python3
"""jr_sites.py MIXDIR : per jump-table jr site target distributions from pccount tsv + edges. [qemu-icount] counts, [model] miss rates.
last-target BTB under i.i.d. order: miss = 1 - sum p_i^2 ; hot-peel (x==top via TAGE cond branch, rest via jr last-target): cond miss <= min(p,1-p) bound, rest as iid among others.
No SPEC material in this script; output holds only aggregate numbers."""
import sys, glob, bisect, collections
d = sys.argv[1]; ctl = {}; tot = 0; sym = {}
files = sorted(glob.glob(d + '/cmd*.tsv'))
for f in files:
    for ln in open(f):
        p = ln.rstrip('\n').split('\t')
        if len(p) < 4: continue
        pc = int(p[0], 16); tot += int(p[1]); t = p[3].split()
        if not t: continue
        op = t[0]
        if op in ('jr', 'jalr', 'ret', 'jal', 'j', 'ecall') or op[0] == 'b' or op.startswith('c.b') or op in ('beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'):
            ctl[pc] = (op, t[1] if len(t) > 1 else ''); sym[pc] = p[4] if len(p) > 4 else ''
cpcs = sorted(ctl)
site = collections.defaultdict(collections.Counter)
for f in files:
    for ln in open(f + '.edges'):
        a, b, n = ln.split(); a = int(a, 16); b = int(b, 16); n = int(n)
        i = bisect.bisect_left(cpcs, a)
        if i >= len(cpcs): continue
        pc = cpcs[i]; op, ar = ctl[pc]
        if op == 'jr' and not ar.startswith('ra') : site[pc][b] += n
rows = []; sj = 0; m_iid = 0.0; m_peel = 0.0
for pc, c in site.items():
    n = sum(c.values()); sj += n
    p = sorted((v / n for v in c.values()), reverse=True)
    miss = 1 - sum(x * x for x in p)
    top = p[0]; rest = [x / (1 - top) for x in p[1:]] if top < 1 else []
    rmiss = (1 - sum(x * x for x in rest)) if rest else 0.0
    peel = min(top, 1 - top) * 2 * 0.5 + (1 - top) * rmiss  # cond branch iid-biased: ~2p(1-p) with last-outcome predictor; rest jr
    peel = 2 * top * (1 - top) + (1 - top) * rmiss
    m_iid += n * miss; m_peel += n * min(peel, miss)
    rows.append((n, pc, len(c), top, miss))
rows.sort(reverse=True)
print(d.rstrip('/').split('/')[-1], 'insns %.3e jr_sites %d dyn_jr/ki %.2f' % (tot, len(site), sj / tot * 1000),
      'iid-lastTarget miss/ki %.2f  peeled(model) miss/ki %.2f' % (m_iid / tot * 1000, m_peel / tot * 1000))
for n, pc, nt, top, miss in rows[:6]:
    print('   site share %.1f%% of jr, targets %d, top %.2f, iid-miss %.2f' % (100 * n / sj, nt, top, miss))
