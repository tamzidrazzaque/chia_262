#!/usr/bin/env python3
"""brdist.py OBJDUMP EXE FUNCPREFIX : for every conditional branch in matching functions, the number of memory ops that
precede (in program order, same basic block) the latest load in the branch's backward dependence slice within the block
("mem ops ahead of the branch-feeding load"). Mean over branches + histogram. [static-asm] No SPEC material printed."""
import sys, subprocess, re, collections
od, exe, pre = sys.argv[1:4]
CB = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu'}
LD = re.compile(r'^(c\.)?(ld|lw|lwu|lh|lhu|lb|lbu|fld|flw)(sp)?$'); ST = re.compile(r'^(c\.)?(sd|sw|sh|sb|fsd|fsw)(sp)?$')
txt = subprocess.run([od, '-d', '--no-show-raw-insn', exe], capture_output=True, text=True).stdout
F = collections.defaultdict(list); fn = None
for ln in txt.splitlines():
    m = re.match(r'^([0-9a-f]+) <(.+)>:', ln)
    if m: fn = m.group(2) if m.group(2).startswith(pre) else None; continue
    m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\s*([^<#]*)', ln)
    if m and fn: F[fn].append((int(m.group(1), 16), m.group(2), [x.strip() for x in m.group(3).split(',') if x.strip()]))
res = []
for fn, I in F.items():
    tg = set()
    for a, op, ar in I:
        if op.replace('c.', '') in CB or op in ('j', 'c.j'):
            if ar and re.match(r'^[0-9a-f]+$', ar[-1]): tg.add(int(ar[-1], 16))
    blk = []
    def regs(s): return re.findall(r'\b([astx]\d+|ra|sp|gp|tp|zero|f[at]\d+|fs\d+)\b', s)
    for a, op, ar in I:
        if a in tg: blk = []
        o = op.replace('c.', '')
        if o in CB:
            need = set(r for x in ar[:-1] for r in regs(x)); last_ld = -1
            for j in range(len(blk) - 1, -1, -1):
                bo, bar = blk[j]
                if not bar: continue
                d = regs(bar[0])[:1] if not ST.match(bo) else []
                if d and d[0] in need:
                    need.discard(d[0]); need |= set(r for x in bar[1:] for r in regs(x))
                    if LD.match(bo) and last_ld < 0: last_ld = j
            if last_ld >= 0:
                res.append(sum(1 for k in range(last_ld) if LD.match(blk[k][0]) or ST.match(blk[k][0])))
            blk = []; continue
        blk.append((op, ar))
        if o in ('j', 'jr', 'ret', 'jal', 'jalr', 'call', 'tail'): blk = []
h = collections.Counter(min(x, 20) for x in res)
print('%s: branches with load-fed condition %d, mean mem-ops ahead %.2f, >=10: %d, hist %s' % (pre, len(res), sum(res) / max(1, len(res)), sum(1 for x in res if x >= 10), dict(sorted(h.items()))))
