#!/usr/bin/env python3
"""ex2tool.py: build / validate / icount one 548.exchange2_r variant (single TU, outside runcpu, SPEC compile line).
No SPEC material in this file; the source TU and binaries live under ../private and ../builds (private).

  ex2tool.py build LABEL --cc S|F [--flags "..."] [--plugin condinc|none] [--seed N] [--prof use:/path.gcda dir]
  ex2tool.py validate EXE [--input train|test|refrate]      -> appends logs/val.txt, prints one line
Compiler S = stock GCC 15.1 (-mtune=rocket, as the F2 stock binary); F = p3-combine-anish F wrapper (-mtune=boom = F**).
A candidate dict (JSON) {cc, flags, plugin, seed} is what the uloop plugin passes in; the same code runs by hand."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BULK = os.environ.get('EX2_BULK', '/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/exchange2_r')
TC = '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
FCS = TC + 'gfortran'
FCF = '/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/bin/riscv64-unknown-linux-gnu-gfortran'
CI_P3 = '/scratch/trazzaque/SLICE/boom-research/p3-uarch-opps/tools/plugins/ci1/boom_condinc.so'
CI_RX = os.path.join(D, 'code/condinc_rx/boom_condinc_rx.so')
SRC = os.path.join(D, 'private/src/exchange2.fppized.f90')
QD = '/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build'
DATA = '/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/548.exchange2_r/data'
CTRL = {'test': 'test', 'train': 'train', 'refrate': 'refrate'}
LOP = '--param=logical-op-non-short-circuit=0'


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build(label, cc='S', flags=(), plugin='none', seed=0, outroot=None, extra_env=None):
    """-> dict(exe, text_md5, sha256, flags). Deterministic; seed>0 = whole-TU dead-pad layout draw (p5 method)."""
    outroot = outroot or os.path.join(BULK, 'builds')
    O = os.path.join(outroot, label, 's%d' % seed); os.makedirs(O, exist_ok=True)
    fc = FCS if cc == 'S' else FCF
    tune = ['-mtune=rocket'] if cc == 'S' else []          # F injects its own -mtune=boom (F**), never override it
    fl = list(flags)
    if plugin == 'condinc':
        fl.append('-fplugin=' + (CI_P3 if cc == 'S' else CI_RX))
    cmd = [fc, '-march=rv64gc', '-mabi=lp64d', '-static', *tune, '-O3', '-g', *fl, '-S', SRC, '-o', os.path.join(O, 'ex.s')]
    open(os.path.join(O, 'flags.txt'), 'w').write(' '.join(cmd) + ' seed=%d\n' % seed)
    p = subprocess.run(['nice', '-n', '15', *cmd], capture_output=True, text=True, cwd=O, env=dict(os.environ, **(extra_env or {})))
    open(os.path.join(O, 'cc.err'), 'w').write(p.stderr)
    if p.returncode:
        raise RuntimeError('compile failed: ' + p.stderr[-400:])
    if seed:
        q = sh(['python3', os.path.join(D, 'code/deadpad_tu.py'), os.path.join(O, 'ex.s'), os.path.join(O, 'exp.s'), str(seed), '0.3'])
        if q.returncode:
            raise RuntimeError('deadpad failed ' + q.stderr[-200:])
    else:
        sh(['cp', os.path.join(O, 'ex.s'), os.path.join(O, 'exp.s')])
    for c in (['gcc', '-march=rv64gc', '-mabi=lp64d', '-c', 'exp.s', '-o', 'ex.o'],
              ['gfortran', '-march=rv64gc', '-mabi=lp64d', '-static', '-O3', *[f for f in fl if f.startswith('-fprofile-generate')], 'ex.o', '-o', 'exchange2'],
              ['objcopy', '-O', 'binary', '-j', '.text', 'ex.o', 'text.bin']):
        p = subprocess.run([TC + c[0], *c[1:]], capture_output=True, text=True, cwd=O)
        if p.returncode:
            raise RuntimeError('%s failed: %s' % (c[0], p.stderr[-300:]))
    exe = os.path.join(O, 'exchange2')
    return dict(exe=exe, text_md5=hashlib.md5(open(os.path.join(O, 'text.bin'), 'rb').read()).hexdigest()[:8],
                sha256=hashlib.sha256(open(exe, 'rb').read()).hexdigest(), flags=cmd[1:], dir=O)


def image_sha(exe):
    """sha256 of the loadable image (objcopy -O binary): identical code AND data layout => identical timing, independent of debug-info path strings."""
    exe = os.path.abspath(exe)
    with tempfile.NamedTemporaryFile(dir=os.path.join(BULK, 'tmp'), delete=True) as t:
        p = subprocess.run([TC + 'objcopy', '-O', 'binary', exe, t.name], capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError('objcopy failed ' + p.stderr[-200:])
        return hashlib.sha256(open(t.name, 'rb').read()).hexdigest()


def validate(exe, inp='train', icount=True, timeout=3000):
    exe = os.path.abspath(exe)
    if icount:      # cache by loadable-image sha (same code+layout => same result); the uloop plugin writes the same keys
        try:
            key = os.path.join(D, 'valcache', 'img%s.%s.json' % (image_sha(exe)[:24], inp))
            if os.path.exists(key):
                return json.load(open(key))
        except Exception:
            key = None
    else:
        key = None
    """QEMU-user run of the exact SPEC command; s.txt must equal the SPEC reference output. [qemu-functional] + [qemu-icount]."""
    ref = os.path.join(DATA, CTRL[inp], 'output', 's.txt')
    ctl = os.path.join(DATA, CTRL[inp], 'input', 'control')
    with tempfile.TemporaryDirectory(prefix='ex2v.', dir=os.path.join(BULK, 'tmp')) as t:
        sh(['cp', os.path.join(DATA, 'all/input/puzzles.txt'), ctl, t])
        arg = open(ctl).read().split()
        out = os.path.join(t, 'bp.out')
        cmd = ['nice', '-n', '15', QD + '/qemu-riscv64']
        if icount:
            cmd += ['-plugin', QD + '/libbpstat.so,outfile=%s,mode=inline' % out]
        t0 = time.time()
        import fcntl
        with open(os.path.join(D, 'locks/qemu.lock'), 'w') as lk:          # one QEMU job at a time (build-core budget)
            fcntl.flock(lk, fcntl.LOCK_EX)
            t0 = time.time()
            p = subprocess.run(cmd + [exe, *arg], capture_output=True, text=True, cwd=t, timeout=timeout)
        ok = os.path.exists(os.path.join(t, 's.txt')) and open(os.path.join(t, 's.txt'), 'rb').read() == open(ref, 'rb').read()
        n = None
        if icount and os.path.exists(out):
            for ln in open(out):
                if ln.startswith('I '):
                    n = int(ln.split()[1]); break
    res = dict(ok=bool(ok) and p.returncode == 0, rc=p.returncode, icount=n, input=inp, wall=round(time.time() - t0, 1),
               sha256=hashlib.sha256(open(exe, 'rb').read()).hexdigest())
    if key and res['ok'] and n:
        json.dump(res, open(key, 'w'))
    return res


SPLIT = {m: os.path.join(D, 'private/src/split/%s.f90' % m) for m in ('logic', 'brute', 'main')}
STOCKPART = dict(cc='S', flags=[], plugin='none')


def _compile_s(part, src, O, tag, modir, seed, extra=()):
    cc, flags, plugin = part.get('cc', 'S'), list(part.get('flags', [])) + list(extra), part.get('plugin', 'none')
    fc = FCS if cc == 'S' else (FCF if cc == 'F' else os.path.join(D, 'compilers', cc[2:], 'bin/riscv64-unknown-linux-gnu-gfortran'))
    tune = ['-mtune=rocket'] if cc == 'S' else []
    if plugin == 'condinc':
        flags.append('-fplugin=' + (CI_P3 if cc == 'S' else CI_RX))
    cmd = [fc, '-march=rv64gc', '-mabi=lp64d', '-static', *tune, '-O3', '-g', *flags, '-J', modir, '-I', modir, '-S', src,
           '-o', os.path.join(O, tag + '.s')]
    p = subprocess.run(['nice', '-n', '15', *cmd], capture_output=True, text=True, cwd=O)
    open(os.path.join(O, tag + '.err'), 'w').write(p.stderr)
    if p.returncode:
        raise RuntimeError('compile %s failed: %s' % (tag, p.stderr[-400:]))
    if seed:
        q = sh(['python3', os.path.join(D, 'code/deadpad_tu.py'), os.path.join(O, tag + '.s'), os.path.join(O, tag + 'p.s'), str(seed), '0.3'])
        if q.returncode:
            raise RuntimeError('deadpad failed ' + q.stderr[-200:])
    else:
        sh(['cp', os.path.join(O, tag + '.s'), os.path.join(O, tag + 'p.s')])
    p = subprocess.run([TC + 'gcc', '-march=rv64gc', '-mabi=lp64d', '-c', tag + 'p.s', '-o', tag + '.o'], capture_output=True, text=True, cwd=O)
    if p.returncode:
        raise RuntimeError('as failed ' + p.stderr[-300:])
    return ' '.join(cmd[1:])


def build_split(label, cand, seed=0, outroot=None):
    """Three-TU build (logic module / brute_force module / main), per-part {cc, flags, plugin}; missing part = stock S.
    The split itself is checked against the single-TU stock build (control 'Ssplit')."""
    outroot = outroot or os.path.join(BULK, 'builds')
    O = os.path.join(outroot, label, 's%d' % seed); os.makedirs(O, exist_ok=True)
    modir = os.path.join(O, 'mod'); os.makedirs(modir, exist_ok=True)
    cmds = {}
    order = cand.get('order', ['brute', 'logic', 'main'])
    fdo_mods = [m for m in ('logic', 'brute', 'main') if cand.get('fdo') or cand.get(m, {}).get('fdo')]
    if fdo_mods:
        # GCC FDO (existing mechanism) on the listed modules: instrumented build, TEST input under qemu, then -fprofile-use (measured later on TRAIN: no leak)
        prof = os.path.join(O, 'prof'); shutil.rmtree(prof, ignore_errors=True); os.makedirs(prof)
        for m in ('logic', 'brute', 'main'):
            _compile_s(cand.get(m, STOCKPART), SPLIT[m], O, m, modir, 0, ['-fprofile-generate=' + prof, '-fprofile-update=single'] if m in fdo_mods else ())
        p = subprocess.run([TC + 'gfortran', '-march=rv64gc', '-mabi=lp64d', '-static', '-O3', '-fprofile-generate=' + prof,
                            *[m + '.o' for m in order], '-o', os.path.join(O, 'exchange2_gen')], capture_output=True, text=True, cwd=O)
        if p.returncode:
            raise RuntimeError('fdo gen link failed ' + p.stderr[-300:])
        v = validate(os.path.join(O, 'exchange2_gen'), 'test', icount=False)
        if not v['ok']:
            raise RuntimeError('fdo instrumented binary failed the test input: %s' % v)
        if not any(f.endswith('.gcda') for _, _, fs in os.walk(prof) for f in fs):
            raise RuntimeError('no gcda written')
    for m in ('logic', 'brute', 'main'):
        cmds[m] = _compile_s(cand.get(m, STOCKPART), SPLIT[m], O, m, modir, seed,
                             ['-fprofile-use=' + os.path.join(O, 'prof'), '-fprofile-partial-training', '-Wno-missing-profile'] if m in fdo_mods else ())
    open(os.path.join(O, 'flags.txt'), 'w').write(''.join('%s: %s seed=%d\n' % (m, c, seed) for m, c in cmds.items()))
    exe = os.path.join(O, 'exchange2')
    p = subprocess.run([TC + 'gfortran', '-march=rv64gc', '-mabi=lp64d', '-static', '-O3', *[m + '.o' for m in order], '-o', exe],
                       capture_output=True, text=True, cwd=O)
    if p.returncode:
        raise RuntimeError('link failed ' + p.stderr[-300:])
    sh([TC + 'objcopy', '-O', 'binary', '-j', '.text', exe, os.path.join(O, 'text.bin')])
    return dict(exe=exe, text_md5=hashlib.md5(open(os.path.join(O, 'text.bin'), 'rb').read()).hexdigest()[:8],
                sha256=hashlib.sha256(open(exe, 'rb').read()).hexdigest(), flags=cmds, dir=O)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    b = sp.add_parser('build'); b.add_argument('label'); b.add_argument('--cc', default='S'); b.add_argument('--flags', default='')
    b.add_argument('--plugin', default='none'); b.add_argument('--seed', type=int, default=0)
    sb = sp.add_parser('buildsplit'); sb.add_argument('label'); sb.add_argument('cand_json'); sb.add_argument('--seed', type=int, default=0)
    v = sp.add_parser('validate'); v.add_argument('exe'); v.add_argument('--input', default='train'); v.add_argument('--no-icount', action='store_true')
    a = ap.parse_args()
    os.makedirs(os.path.join(D, 'tmp'), exist_ok=True); os.makedirs(os.path.join(D, 'logs'), exist_ok=True)
    if a.cmd == 'build':
        r = build(a.label, a.cc, a.flags.split(), a.plugin, a.seed); print(json.dumps(r))
    elif a.cmd == 'buildsplit':
        r = build_split(a.label, json.loads(a.cand_json), a.seed); print(json.dumps(r))
    else:
        r = validate(a.exe, a.input, not a.no_icount); print(json.dumps(r))
        open(os.path.join(D, 'logs/val.txt'), 'a').write('%s %s %s\n' % (time.strftime('%F_%T'), a.exe, json.dumps(r)))
