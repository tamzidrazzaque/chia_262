#!/usr/bin/env python3
"""loop_table.py RUNID: one row per loop candidate: knob delta, prune icount ratio, search ratio (+CI, n, label), verdict, source, prediction vs result."""
import json, os, sys, glob
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); run = sys.argv[1]
base = f"{os.environ.get('RUNROOT', D + '/runs')}/{run}/exchange2"
inc = json.load(open(f'{D}/incumbent.json'))['recipe'] if os.path.exists(f'{D}/incumbent.json') else None
rows = []
for d in sorted(glob.glob(base + '/cands/*')):
    c = os.path.basename(d)
    if c == 'stock':
        continue
    g = lambda f: json.load(open(f'{d}/{f}')) if os.path.exists(f'{d}/{f}') else {}
    p, dec, st, pr = g('proposal.json'), g('decision.json'), g('state.json'), g('prune.json')
    pred = g('prediction.json').get('prediction', {})
    rows.append((p.get('round', -1), c, p.get('source_id'), st.get('state'), pr.get('icount_ratio'), dec.get('ratio'), dec.get('ci95'), dec.get('verdict'), pred.get('expected_speedup'), p.get('knob_assignment')))
print('round cand source state icount_ratio time_ratio ci95 verdict pred_time_ratio assignment')
for r in sorted(rows, key=lambda x: (x[0], x[1])):
    pt = 1 / r[8] if r[8] else None
    f = lambda v, n=4: ('%.*f' % (n, v)) if isinstance(v, (int, float)) else str(v)
    ci = '[%s,%s]' % (f(r[6][0]), f(r[6][1])) if r[6] else '-'
    print(r[0], r[1], r[2], r[3], f(r[4]), f(r[5]), ci, r[7], f(pt, 3), json.dumps(r[9], sort_keys=True))
