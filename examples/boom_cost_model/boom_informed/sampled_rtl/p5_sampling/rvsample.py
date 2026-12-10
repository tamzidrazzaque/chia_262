#!/usr/bin/env python3
"""rvsample: sampled cycle measurement of a statically linked RISC-V Linux binary on the Verilator MegaBOOM RTL.

Pipeline (each step is a sub-command, `all` runs them in order):
  profile  QEMU (+rvckpt plugin) full functional run: exact instruction count, syscall log, BBVs.
  plan     choose K measurement windows of M instructions, each preceded by W warm-up instructions.
           methods: systematic (one uniformly random window per equal-size stratum, default),
                    random (simple random sampling), simpoint (BBV k-means strata, >=2 random windows per cluster).
  ckpt     QEMU run that dumps an architectural checkpoint at every (window start - W).
  build    restore ELF per checkpoint (rvs_build.py).
  run      Verilator MegaBOOM runs (parallel, nice 15).
  analyze  per-window CPI from the in-core (cycle, instret) series; whole-program cycle estimate with a 95% CI.
  compare  speedup of job A vs job B with a 95% CI (independent samples, delta method).

All cycle estimates are labelled [verilator-megaboom-rtl-sampled]; instruction counts are [qemu-icount].
Job file (JSON): {"name":..., "exe":..., "args":[...], "cwd":..., "stdin":null, "files":[...]}
Contains no SPEC material.

Notes (components, usage, limitations):
sampled RTL cycle measurement for RISC-V Linux binaries on Verilator MegaBOOM

Measures cycles/CPI of a statically linked riscv64 Linux program (any size, e.g. SPEC CPU2017) on the
cycle-exact Verilator MegaBoomV3Config simulator, without an FPGA, by checkpointed sampling.

    QEMU 9.2 linux-user + rvckpt plugin  --(exact icount, BBVs, syscalls, checkpoints)-->
    rvs_build.py (Sv39 page table + pages + restore stub)  --(bare-metal ELF)-->
    Verilator MegaBOOM (+loadmem, U-mode run, in-core cycle/instret series)  -->  rvsample.py analyze/compare

## Components
- `qemu-plugin/rvckpt.c` QEMU plugin: exact instruction counts per executed TB, SimPoint BBVs, syscall log with
  icounts, function-entry marker counts, architectural checkpoints (x/f regs, fcsr, pc, all non-zero pages of
  ELF/brk/mmap/stack/vDSO regions, open-file offsets). Requires QEMU >= 9.2 built with `--enable-plugins`.
  `qemu-9.2.4-hwprobe-misaligned-emulated.patch`: make QEMU's riscv_hwprobe report misaligned accesses as
  EMULATED (as Linux does on BOOM) so glibc does not select `__memcpy_noalignment` (which would trap on BOOM).
  Always run QEMU with `-R 0x4000000000` so the guest address space fits Sv39 (the tools do this).
- `stub/` M-mode restore stub (start.S, stub.c): PMP open, Sv39 on, restores state, `mret` to U-mode.
  CLINT timer samples (user cycles, user instret) every `tick` cycles; M-mode cycles and instructions (timer,
  syscall emulation, demand-zero page faults, misaligned-access emulation, rdtime emulation) are subtracted.
  Emulated syscalls: read/pread/readv on embedded files, write/writev (counted, stdout captured), lseek, openat of
  embedded files, fstat, brk, anonymous mmap, munmap/mprotect/madvise (no-op), clock_gettime/gettimeofday/times
  /getrusage (1 GHz nominal), exit, and common startup calls. Anything else ends the window (reported).
- `rvs_build.py` checkpoint -> restore ELF (stub at 0x80000000, config at 0x80400000, pages, page tables,
  input-file windows; remaining DRAM is the demand-zero pool). Default DRAM 256 MiB (chipyard default).
- `run_rtl.sh` runs one ELF on the simulator (nice 15); `RVS_SPIKE=/path/spike` runs it on spike instead
  (functional check, IPC=1).
- `rvsample.py` driver: profile, plan (systematic | random | simpoint), markers + pairplan (matched work
  units), ckpt, build, run, analyze, compare, paircompare.
- `rvs_validate.py` compares a sampled job with a full RTL run of the same binary (truth, warm-up bias curve,
  offline sampling-error study).
- `rvs_lib.py` parsing and statistics (systematic-sampling SE, stratified estimator, ratio/bootstrap CIs).
- `rvs_wmstudy.py` re-cuts already simulated matched windows into (W-d warm-up, M+d measured) at no extra
  simulation cost: A/B ratio, CI and CPI drift versus warm-up length.
- `rvs_pcprof.py` function profile, instruction mix and taken-branch rate of a window's measured part (spike).
- `rvs_funcprof.py` whole-run per-function instruction counts from profile/bbmap.txt, and an A-vs-B diff.
- `rvs_fstrat.py` function-group regression estimator (exact N_g x fitted CPI_g) with bootstrap CI and a
  matched-pair alignment check; `rvs_kstudy.py` A/B stability versus the number of windows K.
- `tests/phases.c` synthetic multi-phase validation workload.

## Usage
    job.json: {"name": "foo_A", "exe": "/abs/foo", "args": ["in.txt"], "cwd": "/abs/rundir", "files": []}
    export RVS_QEMU=.../qemu-riscv64 RVS_PLUGIN=.../librvckpt.so RVS_NM=riscv64-unknown-linux-gnu-nm
    rvsample.py profile job.json --interval 100000000
    rvsample.py plan    job.json --n 12 --warm 200000 --len 100000 --tick 50000
    rvsample.py ckpt    job.json ; rvsample.py build job.json ; rvsample.py run job.json --par 4
    rvsample.py analyze job.json            # CPI and cycles with 95% CI  [verilator-megaboom-rtl-sampled]
    rvsample.py compare jobA.json jobB.json # cycles ratio with 95% CI
    # matched work units (same program work in both binaries, paired):
    rvsample.py markers jobA.json --marker some_function --mevery 1000   (same for jobB)
    rvsample.py pairplan jobA.json jobB.json --n 12 --warm 200000 ; ckpt/build/run each ; paircompare jobA jobB

## Recommended plan for an A/B compiler comparison (revised after review; see rvs_sens.py)
    rvsample.py profile jobB.json --interval 100000000 --marker F --mevery N   (reference binary; F = a function
        entered equally often in both binaries, ~1e4-1e5 logged hits over the run; check the 'hits=' lines)
    rvsample.py profile jobA.json ... (same marker);  rvsample.py matchplan jobB.json jobA.json --n 12 --warm 1000000
        --len 200000 --interp ;  ckpt / build / run both
    further binaries at the SAME points (reference windows reused): rvsample.py matchto jobB.json jobC.json
    rvs_sens.py jobA.json jobB.json --fp jobA.json,jobB.json --groups '...' --groups ''
  Primary estimator: 'pooled' = exact whole-run instruction ratio [qemu-icount] x pooled sampled CPI ratio over
  [200k, W+M) of the matched windows, with the reflected (basic) bootstrap CI. rvs_fstrat (group regression)
  is a secondary check; it matched pooled within ~1% except on mcf (6% apart) and its per-group CPIs are
  unphysical when functions interleave at call granularity. Pre-register settings before comparing to truth.
  Validation vs F2 (n=1 per binary), pooled from 200k: exchange2 0.936 (truth 0.935), x264 1.114 (1.085,
  CI misses), mcf 0.935 (1.014, wrong sign: unresolved), leela 1.166 [1.148, 1.181] (1.150, pre-registered).
  Unpaired (independent) sampling of the two binaries is useless for few-% effects. Per-window A/B ratios over
  only M=200k are noisy (bursts); use the long [200k, W+M) region.
  HPM: rvs_hpm.py re-runs planned windows on a WithNPerfCounters(6) build with stub/stub_hpm.elf (branch
  mispredicts, cfi-target mispredicts, DTLB/I$/D$ misses, flushes per window).

## What it does not capture
- Memory system: the Verilator harness uses magic memory (`mm_magic`, no DRAM timing) unless `+dramsim`
  (pass `--simargs '+dramsim +dramsim_ini_dir=DIR'`); F2 FireSim uses FASED DDR + a 4 MiB LLC model. Absolute
  CPI of memory-bound code is optimistic; cross-compiler ratios are less affected.
- Warm-up: caches, TLBs and predictors start cold at each checkpoint and are warmed only by the W detailed
  warm-up instructions (bias is measurable with rvs_validate.py).
- OS: no kernel (no timer ticks, context switches, page-fault costs, TLB shootdowns); page placement is the
  builder's (contiguous) not Linux's. 1 GHz nominal clock for time syscalls.
- Windows must avoid syscalls the stub cannot emulate (planner shifts them); DRAM limits the checkpoint to
  ~240 MiB of non-zero pages.
"""
import argparse, json, os, random, shlex, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvs_build

