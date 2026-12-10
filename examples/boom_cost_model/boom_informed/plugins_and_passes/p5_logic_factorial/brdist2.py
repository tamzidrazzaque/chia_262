#!/usr/bin/env python3
"""brdist2.py OBJDUMP FUNC BPOUT_REF EXE_REF EXE... : per conditional branch of FUNC (same basic-block structure in all
EXEs, matched by branch ordinal), the latest producer in the branch's backward true-dependence slice within its block:
  pos   = instructions ahead of that producer in the block (program-order/dispatch position)
  slack = instructions between the producer and the branch
  ld    = producer is a load;  mem = memory ops ahead of the latest slice LOAD (old brdist metric)
Weights: software-TAGE misses per branch from a bpstat run of EXE_REF (B lines) [model]; also unweighted.
Prints weighted means per EXE and the per-variant change vs the first EXE. [static-asm] No SPEC code printed."""
import sys, subprocess, re, collections
od, func, bpref, eref = sys.argv[1:5]; exes = sys.argv[5:]
CB = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu'}
LD = re.compile(r'^(c\.)?(ld|lw|lwu|lh|lhu|lb|lbu|fld|flw)(sp)?$'); ST = re.compile(r'^(c\.)?(sd|sw|sh|sb|fsd|fsw)(sp)?$')
def regs(s): return re.findall(r'\b([astx]\d+|ra|sp|gp|tp|zero|f[at]\d+|fs\d+)\b', s)
def insns(exe):
    txt = subprocess.run([od, '-d', '--no-show-raw-insn', '--disassemble=' + func, exe], capture_output=True, text=True).stdout
    I = []
    for ln in txt.splitlines():
        m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*([^<#]*)', ln)
        if m: I.append((int(m.group(1), 16), m.group(2), [x.strip() for x in m.group(3).split(',') if x.strip()]))
    return I
def analyse(exe):
    I = insns(exe); tg = set()
    for a, op, ar in I:
        if (op.replace('c.', '') in CB or op in ('j', 'c.j')) and ar and re.match(r'^[0-9a-f]+$', ar[-1]): tg.add(int(ar[-1], 16))
    out, blk = [], []
    for a, op, ar in I:
        if a in tg: blk = []
        o = op.replace('c.', '')
        if o in CB:
            need = set(r for x in ar[:-1] for r in regs(x)); last = -1; last_ld = -1
            for j in range(len(blk) - 1, -1, -1):
                bo, bar = blk[j]
                if not bar or ST.match(bo): continue
                d = regs(bar[0])[:1]
                if d and d[0] in need:
                    need.discard(d[0]); need |= set(r for x in bar[1:] for r in regs(x))
                    if last < 0: last = j
                    if LD.match(bo) and last_ld < 0: last_ld = j
            n = len(blk)
            mem = sum(1 for k in range(last_ld) if LD.match(blk[k][0]) or ST.match(blk[k][0])) if last_ld >= 0 else 0
            out.append(dict(pc=a, n=n, pos=last if last >= 0 else 0, slack=(n - last) if last >= 0 else n + 1,
                            ld=int(last >= 0 and bool(LD.match(blk[last][0]))), lpos=last_ld if last_ld >= 0 else 0, mem=mem))
            blk = []; continue
        blk.append((op, ar))
        if o in ('j', 'jr', 'ret', 'jal', 'jalr', 'call', 'tail'): blk = []
    return out
W = {}
for ln in open(bpref):
    f = ln.split()
    if f[0] == 'B': W[int(f[1], 16)] = (int(f[2]), int(f[4]))
ref = analyse(eref); wt = [W.get(b['pc'], (0, 0))[1] for b in ref]; ex = [W.get(b['pc'], (0, 0))[0] for b in ref]
print('%s: %d cond branches, TAGE-model misses covered %d of %d in B lines' % (func, len(ref), sum(wt), sum(v[1] for v in W.values())))
base = None
for e in exes:
    A = analyse(e)
    if len(A) != len(ref): print(e, 'branch count differs', len(A), len(ref)); continue
    def wm(key, w): s = sum(w); return sum(a[key] * x for a, x in zip(A, w)) / max(1, s)
    r = {k: (wm(k, wt), wm(k, [1] * len(A))) for k in ('pos', 'slack', 'ld', 'lpos', 'mem')}
    print('%-14s misp-weighted: pos %5.2f slack %5.2f ldprod %.3f lpos %5.2f mem %5.2f | unweighted: pos %5.2f slack %5.2f mem %5.2f'
          % (e.split('/')[-1], r['pos'][0], r['slack'][0], r['ld'][0], r['lpos'][0], r['mem'][0], r['pos'][1], r['slack'][1], r['mem'][1]))
