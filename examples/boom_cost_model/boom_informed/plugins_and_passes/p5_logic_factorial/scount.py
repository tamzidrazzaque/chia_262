#!/usr/bin/env python3
"""scount.py kern.s [...] : static per-function counts from GCC assembly: instructions, conditional branches, setcc
(slt/sltu/slti/sltiu/seqz/snez/sltz/sgtz/sgt/sgtu), and/or/xor, loads/stores (sp-relative separately). [static-asm]
Groups: new_solver, hidden/naked pairs/triplets, other. Contains no SPEC material."""
import re, sys, collections
CB = set('beq bne blt bge bltu bgeu beqz bnez blez bgez bltz bgtz bgt ble bgtu bleu'.split())
SC = set('slt sltu slti sltiu seqz snez sltz sgtz sgt sgtu'.split())
LD = set('lb lbu lh lhu lw lwu ld flw fld'.split()); ST = set('sb sh sw sd fsw fsd'.split())
def grp(f):
    if 'new_solver' in f: return 'new_solver'
    if re.search(r'(hidden|naked)_(pairs|triplets)', f): return 'pairs_triplets'
    return 'other'
def count(path):
    fn = None; c = collections.defaultdict(collections.Counter)
    for l in open(path):
        m = re.match(r'^([A-Za-z_.$][\w.$]*):', l)
        if m and not m.group(1).startswith('.L'): fn = m.group(1); continue
        m = re.match(r'^\t([a-z][a-z0-9.]*)\b(.*)', l)
        if not m or fn is None or m.group(1).startswith('.'): continue
        op = m.group(1); g = grp(fn); k = c[g]
        k['insn'] += 1
        if op in CB: k['condbr'] += 1
        if op in SC: k['setcc'] += 1
        if op in ('and', 'andi', 'or', 'ori', 'xor', 'xori'): k['logic'] += 1
        if op in LD: k['ld'] += 1; k['sp_ld'] += '(sp)' in m.group(2)
        if op in ST: k['st'] += 1; k['sp_st'] += '(sp)' in m.group(2)
    return c
for p in sys.argv[1:]:
    c = count(p); tot = collections.Counter()
    for g in c: tot.update(c[g])
    print(p, ' | '.join('%s %d/%d/%d sp%d/%d' % (g, c[g]['insn'], c[g]['condbr'], c[g]['setcc'], c[g]['sp_ld'], c[g]['sp_st'])
                        for g in ('new_solver', 'pairs_triplets', 'other')), '| total %d/%d/%d' % (tot['insn'], tot['condbr'], tot['setcc']))