DEF_QEMU = os.environ.get('RVS_QEMU', os.path.join(HERE, '..', 'qemu', 'qemu-9.2.4', 'build', 'qemu-riscv64'))
DEF_PLUGIN = os.environ.get('RVS_PLUGIN', os.path.join(HERE, 'qemu-plugin', 'librvckpt.so'))
LABEL = '[verilator-megaboom-rtl-sampled]'
# syscalls the restore stub emulates (others end a window early, so windows are placed to avoid them)
SAFE = {56, 93, 94, 63, 64, 65, 66, 67, 62, 57, 79, 80, 214, 215, 226, 233, 113, 169, 153, 165, 29, 96, 99, 293, 258, 134, 135,
        98, 172, 178, 174, 175, 176, 177, 160, 261, 278, 78, 179, 25, 48, 17, 222}


def load_job(p):
    j = json.load(open(p))
    j.setdefault('args', []); j.setdefault('files', []); j.setdefault('stdin', None)
    j['work'] = os.path.abspath(j.get('work') or os.path.join(os.path.dirname(os.path.abspath(p)), j['name']))
    os.makedirs(j['work'], exist_ok=True)
    return j


def qemu_cmd(j, plugin_args):
    env = ['env', '-i', 'PATH=/usr/bin:/bin', 'HOME=/nonexistent', 'LANG=C']
    cmd = env + ['nice', '-n', '15', DEF_QEMU, '-R', '0x4000000000', '-plugin', DEF_PLUGIN + ',' + plugin_args,
                 j['exe']] + j['args']
    return cmd


