#!/usr/bin/env python3
"""padstat.py PAIRS.tsv FUNC IPA ITERS NCYC [OTHER_CPI] : layout-replicated paired analysis of phase-targeted matched windows.

PAIRS.tsv lines: GROUP  SEED  WORK_A  EXE_A  WORK_C  EXE_C   (A = reference, C = variant; same seed = same layout outside
the changed objects when the binaries come from padlink.py). For every pair and every window that finished in both:
measured-M cycles [verilator-megaboom-rtl-sampled] and FUNC instructions in the window (spike pcprof, cached in WORK).
Estimators, all in cycles per FUNC iteration (IPA = FUNC insns per iteration in A):
  E1 work-corrected through-origin: sum(dC + oc*(fC - fA)) / sum(fA) * IPA
  E2 intercept + slope:  d_i + oc*(fC_i - fA_i) = a + b * fA_i  (a = constant per-window shift, e.g. residual layout);
     per-iteration = b * IPA
Per GROUP: per-seed estimates, their mean, the across-seed sd, and a two-level bootstrap CI (resample seeds, then windows
within each seed); also t-interval over seeds (df = nseeds-1). Whole-program ratio = 1 + est * ITERS / NCYC.
No SPEC material."""
import sys, os, json, random, subprocess, math, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rvs'))
import rvs_lib as L
P3 = '/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/code/rvs_pcprof.py'
pairs_f, fn, ipa, iters, ncyc = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
oc = float(sys.argv[6]) if len(sys.argv) > 6 else 0.7
T975 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57}

def win(w):
    p = json.load(open(os.path.join(w, 'plan.json'))); out = {}
    for s in p['samples']:
        f = os.path.join(w, 'rtl', 's%03d.log' % s['id'])
        if not os.path.exists(f): continue
        r = L.parse_rtl_log(f)
        if not r['end'] or r['end'].get('reason') != 'stop': continue
        warm = s['start'] - s['ckpt']; c = L.window_cycles(r['series'], warm, warm + p['M'])
        if c: out[s['id']] = (c, warm, p['M'])
    return out

def fins(w, i, exe, warm, M):
    cache = os.path.join(w, 'pcprof_s%03d.txt' % i)
    if not os.path.exists(cache) or os.path.getsize(cache) == 0:
        o = subprocess.run(['nice', '-n', '15', 'python3', P3, os.path.join(w, 'elf', 's%03d.elf' % i), exe, '--warm', str(warm),
                            '--len', str(M), '--top', '400'], capture_output=True, text=True,
                           env=dict(os.environ, RVS_NM=os.environ.get('RVS_NM', '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm'))).stdout
        if fn not in o: raise SystemExit('pcprof for %s s%03d has no %s line (empty or failed)' % (w, i, fn))
        open(cache, 'w').write(o)
    for ln in open(cache):
        if fn in ln: return float(ln.split('%')[0]) / 100 * M
    return 0.0

def e1(rs):
    return sum(r[2] - r[1] + oc * (r[4] - r[3]) for r in rs) / sum(r[3] for r in rs) * ipa
def e2(rs, o=None):
    o = oc if o is None else o
    y = [r[2] - r[1] + o * (r[4] - r[3]) for r in rs]; x = [r[3] for r in rs]
    mx, my = sum(x) / len(x), sum(y) / len(y); sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0: return float('nan')
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx * ipa

groups = {}
for ln in open(pairs_f):
    if not ln.strip() or ln.startswith('#'): continue
    g, s, wa, ea, wc, ec = ln.split()
    if not (os.path.exists(os.path.join(wa, 'plan.json')) and os.path.exists(os.path.join(wc, 'plan.json'))): continue
    A, C = win(wa), win(wc); ids = sorted(set(A) & set(C))
    rows = [(i, A[i][0], C[i][0], fins(wa, i, ea, A[i][1], A[i][2]), fins(wc, i, ec, C[i][1], C[i][2])) for i in ids]
    if len(rows) >= 3: groups.setdefault(g, {})[s] = rows

def ratio(x): return 1 + x * iters / ncyc
print('# padstat: FUNC %s, IPA %.2f, ITERS %.4g, NCYC %.4g, other CPI %.2f [verilator-megaboom-rtl-sampled]' % (fn, ipa, iters, ncyc, oc))
for g, seeds in groups.items():
    print('== %s' % g)
    per = {}
    for s, rows in sorted(seeds.items()):
        a, b = e1(rows), e2(rows); per[s] = (a, b)
        rng = random.Random(7); bs1 = sorted(e1([rng.choice(rows) for _ in rows]) for _ in range(4000))
        rng = random.Random(8); bs2 = sorted(e2([rng.choice(rows) for _ in rows]) for _ in range(4000))
        dm = st.mean(r[2] - r[1] for r in rows)
        print('  seed %s n=%d  mean window d %+7.0f cyc | E1 %+6.1f [%+6.1f,%+6.1f] | E2 %+6.1f [%+6.1f,%+6.1f] | E2raw(no work corr.) %+6.1f per iter' % (
            s, len(rows), dm, a, bs1[100], bs1[3899], b, bs2[100], bs2[3899], e2(rows, 0.0)))
    ks = sorted(per)
    for k, name in ((0, 'E1'), (1, 'E2')):
        v = [per[s][k] for s in ks]; m = st.mean(v)
        if len(v) >= 2:
            sd = st.stdev(v); h = T975.get(len(v) - 1, 2.0) * sd / math.sqrt(len(v))
            rng = random.Random(11); fn_ = e1 if k == 0 else e2; bb = []
            for _ in range(4000):
                ss = [rng.choice(ks) for _ in ks]
                bb.append(st.mean(fn_([rng.choice(seeds[s]) for _ in seeds[s]]) for s in ss))
            bb.sort()
            print('  %s mean over %d seeds %+6.1f  sd(seeds) %.1f  t95 [%+6.1f,%+6.1f]  boot2 [%+6.1f,%+6.1f]  ratio %.4f [%.4f,%.4f]' % (
                name, len(v), m, sd, m - h, m + h, bb[100], bb[3899], ratio(m), ratio(m - h), ratio(m + h)))
        else:
            print('  %s single seed %+6.1f  ratio %.4f' % (name, m, ratio(m)))
