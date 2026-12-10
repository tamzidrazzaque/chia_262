#!/usr/bin/env python3
"""jalr_kinds.py EXE TAB : split rvfront per-PC JALR executions/mispredicts into unrelaxed direct calls (auipc ra/t1 +
jalr: callee > +-1 MiB away, linker could not relax to jal) vs true indirect (virtual call, function pointer, switch). [model]"""
import sys, subprocess
exe, tab = sys.argv[1], sys.argv[2]
OD = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump'
J = {}
for l in open(tab):
    p = l.split()
    if p[0] == 'J': J[int(p[1], 16)] = (int(p[2]), int(p[3]))
# disassemble whole text once, record insn before each jalr
prev = None; kind = {}
out = subprocess.run([OD, '-d', '--no-show-raw-insn', '-j', '.text', exe], capture_output=True, text=True).stdout
for l in out.splitlines():
    p = l.strip().split(None, 2)
    if len(p) < 2 or not p[0].endswith(':'): continue
    try: a = int(p[0][:-1], 16)
    except ValueError: continue
    ins = p[1]; ops = p[2] if len(p) > 2 else ''
    if a in J: kind[a] = 'unrelaxed_call' if (prev and prev[0] == 'auipc') else 'indirect'
    prev = (ins, ops)
agg = {}
for a, (ex, mp) in J.items():
    k = kind.get(a, '?'); e = agg.setdefault(k, [0, 0, 0]); e[0] += ex; e[1] += mp; e[2] += 1
for k, (ex, mp, n) in sorted(agg.items()): print('%-15s sites %5d execs %10d mispredicts %10d (%.1f%%)' % (k, n, ex, mp, 100.0 * mp / max(ex, 1)))
