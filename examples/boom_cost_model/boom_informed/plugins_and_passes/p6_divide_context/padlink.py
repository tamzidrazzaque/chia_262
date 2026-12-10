#!/usr/bin/env python3
"""padlink.py: size-matched whole-TU layout control for compiler-variant A/B tests.

Problem: two compiler variants that change one function also change the size of its object file, which shifts every
function linked after it. That shift alone moves performance by ~1% on an OoO core (I$/fetch-block alignment), which
is as large as the effect under test. relink.py randomises the object order (seeds) but the variants still get
different layouts at each seed.

padlink.py links several ARMS at the same seeded object order and, after every object whose section sizes differ
between arms, inserts a pad object (never-executed c.nop / zero bytes) that brings each differing section up to the
maximum size over the arms. So at a given seed every byte outside the changed objects sits at the same address in
every arm; only the changed objects' contents differ. Seeds then randomise the absolute placement.

Usage: padlink.py SPEC.json SEED OUTDIR
  SPEC.json = {"ref": BUILD_DIR (its make.out gives the link line and object list),
               "exe_name": "...", "cc": PATH to the cross gcc (assembles pads), "cflags": [...],
               "arms": {name: {"dir": BUILD_DIR, "override": {obj: path}}}}
Writes OUTDIR/<arm>_s<SEED> and prints sha256; checks that all symbols outside the changed objects have identical
addresses across arms (exit 1 otherwise). Seed order is identical to relink.py (same shuffle of the same list).
Contains no benchmark material."""
import hashlib, json, os, random, shlex, subprocess, sys, tempfile

spec, seed, outdir = json.load(open(sys.argv[1])), int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(outdir, exist_ok=True)
cc = spec['cc']; pre = cc[:-3]  # ...-gcc -> ...-
link = None
for ln in open(os.path.join(spec['ref'], 'make.out')):
    t = shlex.split(ln)
    if '-o' in t and t[0].endswith(('g++', 'gcc', 'gfortran')) and sum(x.endswith('.o') for x in t) > 1 and '-c' not in t:
        if t[t.index('-o') + 1] == spec['exe_name']: link = t
pos = [i for i, x in enumerate(link) if x.endswith('.o')]
assert pos == list(range(pos[0], pos[-1] + 1)), 'objects not contiguous on the link line'
objs = [link[i] for i in pos]
order = list(objs)
if seed: random.Random(seed).shuffle(order)

def objpath(arm, o):
    a = spec['arms'][arm]
    return os.path.abspath(a.get('override', {}).get(o, os.path.join(a['dir'], o)))

def secsizes(p):
    out = subprocess.run([pre + 'size', '-A', p], capture_output=True, text=True, check=True).stdout
    d = {}
    for ln in out.splitlines()[2:]:
        f = ln.split()
        if len(f) >= 2 and f[1].isdigit() and not f[0].startswith(('.debug', '.comment', '.note', '.group', '.riscv.attr', 'Total')):
            d[f[0]] = d.get(f[0], 0) + int(f[1])
    return d

arms = list(spec['arms'])
pads = {}  # (arm, obj) -> {section: bytes}
changed = []
for o in objs:
    paths = {a: objpath(a, o) for a in arms}
    if len({hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in paths.values()}) == 1: continue
    changed.append(o)
    sz = {a: secsizes(p) for a, p in paths.items()}
    secs = set().union(*[set(s) for s in sz.values()])
    for a in arms:
        for s in secs:
            mx = max(z.get(s, 0) for z in sz.values()); d = mx - sz[a].get(s, 0)
            if d: pads.setdefault((a, o), {})[s] = d

tmp = tempfile.mkdtemp(prefix='padlink')
def mkpad(arm, o, secs):
    src = os.path.join(tmp, f'pad_{arm}_{o}.S')
    with open(src, 'w') as f:
        for s, n in sorted(secs.items()):
            if s.startswith('.text'):
                assert n % 2 == 0, (arm, o, s, n)
                f.write(f'.section {s},"ax",@progbits\n.p2align 1\n.fill {n // 2}, 2, 0x0001\n')  # c.nop
            elif s.startswith(('.sbss', '.bss')):
                f.write(f'.section {s},"aw",@nobits\n.p2align 0\n.zero {n}\n')
            elif s.startswith(('.data', '.sdata')):
                f.write(f'.section {s},"aw",@progbits\n.p2align 0\n.zero {n}\n')
            elif s == '.eh_frame':
                sys.exit(f'eh_frame size differs for {o}: not padded safely')
            else:
                f.write(f'.section {s},"a",@progbits\n.p2align 0\n.zero {n}\n')
    obj = src[:-2] + '.o'
    subprocess.run([cc] + spec.get('cflags', []) + ['-c', src, '-o', obj], check=True)
    return obj

res = {}
for a in arms:
    new = []
    for o in order:
        new.append(objpath(a, o))
        if (a, o) in pads: new.append(mkpad(a, o, pads[(a, o)]))
    l = link[:pos[0]] + new + link[pos[-1] + 1:]
    out = os.path.join(outdir, f'{a}_s{seed}')
    l[l.index('-o') + 1] = out
    subprocess.run(l, cwd=spec['arms'][a]['dir'], check=True)
    res[a] = out

# verification: symbol addresses defined outside the changed objects must be identical across arms
def syms(exe):
    out = subprocess.run([pre + 'nm', exe], capture_output=True, text=True, check=True).stdout
    return {f[2]: f[0] for f in (l.split() for l in out.splitlines()) if len(f) == 3}
inside = set()
for a in arms:
    for o in changed:
        out = subprocess.run([pre + 'nm', '--defined-only', objpath(a, o)], capture_output=True, text=True).stdout
        inside |= {l.split()[-1] for l in out.splitlines() if l.strip()}
ss = {a: syms(e) for a, e in res.items()}
ref = ss[arms[0]]; bad = 0
for a in arms[1:]:
    for k, v in ref.items():
        if k in inside: continue
        if ss[a].get(k) != v: bad += 1
for a, e in res.items():
    print(e, hashlib.sha256(open(e, 'rb').read()).hexdigest(), 'seed', seed, 'pads', {o: s for (aa, o), s in pads.items() if aa == a})
print('changed objects', changed, '| symbols outside them with differing address across arms:', bad)
sys.exit(1 if bad else 0)
