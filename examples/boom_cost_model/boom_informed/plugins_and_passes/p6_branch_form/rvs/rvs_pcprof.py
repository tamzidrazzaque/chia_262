#!/usr/bin/env python3
"""rvs_pcprof: function profile of the measured part of a restore window (functional, spike commit log).

usage: rvs_pcprof.py RESTORE_ELF EXE --warm W --len M [--top 8] [--spike PATH]
Runs the restore ELF on spike with --log-commits, counts the U-mode instructions numbered [W, W+M) after the
restore, and maps their PCs to the program's function symbols (nm of EXE). Used to check that matched windows
of two binaries cover the same program work, and to see which code a window measures. Labels: [qemu-functional]-
equivalent (functional ISS, no timing). Contains no SPEC material."""
import argparse, bisect, collections, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def symbols(exe):
    nm = os.environ.get('RVS_NM', 'riscv64-unknown-linux-gnu-nm')
    out = subprocess.run([nm, '-n', exe], capture_output=True, text=True).stdout
    s = []
    for ln in out.splitlines():
        t = ln.split()
        if len(t) == 3 and t[1] in 'tTwW':
            s.append((int(t[0], 16), t[2]))
    s.sort()
    return [a for a, _ in s], [n for _, n in s]


def iclass(op):
    """coarse class of an instruction word: br, jal, jalr, ld, st, mul, div, fp, alu"""
    if op & 3 != 3:   # compressed
        q, f3 = op & 3, (op >> 13) & 7
        if q == 1 and f3 in (6, 7): return 'br'
        if q == 1 and f3 == 5: return 'jal'
        if q == 2 and f3 == 4 and ((op >> 2) & 31) == 0 and ((op >> 7) & 31): return 'jalr'
        if (q == 0 and f3 in (1, 2, 3)) or (q == 2 and f3 in (1, 2, 3)): return 'ld'
        if (q == 0 and f3 in (5, 6, 7)) or (q == 2 and f3 in (5, 6, 7)): return 'st'
        return 'alu'
    o = op & 0x7f
    if o == 0x63: return 'br'
    if o == 0x6f: return 'jal'
    if o == 0x67: return 'jalr'
    if o in (0x03, 0x07): return 'ld'
    if o in (0x23, 0x27): return 'st'
    if o in (0x33, 0x3b) and (op >> 25) == 1: return 'div' if (op >> 12) & 7 >= 4 else 'mul'
    if o in (0x53, 0x43, 0x47, 0x4b, 0x4f): return 'fp'
    return 'alu'


def profile(elf, exe, warm, length, spike=None, mem_mb=256, mix=None):
    spike = spike or os.environ.get('RVS_SPIKE_BIN', os.path.join(HERE, '..', 'spike', 'bin', 'spike'))
    addrs, names = symbols(exe)
    cmd = [spike, '--isa=rv64gc', '-m0x80000000:0x%x' % (mem_mb << 20), '-l', '--log-commits', elf]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
    n = 0; cnt = collections.Counter(); prev = None
    for ln in p.stderr:
        if not ln.startswith('core'):
            continue
        t = ln.split()
        if len(t) < 4 or t[2] != '0':   # U-mode commits only
            continue
        if n >= warm:
            pc = int(t[3], 16)
            if mix is not None:
                op = int(t[4].strip('()'), 16)
                if prev is not None:   # previous branch taken iff this pc != its fall-through
                    mix['br_taken'] += pc != prev
                    prev = None
                c = iclass(op); mix[c] += 1
                if c == 'br':
                    prev = pc + (2 if op & 3 != 3 else 4)
            i = bisect.bisect_right(addrs, pc) - 1
            cnt[names[i] if i >= 0 else '?'] += 1
        n += 1
        if n >= warm + length:
            p.kill(); break
    p.wait()
    return cnt, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('elf'); ap.add_argument('exe')
    ap.add_argument('--warm', type=int, required=True); ap.add_argument('--len', type=int, required=True)
    ap.add_argument('--top', type=int, default=8); ap.add_argument('--spike')
    ap.add_argument('--mix', action='store_true', help='also report the instruction-class mix and taken-branch rate')
    a = ap.parse_args()
    mix = collections.Counter() if a.mix else None
    cnt, n = profile(a.elf, a.exe, a.warm, a.len, a.spike, mix=mix)
    tot = sum(cnt.values()) or 1
    print('%s: %d U-insns counted' % (os.path.basename(a.elf), tot))
    for f, c in cnt.most_common(a.top):
        print('  %6.2f%%  %s' % (100.0 * c / tot, f))
    if mix:
        print('  mix: ' + ' '.join('%s=%.2f%%' % (k, 100.0 * mix[k] / tot) for k in
                                   ('br', 'jal', 'jalr', 'ld', 'st', 'mul', 'div', 'fp', 'alu')) +
              '  taken/br=%.3f' % (mix['br_taken'] / max(1, mix['br'])))


if __name__ == '__main__':
    main()