def run_qemu(j, plugin_args, tag):
    cmd = qemu_cmd(j, plugin_args)
    out = open(os.path.join(j['work'], tag + '.stdout'), 'wb')
    err = open(os.path.join(j['work'], tag + '.stderr'), 'wb')
    stdin = open(j['stdin'], 'rb') if j['stdin'] else subprocess.DEVNULL
    t0 = time.time()
    rc = subprocess.call(cmd, cwd=j['cwd'], stdout=out, stderr=err, stdin=stdin)
    return rc, time.time() - t0


def cmd_profile(j, a):
    d = os.path.join(j['work'], 'profile')
    pa = 'out=%s,interval=%d' % (d, a.interval)
    if a.marker:   # one functional pass for profile + markers (markers/ -> profile/)
        pcs = [resolve_symbol(j['exe'], s) for s in a.marker.split(',')]
        pa += ',markers=%s,mevery=%d' % (':'.join('%x' % p for p in pcs), a.mevery)
        if a.mall:
            pa += ',mall=%d' % a.mall
    rc, dt = run_qemu(j, pa, 'profile')
    if a.marker:
        md = os.path.join(j['work'], 'markers')
        if not os.path.exists(md):
            os.symlink('profile', md)
    ev, total = L.read_syscalls(os.path.join(d, 'syscalls.txt'))
    info = dict(rc=rc, qemu_s=round(dt, 1), icount=total, interval=a.interval, nsys=len(ev),
                unsafe=[e for e in ev if e[1] not in SAFE])
    json.dump(info, open(os.path.join(j['work'], 'profile.json'), 'w'), indent=1)
    print('profile %s: icount=%s [qemu-icount] syscalls=%d unsafe=%d qemu=%.0fs rc=%d' % (
        j['name'], total, len(ev), len(info['unsafe']), dt, rc))


def place(s, W, M, unsafe, lo, hi):
    """shift a window [s-W, s+M) forward past unsafe syscalls; None if it does not fit"""
    for _ in range(100):
        bad = [u for (u, n) in unsafe if s - W <= u <= s + M]
        if not bad:
            return s if s + M <= hi else None
        s = max(bad) + W + 1
    return None


