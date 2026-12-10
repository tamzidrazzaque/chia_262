#!/usr/bin/env python3
"""pcfunc.py EXE_A OUT_A.json EXE_B OUT_B.json : per-function conditional branches and model mispredicts from two p6bp outputs
(code/plugin/p6bp.c: MegaBOOM-geometry TAGE on the real branch stream, plus a 32KB/8-way/64B L1I model), A vs B. [model] + [qemu-icount].
No benchmark material."""
import json, subprocess, sys, bisect, collections
NM = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm'
def syms(exe):
    s = []
    for l in subprocess.run([NM, '-S', exe], capture_output=True, text=True).stdout.splitlines():
        p = l.split()
        if len(p) == 4 and p[2] in 'tTwW': s.append((int(p[0], 16), int(p[1], 16), p[3]))
    s.sort(); return s
def byfunc(exe, out):
    s = syms(exe); st = [x[0] for x in s]; d = json.load(open(out)); agg = collections.defaultdict(lambda: [0, 0])
    for pc, br, mis in d['pcs']:
        i = bisect.bisect_right(st, pc) - 1
        f = s[i][2] if i >= 0 and pc < s[i][0] + max(s[i][1], 1) else '?'
        agg[f][0] += br; agg[f][1] += mis
    return d, agg
dA, a = byfunc(sys.argv[1], sys.argv[2]); dB, b = byfunc(sys.argv[3], sys.argv[4])
print('insns A %.4e B %.4e | br %.4e %.4e | mis %.4e %.4e (%+.2f%%) | mis/ki %.2f %.2f | L1I miss/ki %.4f %.4f' % (
    dA['insns'], dB['insns'], dA['br'], dB['br'], dA['mis'][0], dB['mis'][0], 100 * (dB['mis'][0] / dA['mis'][0] - 1),
    1e3 * dA['mis'][0] / dA['insns'], 1e3 * dB['mis'][0] / dB['insns'], 1e3 * dA['icache'][1] / dA['insns'], 1e3 * dB['icache'][1] / dB['insns']))
fs = sorted(set(a) | set(b), key=lambda f: -abs(b[f][1] - a[f][1]))
print('%-28s %12s %12s %12s %12s %12s' % ('function', 'br A', 'br B', 'mis A', 'mis B', 'dmis'))
for f in fs[:15]: print('%-28s %12d %12d %12d %12d %+12d' % (f[:28], a[f][0], b[f][0], a[f][1], b[f][1], b[f][1] - a[f][1]))
