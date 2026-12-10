#!/usr/bin/env python3
"""rvs_wset: find the user pages a restored window touches (spike, commit log) so a checkpoint whose non-zero
footprint exceeds the RTL DRAM can be rebuilt with only its working set (rvs_build.py --only-pages).

usage: rvs_wset.py CKPT_DIR OUT_PAGES --stop-uins N [--spike PATH] [--file F ...]
Contains no SPEC material."""
import argparse, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_build


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('ckpt'); ap.add_argument('out')
    ap.add_argument('--stop-uins', type=int, required=True)
    ap.add_argument('--spike', default=os.environ.get('RVS_SPIKE_BIN', os.path.join(HERE, '..', 'spike', 'bin', 'spike')))
    ap.add_argument('--file', action='append')
    ap.add_argument('--stdin')
    ap.add_argument('--mem-mb', type=int, default=3072)
    a = ap.parse_args(argv)
    td = tempfile.mkdtemp(prefix='rvs_wset_', dir=os.path.dirname(os.path.abspath(a.out)))
    elf = os.path.join(td, 'big.elf')
    bargs = [a.ckpt, elf, '--stop-uins', str(a.stop_uins), '--tick', '50000', '--mem-mb', str(a.mem_mb)]
    for f in a.file or []:
        bargs += ['--file', f]
    if a.stdin:
        bargs += ['--stdin', a.stdin]
    import rvsample
    rvs_build.build(rvsample.rvs_build_args(bargs))
    pages = set()
    cmd = [a.spike, '--isa=rv64gc', '-m0x80000000:0x%x' % (a.mem_mb << 20), '-l', '--log-commits', elf]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
    for ln in p.stderr:
        if not ln.startswith('core'):
            continue
        t = ln.split()
        # "core 0: <priv> <pc> (<insn>) ... mem <addr> [value]"
        if len(t) < 4 or t[2] != '0':
            continue
        pages.add(int(t[3], 16) & ~4095)
        if 'mem' in t:
            i = t.index('mem')
            pages.add(int(t[i + 1], 16) & ~4095)
    p.wait()
    open(a.out, 'w').write(''.join('%x\n' % x for x in sorted(pages)))
    os.remove(elf); os.rmdir(td)
    print('wset %s: %d pages touched (%.1f MiB)' % (a.ckpt, len(pages), len(pages) * 4096 / 2**20))


if __name__ == '__main__':
    main()