def cmd_plan(j, a):
    prof = json.load(open(os.path.join(j['work'], 'profile.json')))
    N = prof['icount']; W, M, K = a.warm, a.len, a.n
    unsafe = prof['unsafe']
    lo = max(W, a.skip)
    rng = random.Random(a.seed)
    samples = []
    if a.method in ('systematic', 'random'):
        span = (N - M) - lo
        for k in range(K):
            if a.method == 'systematic':
                s = lo + int(span * (k + rng.random()) / K)
            else:
                s = lo + int(span * rng.random())
            s2 = place(s, W, M, unsafe, lo, N)
            if s2 is not None:
                samples.append(dict(start=s2, stratum=k if a.method == 'systematic' else 0, weight=1.0 / K))
    elif a.method == 'simpoint':
        vecs = L.read_bbv(os.path.join(j['work'], 'profile', 'bbv.txt'))
        I = prof['interval']
        pts = L.project(vecs)
        k, lab, cent = L.bic_kmeans(pts, kmax=a.kmax, seed=a.seed)
        n = len(lab)
        per = max(2, K // k)
        for c in range(k):
            mem = [i for i in range(n) if lab[i] == c and (i + 1) * I <= N - M and i * I >= lo - I]
            if not mem:
                continue
            w = sum(1 for x in lab if x == c) / n
            pick = rng.sample(mem, min(per, len(mem)))
            for i in pick:
                s = i * I + rng.randrange(max(1, I - M))
                s2 = place(max(s, lo), W, M, unsafe, lo, N)
                if s2 is not None:
                    samples.append(dict(start=s2, stratum=c, weight=w / len(pick)))
    samples.sort(key=lambda x: x['start'])
    for i, s in enumerate(samples):
        s['id'] = i; s['ckpt_req'] = s['start'] - W
    plan = dict(method=a.method, N=N, W=W, M=M, K=len(samples), seed=a.seed, samples=samples, tick=a.tick)
    json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
    print('plan %s: %s K=%d W=%d M=%d (coverage %.3f%% of %d insns)' % (
        j['name'], a.method, len(samples), W, M, 100.0 * len(samples) * M / N, N))


def cmd_ckpt(j, a):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    d = os.path.join(j['work'], 'ckpt')
    tf = os.path.join(j['work'], 'targets.txt')
    open(tf, 'w').write(''.join('%d\n' % s['ckpt_req'] for s in plan['samples']))
    pa = 'out=%s,targets=%s,maxpages=%d' % (d, tf, a.maxpages)
    if a.marker:   # p5: log markers (mall) in the same pass as the checkpoints (reference binary)
        pcs = [resolve_symbol(j['exe'], s) for s in a.marker.split(',')]
        pa += ',markers=%s,mevery=%d' % (':'.join('%x' % p for p in pcs), a.mevery)
        if a.mall:
            pa += ',mall=%d' % a.mall
    rc, dt = run_qemu(j, pa, 'ckpt')
    got = sorted(int(x.split('_')[1]) for x in os.listdir(d) if x.startswith('ckpt_'))
    for s in plan['samples']:
        cand = [g for g in got if g <= s['ckpt_req']]
        s['ckpt'] = max(cand) if cand else None
    json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
    print('ckpt %s: %d checkpoints in %.0fs rc=%d' % (j['name'], len(got), dt, rc))


def cmd_build(j, a):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    od = os.path.join(j['work'], 'elf'); os.makedirs(od, exist_ok=True)
    for s in plan['samples']:
        if s.get('ckpt') is None:
            continue
        warm = s['start'] - s['ckpt']
        stop = warm + s.get('len', plan['M']) + a.margin
        out = os.path.join(od, 's%03d.elf' % s['id'])
        argv = [os.path.join(j['work'], 'ckpt', 'ckpt_%d' % s['ckpt']), out, '--stop-uins', str(stop),
                '--tick', str(plan['tick']), '--warm-uins', str(warm), '--meas-uins', str(s.get('len', plan['M']))]
        for f in j['files']:
            argv += ['--file', os.path.join(j['cwd'], f)]
        if j['stdin']:
            argv += ['--stdin', j['stdin']]
        meta = open(os.path.join(j['work'], 'ckpt', 'ckpt_%d' % s['ckpt'], 'meta.txt')).read()
        nz = int(meta.split('pages_nonzero')[1].split()[0])
        if 'TRUNCATED' in meta:
            raise SystemExit('checkpoint %d truncated: rerun ckpt with larger --maxpages' % s['ckpt'])
        if nz > a.wset_pages:
            import rvs_wset
            pf = out + '.pages'
            wargs = [argv[0], pf, '--stop-uins', str(stop + 300000)]
            for f in j['files']:
                wargs += ['--file', os.path.join(j['cwd'], f)]
            rvs_wset.main(wargs)
            argv += ['--only-pages', pf]
            s['wset'] = True
        info = rvs_build.build(rvs_build_args(argv))
        s['elf'] = out; s['warm'] = warm; s['image_mib'] = info['image_mib']
        if not a.keep_ckpt:
            pass
    json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)


