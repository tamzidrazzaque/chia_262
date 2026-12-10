#!/usr/bin/env python3
"""mkcand.py: build the candidate set (per-module overrides on top of the incumbent C2 = per-module Flopc) -> cands/<label>.json + builds/<label>/s0.
Each entry: label -> {module: override}. override keys: add (extra flags), drop (flags to remove), cc, plugin, tune (tunebuild edits -> compiler T:<id>)."""
import copy, json, os, sys, hashlib
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D + '/code')
import ex2tool, tunebuild
BASE = json.load(open(D + '/cands/C2.json'))
PEEL = '--param=max-completely-peeled-insns=128'


def make(label, ov):
    c = copy.deepcopy(BASE)
    for mod, o in ov.items():
        if mod == '_top':
            c.update(o); continue
        part = c[mod]
        if 'tune' in o:
            tid = 't_' + hashlib.sha256(json.dumps(o['tune'], sort_keys=True).encode()).hexdigest()[:8]
            tunebuild.build(tid, o['tune']); part['cc'] = 'T:' + tid; part['tune'] = o['tune']
        if 'fdo' in o:
            part['fdo'] = o['fdo']
        if 'cc' in o:
            part['cc'] = o['cc']
        if 'plugin' in o:
            part['plugin'] = o['plugin']
        fl = [f for f in part['flags'] if f not in o.get('drop', [])]
        part['flags'] = fl + o.get('add', [])
    json.dump(c, open(D + '/cands/%s.json' % label, 'w'), indent=1)
    r = ex2tool.build_split(label, c)
    return dict(label=label, text_md5=r['text_md5'], sha256=r['sha256'][:16])


if __name__ == '__main__':
    specs = json.load(open(sys.argv[1]))
    for lab, ov in specs.items():
        if os.path.exists(D + '/builds/%s/s0/exchange2' % lab):
            continue
        try:
            print(json.dumps(make(lab, ov)), flush=True)
        except Exception as e:
            print(json.dumps(dict(label=lab, error=str(e)[:300])), flush=True)
