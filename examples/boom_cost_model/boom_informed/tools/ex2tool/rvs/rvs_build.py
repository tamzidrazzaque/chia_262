#!/usr/bin/env python3
"""rvs_build: turn an rvckpt checkpoint (meta.txt + pages.bin) into a bare-metal restore ELF for the chipyard
RTL simulator (+loadmem).  The ELF holds the restore stub at 0x80000000, a config block at 0x80400000, an Sv39
page table mapping every non-zero checkpoint page, embedded input-file windows, and leaves the rest of DRAM as
the demand-zero page pool.  Contains no SPEC material."""
import argparse, os, struct, sys

PG = 4096
CFG_PA = 0x80400000
C = dict(MAGIC=0, PC=1, FCSR=2, SATP=3, X=4)
C['F'] = C['X'] + 32
names = ['POOL_LO', 'POOL_HI', 'NREG', 'REG_PA', 'NFILE', 'FILE_PA', 'BRK_LO', 'BRK_HI', 'MMAP_NEXT', 'STOP_UINS',
         'TICK', 'MAXCYC', 'MEM_END', 'FLAGS', 'ICOUNT', 'RTC_RATIO', 'CAPTURE', 'WARM_UINS', 'NEXCL', 'EXCL_PA', 'MEAS_UINS']
for i, n in enumerate(names):
    C[n] = C['F'] + 32 + i
F_NW = 9
MAGIC = 0x31544b4353565352


