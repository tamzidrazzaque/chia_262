#!/usr/bin/env python3
"""rvs_staticmix: static instruction / conditional-branch / set-compare counts of functions in a RISC-V ELF.
usage: rvs_staticmix.py ELF REGEX [REGEX...]   (objdump from RVS_OBJDUMP)  -> [static-asm]. No SPEC material."""
import os, re, subprocess, sys, collections
OBJ = os.environ.get('RVS_OBJDUMP', '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump')
CB = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}
SC = {'slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez', 'sltz', 'sgtz'}
def mix(elf):
    out = collections.defaultdict(collections.Counter); f = None
    for ln in subprocess.run([OBJ, '-d', '--no-show-raw-insn', elf], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'^[0-9a-f]+ <(.+)>:', ln)
        if m: f = m.group(1); continue
        m = re.match(r'^\s+[0-9a-f]+:\s+(\S+)', ln)
        if m and f:
            op = m.group(1); c = out[f]; c['insn'] += 1
            if op in CB: c['condbr'] += 1
            if op in SC: c['setcc'] += 1
    return out
if __name__ == '__main__':
    mx = mix(sys.argv[1])
    for rx in sys.argv[2:]:
        t = collections.Counter()
        for f, c in mx.items():
            if re.search(rx, f): t.update(c)
        print('%-40s insn %6d condbr %5d setcc %4d  [static-asm]' % (rx, t['insn'], t['condbr'], t['setcc']))
