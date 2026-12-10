#!/usr/bin/env python3
"""fixplan.py WORKDIR : restore ckpt/elf/warm fields of a reference job's plan.json after a later matchplan rewrote it
(the same deterministic starts); uses the checkpoints and ELFs already on disk."""
import json, os, sys
w = sys.argv[1]; p = json.load(open(os.path.join(w, 'plan.json')))
got = sorted(int(x.split('_')[1]) for x in os.listdir(os.path.join(w, 'ckpt')) if x.startswith('ckpt_'))
for s in p['samples']:
    c = [g for g in got if g <= s['ckpt_req']]; s['ckpt'] = max(c) if c else None
    e = os.path.join(w, 'elf', 's%03d.elf' % s['id'])
    if s['ckpt'] is not None and os.path.exists(e): s['elf'] = e; s['warm'] = s['start'] - s['ckpt']
json.dump(p, open(os.path.join(w, 'plan.json'), 'w'), indent=1); print('fixed', sum('elf' in s for s in p['samples']), 'samples')
