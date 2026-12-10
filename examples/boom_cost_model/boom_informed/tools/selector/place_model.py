#!/usr/bin/env python3
"""place_model.py PROF.json C3.ord [EXE]: [model] static I-cache conflict-overflow estimate of default vs C3 function order from a TEST-input rvfront profile (no SPEC material).
Cache: 64 sets x 8 ways x 64 B (assumed MegaBOOM L1I). line weight = TB execution count touching that 64-B line (profile 'lines', offsets relative to function start).
Overflow(layout) = sum over sets (sum of line weights in set - 8 largest line weights in set). Output: JSON with MPKI saving = (ov_default-ov_c3)/dyn_instr*1000.
Default layout = symbol addresses of EXE (prof['exe']). C3 layout = hot functions of c3.ord contiguous in that order (align 4), start = min default hot address + shift
(median over 8 shifts of 0..3584 B in 512 B steps; the C3 result has no unique base). Functions not in the ordering keep default addresses (cold, weight ~0 by construction: ord covers 99.999% of dyn instr)."""
import json, re, statistics, subprocess, sys
TC = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
SETS, WAYS, LINE = 64, 8, 64
prof, ordf = sys.argv[1], sys.argv[2]
P = json.load(open(prof)); exe = sys.argv[3] if len(sys.argv) > 3 else P['exe']
F = P['funcs']
addr = {}
for l in subprocess.run([TC + 'nm', '--defined-only', '-S', exe], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 4 and p[2] in 'tTwW': addr.setdefault(p[3], int(p[0], 16))
order = [m.group(1) for l in open(ordf) for m in [re.match(r'\s*\*\(\.text\.(.+)\)', l)] if m and not m.group(1).startswith('p6pad')]
hot = [f for f in order if f in F and f in addr]
dyn = P['total']
def overflow(base_of):
    sets = [dict() for _ in range(SETS)]
    for f, v in F.items():
        if f not in base_of: continue
        for ln, c in v['lines'].items():
            a = (base_of[f] + int(ln) * LINE) // LINE
            d = sets[a % SETS]; d[a] = d.get(a, 0) + c
    ov = 0
    for d in sets:
        w = sorted(d.values(), reverse=True)
        ov += sum(w[WAYS:])
    return ov
dflt = {f: addr[f] for f in F if f in addr}
ov_d = overflow(dflt)
res = []
b0 = min(addr[f] for f in hot) if hot else 0
for sh in range(0, 4096, 512):
    base = dict(dflt); a = b0 + sh
    for f in hot:
        base[f] = a; a += (F[f]['size'] + 3) & ~3
    res.append(overflow(base))
ov_c = statistics.median(res)
out = dict(prof=prof, nfunc=len(F), nhot=len(hot), dyn_instr=dyn, ov_default=ov_d, ov_c3_median=ov_c, ov_c3_min=min(res), ov_c3_max=max(res),
           mpki_default=ov_d / dyn * 1000, mpki_c3=ov_c / dyn * 1000, mpki_saving=(ov_d - ov_c) / dyn * 1000, src="model")
print(json.dumps(out))
