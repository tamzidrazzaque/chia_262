#!/usr/bin/env python3
"""cfi_census.py MIXDIR... : dynamic indirect-CFI census from pccount tsv (pc,count,size,disasm,sym). [qemu-icount] per 1000 insns. No SPEC material in this script."""
import sys, glob, collections
for d in sys.argv[1:]:
    tot = 0; c = collections.Counter()
    for f in glob.glob(d + '/cmd*.tsv'):
        for ln in open(f):
            p = ln.rstrip('\n').split('\t')
            if len(p) < 4: continue
            n = int(p[1]); tot += n; t = p[3].split()
            if not t: continue
            op = t[0]; a = t[1].split(',') if len(t) > 1 else []
            if op == 'jr' and a and a[0] not in ('ra',): c['jr_table_or_tail'] += n
            elif op == 'ret': c['ret'] += n
            elif op == 'jalr' and len(a) >= 2:
                if a[0] == 'ra' and a[1] != 'ra': c['icall'] += n
                elif a[0] == 'ra': c['farcall'] += n
                elif a[0] == 'zero': c['tail_jalr'] += n
    print(d.rstrip('/').split('/')[-1], 'insns %.3e' % tot, ' '.join('%s=%.2f/ki' % (k, v / tot * 1000) for k, v in sorted(c.items())))
