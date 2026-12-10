#!/usr/bin/env python3
"""build.py BENCH LABEL --mode prof|use|log [--dec FILE] [--default N] [--jobs J] [--ref DIR]

Rebuild one benchmark with the P6 compiler by replaying the compile lines of a finished reference build (make*.out).
Objects are cached by (TU, effective per-loop decisions of the candidates in that TU), so variants whose decisions agree in a TU
share the byte-identical object. Candidate keys per TU come from the prof build's P6_LOG output. No benchmark material.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, shlex, shutil, subprocess, sys
P = '/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll'
REF = '/scratch/trazzaque/SLICE/boom-research/p5-combined/private/spec-out/pFss/benchspec/CPU/%s/build/build_base_pFss.0000'
OLDCC = '/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/bin/'
NEWCC = P + '/compilers/Ptu/bin/'
ap = argparse.ArgumentParser()
ap.add_argument('bench'); ap.add_argument('label'); ap.add_argument('--mode', default='use')
ap.add_argument('--dec'); ap.add_argument('--default', type=int, default=0); ap.add_argument('--jobs', type=int, default=3)
ap.add_argument('--extra', default='')
a = ap.parse_args()
b = a.bench; src = REF % b
mk = os.path.join(src, 'make.x264_r.out' if b.startswith('525') else 'make.out')
lines = [l.strip() for l in open(mk, errors='replace') if l.startswith(OLDCC)]
comp, link = [], None
for l in lines:
    t = [x for x in shlex.split(l) if x != '-g']
    t[0] = t[0].replace(OLDCC, NEWCC)
    (comp.append(t) if '-c' in t else None)
    if '-c' not in t: link = t
farm = '%s/private/farm/%s' % (P, b)
if not os.path.isdir(farm):
    os.makedirs(farm)
    for dp, dn, fn in os.walk(src):
        rel = os.path.relpath(dp, src); os.makedirs(os.path.join(farm, rel), exist_ok=True)
        for f in fn:
            if not (f.endswith('.o') or f.endswith('.out') or f.endswith('.yuv') or '_base' in f):
                os.symlink(os.path.join(dp, f), os.path.join(farm, rel, f))
    for e in (src,):
        pass
out = '%s/private/build/%s/%s' % (P, b, a.label); os.makedirs(out, exist_ok=True)
cache = '%s/private/objcache/%s' % (P, b); os.makedirs(cache, exist_ok=True)
keysf = '%s/private/keys/%s.json' % (P, b); os.makedirs(os.path.dirname(keysf), exist_ok=True)
keys = json.load(open(keysf)) if os.path.exists(keysf) else {}
dec = {}
if a.dec:
    for l in open(a.dec):
        k, v = l.split(); dec[k] = int(v)
env = dict(os.environ, P6_LOG='1'); env.pop('P6_MODE', None)
if a.mode != 'none': env['P6_MODE'] = a.mode
if a.mode == 'use':
    env['P6_DEFAULT'] = str(a.default)
    if a.dec: env['P6_DEC'] = os.path.abspath(a.dec)

def one(t):
    o = t[t.index('-o') + 1]
    if a.mode == 'use' and o in keys:
        eff = sorted((k, min(dec.get(k, a.default), g) if dec.get(k, a.default) > 1 else 1) for k, g in keys[o])
        tag = 'u' + hashlib.sha1(json.dumps(eff).encode()).hexdigest()[:16]
    elif a.mode == 'use':
        sys.exit('no keys for ' + o)
    else:
        tag = a.mode
    tag += hashlib.sha1(a.extra.encode()).hexdigest()[:6] if a.extra else ''
    cp = os.path.join(cache, o.replace('/', '__') + '.' + tag + '.o'); log = cp + '.log'
    if not os.path.exists(cp):
        tt = list(t); tt[tt.index('-o') + 1] = cp + '.tmp.o'
        if a.extra: tt += shlex.split(a.extra)
        r = subprocess.run(['nice', '-n', '15'] + tt, cwd=farm, env=env, stderr=subprocess.PIPE, text=True, errors='replace')
        open(log, 'w').write(r.stderr)
        if r.returncode: print(r.stderr[-2000:]); raise SystemExit('compile failed ' + o)
        os.rename(cp + '.tmp.o', cp)
    return o, cp
with cf.ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(one, comp))
if a.mode in ('prof', 'log'):
    for o, cp in res.items():
        ks = {}
        for l in open(cp + '.log'):
            m = re.match(r'p6 (\S+) insns \d+ gcc (\d+) -> ', l)
            if m: ks[m.group(1)] = max(int(m.group(2)), ks.get(m.group(1), 0))
        keys[o] = sorted(ks.items())
    json.dump(keys, open(keysf, 'w'))
exe = os.path.join(out, b.split('.')[1] + '.' + a.label)
lt = [res.get(x, x) for x in link]; lt[lt.index('-o') + 1] = exe
r = subprocess.run(['nice', '-n', '15'] + lt, cwd=farm, env=env, stderr=subprocess.PIPE, text=True, errors='replace')
if r.returncode: print(r.stderr[-3000:]); sys.exit('link failed')
open(os.path.join(out, 'link.json'), 'w').write(json.dumps(lt))
print('built', exe, hashlib.sha256(open(exe, 'rb').read()).hexdigest()[:16], 'objs', len(res))
