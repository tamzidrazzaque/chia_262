#!/usr/bin/env python3
"""pcmap.py ELF SITES OUT: map each conditional-branch PC of ELF to the bform site id carried as its DWARF discriminator
(ids >= 65536). Uses llvm-dwarfdump --debug-line and objdump -d. Writes 'pc_hex id' lines; prints coverage."""
import sys, subprocess, re, bisect
elf, sites, out = sys.argv[1:4]
T = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump'
rows = []
for l in subprocess.run(['llvm-dwarfdump-18', '--debug-line', elf], capture_output=True, text=True).stdout.splitlines():
    m = re.match(r'^0x([0-9a-f]+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*(.*)$', l)
    if m: rows.append((int(m.group(1), 16), int(m.group(6)), 'end_sequence' in m.group(8)))
rows.sort(key=lambda r: (r[0], not r[2]))  # at equal address an end_sequence sorts first (the next sequence starts there)
addrs = [r[0] for r in rows]
ids = set(int(l.split()[0]) for l in open(sites))
br = re.compile(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4,8}\s+)?(beq|bne|blt|bge|bltu|bgeu|beqz|bnez|bltz|bgez|blez|bgtz|bgt|ble|bgtu|bleu|c\.beqz|c\.bnez)\s')
n = hit = 0; o = open(out, 'w')
for l in subprocess.run([T, '-d', elf], capture_output=True, text=True).stdout.splitlines():
    m = br.match(l)
    if not m: continue
    pc = int(m.group(1), 16); n += 1
    i = bisect.bisect_right(addrs, pc) - 1
    # last row at or before pc (rows at the same address: take the last non-end one)
    if i >= 0 and not rows[i][2] and rows[i][1] in ids: o.write('%x %d\n' % (pc, rows[i][1])); hit += 1
print('%s: %d cond branches, %d mapped to sites (%.1f%%), %d sites in table' % (elf, n, hit, 100.0 * hit / max(n, 1), len(ids)))
