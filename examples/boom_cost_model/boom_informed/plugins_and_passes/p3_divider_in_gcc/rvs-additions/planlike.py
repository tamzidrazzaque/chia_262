#!/usr/bin/env python3
"""planlike.py REF_JOB NEW_JOB: units plan for NEW_JOB at the same marker-unit ids as REF_JOB's units plan."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rvsample as R
jr, jn = R.load_job(sys.argv[1]), R.load_job(sys.argv[2])
ref = json.load(open(os.path.join(jr['work'], 'plan.json')))
pn = R.read_markers(jn); h = dict(pn); hits = [x for x, _ in pn]
prof = json.load(open(os.path.join(jn['work'], 'profile.json')))
S = []
for s in ref['samples']:
    i = hits.index(s['unit']); u = ref['unit']
    S.append(dict(id=s['id'], unit=s['unit'], start=pn[i][1], len=pn[i + u][1] - pn[i][1], ckpt_req=pn[i][1] - ref['W'],
                  stratum=s['stratum'], weight=s['weight']))
plan = dict(ref); plan.update(N=prof['icount'], samples=S)
json.dump(plan, open(os.path.join(jn['work'], 'plan.json'), 'w'), indent=1)
print(jn['name'], [(s['unit'], s['len']) for s in S])
