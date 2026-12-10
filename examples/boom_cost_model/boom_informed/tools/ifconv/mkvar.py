#!/usr/bin/env python3
"""mkvar.py VARIANT [seed]: single-TU build of a p10 variant (stock GCC 15.1 S compiler), optional GCC FDO (profile = TEST input, measured on TRAIN).
Variant 'NAME_fdo' = variant NAME + FDO. Prints JSON (exe, text_md5, sha256, image_sha). No SPEC material in this file."""
import sys, os, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ex2tool as X, variants as VV
def make(name, seed=0):
    fdo = name.endswith('_fdo'); base = name[:-4] if fdo else name
    c = VV.V[base]; fl = list(c.get('flags', [])); pl = c.get('plugin', 'none')
    label = name
    if fdo:
        prof = os.path.join(X.BULK, 'prof', name); shutil.rmtree(prof, ignore_errors=True); os.makedirs(prof)
        g = X.build(name + '_gen', 'S', fl + ['-fprofile-generate=' + prof, '-fprofile-update=single'], pl, 0)
        v = X.validate(g['exe'], 'test', icount=False)
        if not v['ok']: raise SystemExit('instrumented binary failed test: %s' % v)
        if not any(f.endswith('.gcda') for _, _, fs in os.walk(prof) for f in fs): raise SystemExit('no gcda')
        fl = fl + ['-fprofile-use=' + prof, '-fprofile-partial-training', '-Wno-missing-profile']
    r = X.build(label, 'S', fl, pl, seed)
    r['image_sha'] = X.image_sha(r['exe']); r['variant'] = name; r['seed'] = seed
    return r
if __name__ == '__main__':
    r = make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0); print(json.dumps(r))
