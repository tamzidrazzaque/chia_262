#!/usr/bin/env python3
"""dcsearch.py KEYMAP BDPROF_DUMP TRACE... [--top N] [--rounds R] [--mode both|prog|hw] [--out DECIDE]
Chooses a per-site division strategy.  Inputs: per-site value profile (bdprof: q0 share, top divisor values), the key->PC map,
and dcsim (trace-driven MegaBOOM model with RTL-derived divider/FP-divider occupancy) for the context (exposure, unit contention,
guard predictability).  mode=both: coordinate descent over {keep, guard, spec:V, fdiv and combinations} minimising modelled cycles.
mode=prog: GCC value-prof rules only (divmod_fixed_value top>=50%, mod_subtract unsigned-mod q0+q1>=50%), no hardware model.
mode=hw: profile-free hardware rule (quotient-0 guard on every runtime-divisor site; p3 'divstatic').  Writes a boom_divctx
decision file and prints the model's predicted cycle ratio over the trace bursts [model].  No SPEC material."""
import sys, subprocess, argparse, os
ap = argparse.ArgumentParser(); ap.add_argument('keymap'); ap.add_argument('bdp'); ap.add_argument('traces', nargs='+')
ap.add_argument('--top', type=int, default=8); ap.add_argument('--rounds', type=int, default=2); ap.add_argument('--mode', default='both')
ap.add_argument('--out'); ap.add_argument('--warm', default='500'); ap.add_argument('--nofdiv', action='store_true'); ap.add_argument('--hwonly', action='store_true'); ap.add_argument('--extra', default='')
A = ap.parse_args()
SIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dcsim')
km = {}
for l in open(A.keymap):
    p = l.rstrip('\n').split('\t')
    if p[1] != '-': km[p[0]] = p[1].split(',')
prof = {}
for l in open(A.bdp):
    p = l.rstrip('\n').split('\t')
    if len(p) < 15: continue
    n = int(p[2]); top = {}
    if p[13] != '-':
        for kv in p[13].split(','): v, c = kv.rsplit(':', 1); top[int(v)] = int(c)
    prof[p[0]] = dict(n=n, lat=int(p[3]), q0=int(p[4]) / max(1, n), q1=int(p[5]) / max(1, n), flags=int(p[1]), top=top)
import re
def pinfo(k): f = k.split('|'); return f[1], int(f[0].split(':')[1]), f[3]
pairs = set()
for k in prof:
    fn, ln, op = pinfo(k)
    if 'rem' in op and any(pinfo(j)[0] == fn and abs(pinfo(j)[1] - ln) <= 3 and 'div' in pinfo(j)[2] and pinfo(j)[2][-2:] == op[-2:] for j in prof): pairs.add(k)
sites = sorted([k for k in prof if k in km and not prof[k]['flags'] & 4], key=lambda k: -prof[k]['lat'])[:A.top]
def run(cfgs):
    s = '|'.join(';'.join('%s=%s' % (pc, st) for k, st in c.items() if st != 'keep' for pc in km[k]) or '0=keep' for c in cfgs)
    o = subprocess.run([SIM] + A.traces + ['warm=' + A.warm, 'sites=' + s] + ([A.extra] if A.extra else []), capture_output=True, text=True).stdout.splitlines()
    base = float(o[0].split('cycles ')[1].split()[0]); global DPD; DPD = [float(l.split('dcyc_per_div ')[1].split()[0]) for l in o[1:]]
    return base, [float(l.split(' ratio ')[1].split()[0]) for l in o[1:]]
def cands(k):
    P = prof[k]; c = ['keep']; top = max(P['top'].items(), key=lambda kv: kv[1]) if P['top'] else (0, 0)
    w32 = k.endswith('32'); g = P['q0'] >= 0.005; sp = top[1] >= 0.2 * P['n'] and top[0] > 0
    sv = 'spec:%d' % top[0]
    if A.hwonly: sp = False; g = True   # no value profile: guard is profile-free, spec needs values
    if g: c.append('guard')
    if sp: c.append(sv)
    if sp and g: c.append(sv + '+guard')
    if k in pairs: c.append('dm')
    if w32 and not A.nofdiv:
        c.append('fdiv')
        if g: c.append('guard+fdiv')
        if sp: c.append(sv + '+fdiv')
        if sp and g: c.append(sv + '+guard+fdiv')
    return c
dec = {k: 'keep' for k in sites}
if A.mode == 'prog':
    for k in sites:
        P = prof[k]; top = max(P['top'].items(), key=lambda kv: kv[1]) if P['top'] else (0, 0); uns_mod = k.endswith(('urem32', 'urem64'))
        if top[1] * 2 >= P['n'] and top[0] > 0: dec[k] = 'spec:%d' % top[0]
        elif uns_mod and P['q0'] + P['q1'] >= 0.5: dec[k] = 'guard'
elif A.mode == 'hw':
    for k in sites: dec[k] = 'dm' if k in pairs else 'guard'   # = boom_divctx default=guard divmod=1
else:
    for r in range(A.rounds):
        ch = False
        for k in sites:
            cs = cands(k); trial = [{**dec, k: c} for c in cs]; base, rs = run(trial)
            b = min(range(len(cs)), key=lambda i: rs[i])
            print('round %d %-60s %s' % (r, k[:60], '  '.join('%s=%.4f' % (cs[i], rs[i]) for i in range(len(cs)))), flush=True)
            if cs[b] != dec[k] and rs[b] < rs[cs.index(dec[k])] - 1e-4: dec[k] = cs[b]; ch = True
        if not ch: break
base, rs = run([dec, {k: 'keep' for k in sites}])
print('PREDICTED mode=%s ratio %.4f over trace bursts, %.3f cycles per hot divide [model]' % (A.mode, rs[0], DPD[0]))
for k in sites: print('  %-64s %-24s n=%d q0=%.3f' % (k[:64], dec[k], prof[k]['n'], prof[k]['q0']))
def pst(k, st):
    P = prof[k]; out = []
    top = max(P['top'].items(), key=lambda kv: kv[1]) if P['top'] else (0, 1)
    for t in st.split('+'):
        if t == 'dm': out.append('dm')
        elif t == 'guard': out.append('guard:%.3f' % max(0.01, min(0.99, P['q0'])))
        elif t.startswith('spec:'): out.append('%s:%.3f' % (t, max(0.01, min(0.99, top[1] / max(1, P['n'])))))
        else: out.append(t)
    return ','.join(out)
if A.out:
    with open(A.out, 'w') as f:
        f.write('# boom_divctx decisions mode=%s predicted %.4f over bursts, dcyc_per_hotdiv %.3f [model]\n' % (A.mode, rs[0], DPD[0]))
        for k in sites:
            if dec[k] != 'keep': f.write('%s\t%s\n' % (k, pst(k, dec[k])))
