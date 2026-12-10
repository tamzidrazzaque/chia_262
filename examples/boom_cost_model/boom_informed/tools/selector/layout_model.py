#!/usr/bin/env python3
"""layout_model.py PROF.json EXE...: [model] I-cache overflow MPKI (same model as place_model.py: 64x8x64B, line weights = TEST-profile TB counts) computed from the ACTUAL symbol
addresses of each EXE (so pads/shifts are included). Used to test the placement model against measured F2 layouts (p6 xalancbmk). Prints JSON lines."""
import json, subprocess, sys
TC = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
SETS, WAYS, LINE = 64, 8, 64
P = json.load(open(sys.argv[1])); F = P['funcs']
for exe in sys.argv[2:]:
    addr = {}
    for l in subprocess.run([TC + 'nm', '--defined-only', '-S', exe], capture_output=True, text=True).stdout.splitlines():
        p = l.split()
        if len(p) == 4 and p[2] in 'tTwW': addr.setdefault(p[3], int(p[0], 16))
    sets = [dict() for _ in range(SETS)]; miss = 0
    for f, v in F.items():
        if f not in addr: miss += 1; continue
        for ln, c in v['lines'].items():
            a = (addr[f] + int(ln) * LINE) // LINE
            d = sets[a % SETS]; d[a] = d.get(a, 0) + c
    ov = sum(sum(sorted(d.values(), reverse=True)[WAYS:]) for d in sets)
    print(json.dumps(dict(exe=exe.split('/')[-1], overflow_mpki=ov / P['total'] * 1000, funcs_not_found=miss, src='model')))