def rvs_build_args(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('ckpt'); ap.add_argument('out')
    ap.add_argument('--stub', default=os.environ.get('RVS_STUB', os.path.join(HERE, 'stub', 'stub.elf')))
    ap.add_argument('--stop-uins', type=int, default=0); ap.add_argument('--tick', type=int, default=50000)
    ap.add_argument('--max-ucycles', type=int, default=0); ap.add_argument('--rtc-ratio', type=int, default=0)
    ap.add_argument('--capture', type=int, default=0); ap.add_argument('--mem-mb', type=int, default=256)
    ap.add_argument('--file', action='append'); ap.add_argument('--stdin'); ap.add_argument('--stdin-pos', type=int, default=0)
    ap.add_argument('--file-window', type=int, default=48)
    ap.add_argument('--only-pages')
    ap.add_argument('--warm-uins', type=int, default=0); ap.add_argument('--meas-uins', type=int, default=0)
    return ap.parse_args(argv)


def run_one(elf, prefix, maxc, extra, prio=None):
    sh = os.path.join(HERE, 'run_rtl.sh')
    env = dict(os.environ)
    if prio is not None:
        env['RVS_PRIO'] = prio
    return subprocess.call([sh, elf, prefix, str(maxc)] + extra, env=env)


def cmd_run(j, a):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    rd = os.path.join(j['work'], 'rtl' + (('-' + a.tag) if a.tag else '')); os.makedirs(rd, exist_ok=True)
    todo = []
    for s in plan['samples']:
        if not s.get('elf'):
            continue
        if a.ids and s['id'] not in [int(x) for x in a.ids.split(',')]:
            continue
        p = os.path.join(rd, 's%03d' % s['id'])
        r = L.parse_rtl_log(p + '.log')
        if r['end'] and not a.force:
            continue
        maxc = int((s['warm'] + s.get('len', plan['M'])) * a.max_cpi) + 3_000_000
        # p5: even window ids get a better FIFO priority than odd ones, so an interrupted campaign leaves a
        # systematic half-sample (fixed before any result): RVS_PRIO base (default 5) + id % 2
        base = int(os.environ.get('RVS_PRIO', '5'))
        todo.append((s['elf'], p, maxc, str(base * 10 + (s['id'] % 2))))
    extra = shlex.split(a.simargs) if a.simargs else []
    print('run %s: %d windows, %d parallel' % (j['name'], len(todo), a.par), flush=True)
    with ThreadPoolExecutor(a.par) as ex:
        list(ex.map(lambda t: run_one(t[0], t[1], t[2], extra, t[3]), todo))


def analyze(j, tag='', warm_override=None, quiet=False):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    prof = json.load(open(os.path.join(j['work'], 'profile.json')))
    rd = os.path.join(j['work'], 'rtl' + (('-' + tag) if tag else ''))
    rows = []
    for s in plan['samples']:
        p = os.path.join(rd, 's%03d' % s['id'])
        r = L.parse_rtl_log(p + '.log')
        if not r['end'] or 'warm' not in s:
            continue
        w = s['warm'] if warm_override is None else warm_override
        M = s.get('len', plan['M'])
        cyc = L.window_cycles(r['series'], w, w + M)
        info = {}
        if os.path.exists(p + '.info'):
            for kv in open(p + '.info').read().split():
                if '=' in kv:
                    k, v = kv.split('=', 1); info[k] = v
        row = dict(id=s['id'], start=s['start'], stratum=s['stratum'], weight=s['weight'], reason=r['end'].get('reason'),
                   cpi=None if cyc is None else cyc / M, cyc=cyc, len=M, unit=s.get('unit'), wall_s=float(info.get('wall_s', 'nan')),
                   ucyc=int(r['end'].get('ucyc', 0)), uins=int(r['end'].get('uins', 0)), pf=int(r['end'].get('pf', 0)),
                   mis=int(r['end'].get('mis', 0)), sys=int(r['end'].get('sys', 0)))
        # warm-up diagnostic: CPI of the M instructions starting at 0, W/4, W/2
        row['cpi_w0'] = (L.window_cycles(r['series'], 0, M) or 0) / M
        row['cpi_wh'] = (L.window_cycles(r['series'], w // 2, w // 2 + M) or 0) / M
        rows.append(row)
    ok = [r for r in rows if r['cpi'] is not None]
    N = prof['icount']
    res = dict(name=j['name'], method=plan['method'], N=N, W=plan['W'], M=plan['M'], K_planned=plan['K'], K_ok=len(ok),
               label=LABEL)
    if ok:
        if plan['method'] == 'units':
            m = sum(r['cyc'] for r in ok) / sum(r['len'] for r in ok)
            # ratio-estimator SE
            n = len(ok); lb = sum(r['len'] for r in ok) / n
            se = (sum((r['cyc'] - m * r['len']) ** 2 for r in ok) / max(1, n - 1) / n) ** 0.5 / lb
            hw = L.tq(n - 1) * se
        elif plan['method'] == 'simpoint':
            st = {}
            for r in ok:
                st.setdefault(r['stratum'], []).append(r)
            strata = [(sum(x['weight'] for x in v), [x['cpi'] for x in v]) for v in st.values()]
            tw = sum(w for w, _ in strata)
            strata = [(w / tw, xs) for w, xs in strata]
            m, se, hw = L.stratified_mean(strata)
        elif plan['method'] == 'systematic':
            xs = [r['cpi'] for r in sorted(ok, key=lambda r: r['start'])]
            m = sum(xs) / len(xs)
            se = L.systematic_se(xs)
            hw = L.tq(len(xs) - 1) * se
        else:
            m, se, hw = L.mean_ci([r['cpi'] for r in ok])
        res.update(cpi=m, cpi_se=se, cpi_hw95=hw, cycles=m * N, cycles_hw95=hw * N)
        res['srs_se'] = L.mean_ci([r['cpi'] for r in ok])[1]
        res['sim_wall_s'] = sum(r['wall_s'] for r in ok)
        res['sim_cycles'] = sum(r['ucyc'] for r in ok)
    res['rows'] = rows
    if not quiet:
        print('%s %s: N=%d [qemu-icount]  K=%d/%d  W=%d M=%d' % (j['name'], plan['method'], N, len(ok), plan['K'], plan['W'], plan['M']))
        for r in rows:
            print('  s%03d start=%-12d cpi=%s (from0 %.3f, fromW/2 %.3f) end=%s pf=%d mis=%d sys=%d wall=%.0fs' % (
                r['id'], r['start'], 'NA' if r['cpi'] is None else '%.4f' % r['cpi'], r['cpi_w0'], r['cpi_wh'],
                r['reason'], r['pf'], r['mis'], r['sys'], r['wall_s']))
        if ok:
            print('  CPI = %.4f +- %.4f (95%%)  cycles = %.4g +- %.2g  %s' % (m, hw, m * N, hw * N, LABEL))
    json.dump(res, open(os.path.join(j['work'], 'result%s.json' % (('-' + tag) if tag else '')), 'w'), indent=1)
    return res


def cmd_analyze(j, a):
    analyze(j, a.tag)


def resolve_symbol(exe, sym):
    nm = os.environ.get('RVS_NM', 'riscv64-unknown-linux-gnu-nm')
    out = subprocess.run([nm, exe], capture_output=True, text=True).stdout
    for ln in out.splitlines():
        t = ln.split()
        if len(t) == 3 and t[2] == sym:
            return int(t[0], 16)
    raise SystemExit('symbol %s not found in %s' % (sym, exe))


def cmd_markers(j, a):
    pcs = [resolve_symbol(j['exe'], s) for s in a.marker.split(',')]
    d = os.path.join(j['work'], 'markers')
    rc, dt = run_qemu(j, 'out=%s,markers=%s,mevery=%d' % (d, ':'.join('%x' % p for p in pcs), a.mevery), 'markers')
    hits = [ln for ln in open(os.path.join(d, 'syscalls.txt')) if ln.startswith('# marker')]
    print('markers %s: %s (%.0fs rc=%d)' % (j['name'], ' '.join(h.split()[2] + ' ' + h.split()[3] for h in hits), dt, rc))


def read_markers(j):
    d = os.path.join(j['work'], 'markers')
    pts = [tuple(map(int, ln.split())) for ln in open(os.path.join(d, 'markers.txt'))]
    return pts


def cmd_pairplan(ja, jb, a):
    """matched work units: unit u spans marker hits [h_u, h_u + m) in both binaries (same program work)."""
    pa, pb = read_markers(ja), read_markers(jb)
    ha = dict(pa); hb = dict(pb)
    common = sorted(set(ha) & set(hb))
    if len(common) < 2 or len(pa) != len(pb):
        print('WARNING: marker log lengths differ (%d vs %d): units may not be equivalent' % (len(pa), len(pb)))
    ev = a.mevery
    step = a.unit  # unit length in logged hits
    idx = list(range(0, len(common) - step))
    rng = random.Random(a.seed)
    K = a.n
    chosen = []
    for k in range(K):  # systematic over unit index
        lo = int(len(idx) * k / K); hi = int(len(idx) * (k + 1) / K)
        if hi > lo:
            chosen.append(idx[lo + rng.randrange(hi - lo)])
    for j, h in ((ja, ha), (jb, hb)):
        prof = json.load(open(os.path.join(j['work'], 'profile.json')))
        samples = []
        for i, u in enumerate(chosen):
            s0, s1 = h[common[u]], h[common[u + step]]
            samples.append(dict(id=i, unit=common[u], start=s0, len=s1 - s0, ckpt_req=max(0, s0 - a.warm), stratum=i, weight=1.0 / K))
        plan = dict(method='units', N=prof['icount'], W=a.warm, M=0, K=len(samples), seed=a.seed, samples=samples,
                    tick=a.tick, mevery=ev, unit=step, units_total=len(common))
        json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
        print('pairplan %s: K=%d unit=%d hits, mean len %.0f insns' % (j['name'], len(samples), step * ev,
                                                                      sum(x['len'] for x in samples) / len(samples)))


def cmd_matchplan(ja, jb, a):
    """matched-progress sampling: systematic points in the first binary's instruction stream, each moved back to
    the preceding marker hit; the second binary is sampled at the same marker hit (same program point).  Each window
    is M instructions starting at that hit, preceded by W warm-up instructions."""
    pa, pb = read_markers(ja), read_markers(jb)
    if len(pa) != len(pb):
        raise SystemExit('marker hit counts differ (%d vs %d): pick another marker' % (len(pa), len(pb)))
    pra = json.load(open(os.path.join(ja['work'], 'profile.json'))); prb = json.load(open(os.path.join(jb['work'], 'profile.json')))
    N = pra['icount']; W, M, K = a.warm, a.len, a.n
    rng = random.Random(a.seed)
    import bisect
    xs = [c for (_, c) in pa]
    chosen = []; targets = []
    for k in range(K):
        t = W + int((N - M - W) * (k + rng.random()) / K)
        targets.append(t)
        i = bisect.bisect_right(xs, t) - 1
        while i >= 0 and (pa[i][1] < W or pb[i][1] < W):
            i += 1
        if i < 0:
            i = 0
        chosen.append(i)
    # interpolate: keep the same fraction of the way between marker hits i and i+1 in both binaries, so windows
    # start at a uniformly distributed program point (starting exactly at a marker would bias the phase mix)
    frac = []
    for k, i in enumerate(chosen):
        t = targets[k]
        if a.interp and i + 1 < len(pa) and pa[i + 1][1] > pa[i][1]:
            frac.append(min(1.0, max(0.0, (t - pa[i][1]) / (pa[i + 1][1] - pa[i][1]))))
        else:
            frac.append(0.0)
    for j, p, prof in ((ja, pa, pra), (jb, pb, prb)):
        samples = []
        for n, i in enumerate(chosen):
            st = p[i][1]
            if frac[n] > 0 and i + 1 < len(p):
                st = p[i][1] + int(frac[n] * (p[i + 1][1] - p[i][1]))
            st = min(st, prof['icount'] - M - 1)
            # rho: local instructions of this binary per instruction of the reference binary (first job) between
            # the two bracketing markers; used by matchcompare to weight CPI into cycles per reference instruction
            rho = 1.0
            if i + 1 < len(p) and pa[i + 1][1] > pa[i][1]:
                rho = (p[i + 1][1] - p[i][1]) / (pa[i + 1][1] - pa[i][1])
            samples.append(dict(id=n, unit=p[i][0], frac=frac[n], rho=rho, start=st, ckpt_req=st - W, stratum=n,
                                weight=1.0 / K))
        plan = dict(method='systematic', matched=True, N=prof['icount'], W=W, M=M, K=K, seed=a.seed, samples=samples,
                    tick=a.tick)
        json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
        print('matchplan %s: K=%d starts %s' % (j['name'], K, [x['start'] for x in samples][:4]))


def cmd_matchto(ja, jb, a):
    """matched windows for a NEW binary (second job) at the program points of an EXISTING matched plan of the
    reference binary (first job; its plan.json, ELFs and RTL results are left untouched, so its simulated windows
    are reused). Each reference sample keeps (marker hit, fraction); the new binary starts at the same fraction
    between the same two marker hits. W and M are taken from the reference plan (override with --warm/--len only
    if given explicitly: here they must match the reference for a paired comparison)."""
    import bisect
    pa, pb = read_markers(ja), read_markers(jb)
    if len(pa) != len(pb):
        raise SystemExit('marker hit counts differ (%d vs %d): pick another marker' % (len(pa), len(pb)))
    ref = json.load(open(os.path.join(ja['work'], 'plan.json')))
    prb = json.load(open(os.path.join(jb['work'], 'profile.json')))
    W, M = ref['W'], ref['M']
    hits = [h for (h, _) in pa]
    samples = []
    for s in ref['samples']:
        i = bisect.bisect_left(hits, s['unit'])
        if i >= len(hits) or hits[i] != s['unit']:
            raise SystemExit('reference unit %d not in marker log' % s['unit'])
        fr = s.get('frac', 0.0)
        st = pb[i][1]
        if fr > 0 and i + 1 < len(pb):
            st = pb[i][1] + int(fr * (pb[i + 1][1] - pb[i][1]))
        st = min(st, prb['icount'] - M - 1)
        rho = 1.0
        if i + 1 < len(pb) and pa[i + 1][1] > pa[i][1]:
            rho = (pb[i + 1][1] - pb[i][1]) / (pa[i + 1][1] - pa[i][1])
        # sanity: the reference start must be reproduced by the same rule
        st_ref = pa[i][1] + (int(fr * (pa[i + 1][1] - pa[i][1])) if fr > 0 and i + 1 < len(pa) else 0)
        if abs(st_ref - s['start']) > 2:
            print('WARNING s%03d: reference start %d not reproduced (%d)' % (s['id'], s['start'], st_ref))
        samples.append(dict(id=s['id'], unit=s['unit'], frac=fr, rho=rho, start=st, ckpt_req=st - W,
                            stratum=s.get('stratum', s['id']), weight=s.get('weight', 1.0 / ref['K'])))
    plan = dict(method='systematic', matched=True, matched_to=ja['name'], N=prb['icount'], W=W, M=M, K=len(samples),
                seed=ref.get('seed'), samples=samples, tick=ref.get('tick', a.tick))
    json.dump(plan, open(os.path.join(jb['work'], 'plan.json'), 'w'), indent=1)
    print('matchto %s -> %s: K=%d W=%d M=%d starts %s' % (ja['name'], jb['name'], len(samples), W, M,
                                                       [x['start'] for x in samples][:4]))


def cmd_matchcompare(ja, jb, a):
    ra, rb = analyze(ja, a.tag, quiet=True), analyze(jb, a.tag, quiet=True)
    pa_ = {s['id']: s for s in json.load(open(os.path.join(ja['work'], 'plan.json')))['samples']}
    pb_ = {s['id']: s for s in json.load(open(os.path.join(jb['work'], 'plan.json')))['samples']}
    ca = {r['id']: r['cpi'] * pa_[r['id']].get('rho', 1.0) for r in ra['rows'] if r['cpi'] is not None}
    cb = {r['id']: r['cpi'] * pb_[r['id']].get('rho', 1.0) for r in rb['rows'] if r['cpi'] is not None}
    us = sorted(set(ca) & set(cb))
    A = [ca[u] for u in us]; B = [cb[u] for u in us]   # cycles per reference-binary instruction at matched points
    K = len(us)
    r = sum(A) / sum(B)
    _, lo, hi = L.paired_ratio(A, B)
    d = [A[i] - r * B[i] for i in range(K)]; md = sum(d) / K
    se = (sum((x - md) ** 2 for x in d) / max(1, K - 1) / K) ** 0.5 / (sum(B) / K)
    hw = L.tq(K - 1) * se
    print('matched (progress-weighted) n=%d: cycles(%s)/cycles(%s) = %.4f  +-%.4f (paired-residual t 95%%), '
          'bootstrap [%.4f, %.4f]  %s' % (K, ja['name'], jb['name'], r, hw, lo, hi, LABEL))
    for u in us:
        print('  s%03d: rho-weighted CPI %.4f vs %.4f  ratio %.4f' % (u, ca[u], cb[u], ca[u] / cb[u]))
    return r, hw


def cmd_paircompare(ja, jb, a):
    ra, rb = analyze(ja, a.tag, quiet=True), analyze(jb, a.tag, quiet=True)
    ca = {r['unit']: r['cyc'] for r in ra['rows'] if r['cyc'] is not None}
    cb = {r['unit']: r['cyc'] for r in rb['rows'] if r['cyc'] is not None}
    us = sorted(set(ca) & set(cb))
    r, lo, hi = L.paired_ratio([ca[u] for u in us], [cb[u] for u in us])
    print('paired units n=%d: cycles(%s)/cycles(%s) = %.4f  95%% CI [%.4f, %.4f]  %s' % (len(us), ja['name'], jb['name'], r, lo, hi, LABEL))
    for u in us:
        print('  unit %d: %.0f vs %.0f  ratio %.4f' % (u, ca[u], cb[u], ca[u] / cb[u]))
    return r, lo, hi


def cmd_compare(ja, jb, a):
    ra, rb = analyze(ja, a.tag, quiet=True), analyze(jb, a.tag, quiet=True)
    r, hw = L.ratio_ci_independent(ra['cycles'], ra['cpi_se'] * ra['N'], rb['cycles'], rb['cpi_se'] * rb['N'])
    print('%s / %s cycles = %.4f +- %.4f (95%%)   speedup(%s over %s) = %.4f  %s' % (
        ja['name'], jb['name'], r, hw, jb['name'], ja['name'], 1 / r, LABEL))
    print('  N %d vs %d [qemu-icount]; CPI %.4f+-%.4f vs %.4f+-%.4f' % (ra['N'], rb['N'], ra['cpi'], ra['cpi_hw95'],
                                                                       rb['cpi'], rb['cpi_hw95']))
    return r, hw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['profile', 'markers', 'plan', 'pairplan', 'ckpt', 'build', 'run', 'analyze', 'compare',
                                    'paircompare', 'matchplan', 'matchto', 'matchcompare', 'all'])
    ap.add_argument('job', nargs='+')
    ap.add_argument('--interval', type=int, default=10_000_000)
    ap.add_argument('--method', default='systematic', choices=['systematic', 'random', 'simpoint'])
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--warm', type=int, default=1_000_000)
    ap.add_argument('--len', type=int, default=500_000)
    ap.add_argument('--skip', type=int, default=0, help='do not sample the first SKIP instructions')
    ap.add_argument('--kmax', type=int, default=8)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--tick', type=int, default=20000)
    ap.add_argument('--maxpages', type=int, default=1000000)
    ap.add_argument('--margin', type=int, default=20000)
    ap.add_argument('--wset-pages', type=int, default=40000, help='above this many non-zero pages, build a working-set image')
    ap.add_argument('--keep-ckpt', action='store_true')
    ap.add_argument('--par', type=int, default=4)
    ap.add_argument('--max-cpi', type=float, default=6.0)
    ap.add_argument('--simargs', default='')
    ap.add_argument('--tag', default='')
    ap.add_argument('--ids', default='', help='run only these sample ids (comma-separated)')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--marker', help='comma-separated function symbols used as work-unit markers')
    ap.add_argument('--mevery', type=int, default=1000)
    ap.add_argument('--mall', type=int, default=0, help='p5: log every marker with adaptive thinning (cap per level)')
    ap.add_argument('--unit', type=int, default=1, help='unit length in logged marker hits')
    ap.add_argument('--interp', action='store_true', help='matchplan: interpolate between marker hits')
    a = ap.parse_args()
    jobs = [load_job(p) for p in a.job]
    if a.cmd in ('compare', 'pairplan', 'paircompare', 'matchplan', 'matchto', 'matchcompare'):
        globals()['cmd_' + a.cmd](jobs[0], jobs[1], a); return
    steps = ['profile', 'plan', 'ckpt', 'build', 'run', 'analyze'] if a.cmd == 'all' else [a.cmd]
    for st in steps:
        for j in jobs:
            globals()['cmd_' + st](j, a)


if __name__ == '__main__':
    main()