def read_elf(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'\x7fELF' and d[4] == 2
    e_phoff, e_shoff = struct.unpack_from('<QQ', d, 0x20)
    e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHHHH', d, 0x36)
    segs = []
    for i in range(e_phnum):
        p_type, p_flags, p_off, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', d, e_phoff + i * e_phentsize)
        if p_type == 1:
            segs.append((p_paddr, d[p_off:p_off + p_filesz], p_memsz, p_flags))
    syms = {}
    secs = [struct.unpack_from('<IIQQQQIIQQ', d, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    for s in secs:
        if s[1] == 2:  # SHT_SYMTAB
            strtab = secs[s[6]]
            for k in range(s[5] // 24):
                st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', d, s[4] + k * 24)
                nm = d[strtab[4] + st_name:d.index(b'\0', strtab[4] + st_name)].decode()
                if nm:
                    syms[nm] = st_value
    return segs, syms


def write_elf(path, segs, syms, entry):
    """segs: list of (paddr, data(bytes), memsz, flags)."""
    ph = b''
    off = 64 + 56 * len(segs)
    off = (off + PG - 1) & ~(PG - 1)
    body = []
    for (pa, data, memsz, flags) in segs:
        ph += struct.pack('<IIQQQQQQ', 1, flags, off, pa, pa, len(data), memsz, PG)
        body.append((off, data))
        off += (len(data) + PG - 1) & ~(PG - 1)
    # symtab + strtab + shstrtab
    strtab = b'\0'
    symtab = b'\0' * 24
    for nm, v in syms.items():
        symtab += struct.pack('<IBBHQQ', len(strtab), 0x10, 0, 0xfff1, v, 8)
        strtab += nm.encode() + b'\0'
    shstr = b'\0.symtab\0.strtab\0.shstrtab\0'
    sym_off = off; off += len(symtab)
    str_off = off; off += len(strtab)
    shs_off = off; off += len(shstr)
    off = (off + 7) & ~7
    sh_off = off
    sh = b'\0' * 64
    sh += struct.pack('<IIQQQQIIQQ', 1, 2, 0, 0, sym_off, len(symtab), 2, 1, 8, 24)
    sh += struct.pack('<IIQQQQIIQQ', 9, 3, 0, 0, str_off, len(strtab), 0, 0, 1, 0)
    sh += struct.pack('<IIQQQQIIQQ', 17, 3, 0, 0, shs_off, len(shstr), 0, 0, 1, 0)
    hdr = b'\x7fELF' + bytes([2, 1, 1, 0]) + b'\0' * 8
    hdr += struct.pack('<HHIQQQIHHHHHH', 2, 243, 1, entry, 64, sh_off, 5, 64, 56, len(segs), 64, 4, 3)
    with open(path, 'wb') as f:
        f.write(hdr); f.write(ph)
        for (o, data) in body:
            f.seek(o); f.write(data)
        f.seek(sym_off); f.write(symtab); f.write(strtab); f.write(shstr)
        f.seek(sh_off); f.write(sh)


def parse_meta(path):
    m = {'x': [0] * 32, 'f': [0] * 32, 'regions': [], 'fds': []}
    for ln in open(path):
        t = ln.split()
        if not t:
            continue
        k = t[0]
        if k in ('icount', 'pages_nonzero', 'pages_zero', 'pages_unmapped'):
            m[k] = int(t[1])
        elif k in ('pc', 'fcsr', 'envpc', 'tbpc'):
            m[k] = int(t[1], 16)
        elif k[0] in 'xf' and k[1:].isdigit():
            m[k[0]][int(k[1:])] = int(t[1], 16)
        elif k == 'brk':
            m['brk'] = (int(t[1], 16), int(t[2], 16))
        elif k == 'region':
            m['regions'].append((t[1], int(t[2], 16), int(t[3], 16)))
        elif k == 'fd':
            m['fds'].append((int(t[1]), int(t[2], 16), int(t[3]), ' '.join(t[4:])))
        elif k == 'TRUNCATED':
            m['truncated'] = True
    return m


class Phys:
    def __init__(self, base):
        self.base = base
        self.buf = bytearray()

    def alloc(self, n, align=PG):
        cur = self.base + len(self.buf)
        pad = (-cur) % align
        self.buf += b'\0' * (pad + n)
        return cur + pad

    def write(self, pa, data):
        o = pa - self.base
        self.buf[o:o + len(data)] = data

    def w64(self, pa, v):
        self.write(pa, struct.pack('<Q', v & 0xffffffffffffffff))

    def r64(self, pa):
        o = pa - self.base
        return struct.unpack_from('<Q', self.buf, o)[0]


def build(args):
    stub_segs, stub_syms = read_elf(args.stub)
    meta = parse_meta(os.path.join(args.ckpt, 'meta.txt'))
    if meta.get('truncated'):
        sys.exit('checkpoint truncated (too many pages)')
    ph = Phys(CFG_PA)
    cfg = ph.alloc(PG)
    root = ph.alloc(PG)

    def map_page(va, pa):
        t = root
        for lvl in (2, 1):
            idx = (va >> (12 + 9 * lvl)) & 511
            e = ph.r64(t + 8 * idx)
            if not e & 1:
                np = ph.alloc(PG)
                ph.w64(t + 8 * idx, ((np >> 12) << 10) | 1)
                e = ph.r64(t + 8 * idx)
            t = (e >> 10) << 12
        ph.w64(t + 8 * ((va >> 12) & 511), ((pa >> 12) << 10) | 0xdf)  # V R W X U A D (no G)

    npages = 0
    only = None
    if args.only_pages:
        only = set(int(x, 16) for x in open(args.only_pages).read().split())
    excluded = []
    with open(os.path.join(args.ckpt, 'pages.bin'), 'rb') as f:
        while True:
            h = f.read(8)
            if len(h) < 8:
                break
            va = struct.unpack('<Q', h)[0]
            data = f.read(PG)
            if only is not None and va not in only:
                excluded.append(va)
                continue
            if va >= 1 << 38:
                sys.exit('VA 0x%x outside Sv39 user range: run QEMU with -R 0x4000000000' % va)
            pa = ph.alloc(PG)
            ph.write(pa, data)
            map_page(va, pa)
            npages += 1
    # regions (valid demand-zero areas)
    regs = [(lo, hi) for (k, lo, hi) in meta['regions']]
    reg_pa = ph.alloc(16 * max(1, len(regs)), 8)
    for i, (lo, hi) in enumerate(regs):
        ph.w64(reg_pa + 16 * i, lo); ph.w64(reg_pa + 16 * i + 8, hi)
    # files: open read fds from the checkpoint + extra files that may be opened later
    ents = []
    for (fd, flags, pos, path) in meta['fds']:
        ents.append(dict(fd=fd, flags=flags, pos=pos, path=path, open=1))
    if args.stdin:
        ents.append(dict(fd=0, flags=0, pos=args.stdin_pos, path=args.stdin, open=1))
    for p in args.file or []:
        ents.append(dict(fd=0, flags=0, pos=0, path=p, open=0))
    file_pa = ph.alloc(8 * F_NW * max(1, len(ents)), 8)
    embedded = 0
    for i, e in enumerate(ents):
        size = 0; base = 0; data = b''
        if (e['flags'] & 3) == 0 and os.path.isfile(e['path']):
            size = os.path.getsize(e['path'])
            lim = args.file_window << 20
            base = 0 if size <= lim else max(0, e['pos'] - (1 << 20))
            with open(e['path'], 'rb') as fh:
                fh.seek(base); data = fh.read(lim)
        dpa = ph.alloc(max(len(data), 1), PG)
        ph.write(dpa, data)
        embedded += len(data)
        nm = os.path.basename(e['path']).encode() + b'\0'
        npa = ph.alloc(len(nm), 8); ph.write(npa, nm)
        vals = [e['fd'], dpa, len(data), base, e['pos'], e['flags'], size, npa, e['open']]
        for k, v in enumerate(vals):
            ph.w64(file_pa + 8 * (F_NW * i + k), v)
    excl_pa = ph.alloc(8 * max(1, len(excluded)), 8)
    for i, va in enumerate(sorted(excluded)):
        ph.w64(excl_pa + 8 * i, va)
    used_end = ph.alloc(0, PG)
    mem_end = 0x80000000 + (args.mem_mb << 20)
    if used_end + (4 << 20) > mem_end:
        sys.exit('image (%d MiB) does not fit in %d MiB DRAM' % ((used_end - 0x80000000) >> 20, args.mem_mb))
    # mmap_next: below the lowest mmap/stack region
    lows = [lo for (k, lo, hi) in meta['regions'] if k in ('mmap', 'stack')]
    mmap_next = (min(lows) if lows else 0x2000000000) - 0x100000
    brk_lo, brk_hi = meta.get('brk', (0, 0))
    if brk_hi == 0:  # no brk() yet: the kernel/QEMU initial break is the page-aligned end of the ELF image
        brk_lo = brk_hi = max(hi for (k, lo, hi) in meta['regions'] if k == 'elf')
    vals = {
        'MAGIC': MAGIC, 'PC': meta['pc'], 'FCSR': meta['fcsr'], 'SATP': (8 << 60) | (root >> 12),
        'POOL_LO': used_end, 'POOL_HI': mem_end, 'NREG': len(regs), 'REG_PA': reg_pa, 'NFILE': len(ents),
        'FILE_PA': file_pa, 'BRK_LO': brk_lo, 'BRK_HI': brk_hi, 'MMAP_NEXT': mmap_next,
        'STOP_UINS': args.stop_uins, 'TICK': args.tick, 'MAXCYC': args.max_ucycles, 'MEM_END': mem_end, 'FLAGS': 0,
        'ICOUNT': meta['icount'], 'RTC_RATIO': args.rtc_ratio, 'CAPTURE': args.capture, 'WARM_UINS': args.warm_uins, 'MEAS_UINS': args.meas_uins,
        'NEXCL': len(excluded), 'EXCL_PA': excl_pa,
    }
    for k, v in vals.items():
        ph.w64(cfg + 8 * C[k], v)
    for i in range(32):
        ph.w64(cfg + 8 * (C['X'] + i), meta['x'][i] if i else 0)
        ph.w64(cfg + 8 * (C['F'] + i), meta['f'][i])
    segs = [s for s in stub_segs] + [(CFG_PA, bytes(ph.buf), len(ph.buf), 6)]
    syms = {k: stub_syms[k] for k in ('tohost', 'fromhost')}
    write_elf(args.out, segs, syms, 0x80000000)
    info = dict(icount=meta['icount'], pc=meta['pc'], pages=npages, excluded=len(excluded), image_mib=round((used_end - 0x80000000) / 2**20, 1),
                pool_mib=(mem_end - used_end) >> 20, files=len(ents), embedded_bytes=embedded, regions=len(regs))
    print(' '.join('%s=%s' % kv for kv in info.items()))
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('ckpt'); ap.add_argument('out')
    ap.add_argument('--stub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stub', 'stub.elf'))
    ap.add_argument('--stop-uins', type=int, default=0, help='stop after this many user instructions (0: run to exit)')
    ap.add_argument('--tick', type=int, default=50000, help='cycles between (cycle, instret) samples')
    ap.add_argument('--max-ucycles', type=int, default=0)
    ap.add_argument('--rtc-ratio', type=int, default=0, help='mcycle per mtime tick (0: calibrate on the core)')
    ap.add_argument('--capture', type=int, default=2048, help='bytes of stdout to capture')
    ap.add_argument('--mem-mb', type=int, default=256)
    ap.add_argument('--file', action='append', help='extra file the program may open during the window')
    ap.add_argument('--stdin'); ap.add_argument('--stdin-pos', type=int, default=0)
    ap.add_argument('--file-window', type=int, default=48, help='MiB of each open input file to embed')
    ap.add_argument('--warm-uins', type=int, default=0, help='window start (user insns after restore) for adaptive sampling')
    ap.add_argument('--meas-uins', type=int, default=0, help='window length for adaptive sampling')
    ap.add_argument('--only-pages', help='file of hex VAs: include only these non-zero pages (working set); touching any other non-zero page ends the run (missing_page)')
    build(ap.parse_args(argv))


if __name__ == '__main__':
    main()
