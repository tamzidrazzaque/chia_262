#!/usr/bin/env python3
"""linecount.py f.s : static instructions / cond branches / setcc+logic per source line (.loc 1 LINE) [static-asm]"""
import re, sys, collections
CB = set('beq bne blt bge bltu bgeu beqz bnez blez bgez bltz bgtz bgt ble bgtu bleu'.split())
SC = set('slt sltu slti sltiu seqz snez sltz sgtz sgt sgtu and andi or ori xor xori'.split())
c = collections.defaultdict(collections.Counter); ln = 0
for l in open(sys.argv[1]):
    m = re.match(r'\s*\.loc \d+ (\d+)', l)
    if m: ln = int(m.group(1)); continue
    m = re.match(r'^\t([a-z][a-z0-9.]*)\b', l)
    if m and not l.startswith('\t.'):
        op = m.group(1); c[ln]['i'] += 1; c[ln]['b'] += op in CB; c[ln]['s'] += op in SC
for k in sorted(c): print(k, c[k]['i'], c[k]['b'], c[k]['s'])
