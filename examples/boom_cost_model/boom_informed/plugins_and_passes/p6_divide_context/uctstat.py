#!/usr/bin/env python3
"""uctstat.py WORK_A WORK_C EXE_A EXE_C FUNC TOTAL_FUNC_INSNS_A N_A_TOTAL_CYC [TOTAL_FUNC_INSNS_C ITERS OTHER_CPI] : phase-targeted matched windows.
With the optional args: per-iteration estimator. FUNC cycles in a window = cyc - OTHER_CPI x (M - func_insns) (other code is
identical in A and C); iterations = func_insns / (TOTAL_FUNC_INSNS/ITERS); d_iter = uC - uA; delta = d_iter x ITERS.
Per window (same marker hit in A and C): measured-M cycles [verilator-megaboom-rtl-sampled] and the number of FUNC
instructions inside the measured M of A and C (spike commit log, rvs_pcprof). Cost per A FUNC-instruction
c = sum(cyc_C - cyc_A) / sum(func_insns_A); whole-program delta = c x TOTAL_FUNC_INSNS_A [qemu-icount]; ratio vs
N_A_TOTAL_CYC (e.g. the F2 A train cycles). Bootstrap over windows. No SPEC material."""
import sys, os, json, random, subprocess, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rvs'))
import rvs_lib as L
P3 = '/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/code/rvs_pcprof.py'
wa, wc, ea, ec, fn, tot, ncyc = sys.argv[1:8]; tot = float(tot); ncyc = float(ncyc)
EXT = len(sys.argv) > 8
if EXT: totc, iters, oc = float(sys.argv[8]), float(sys.argv[9]), float(sys.argv[10]); ipa, ipc = tot / iters, totc / iters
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
    if not os.path.exists(cache):
        o = subprocess.run(['nice', '-n', '15', 'python3', P3, os.path.join(w, 'elf', 's%03d.elf' % i), exe, '--warm', str(warm), '--len', str(M), '--top', '400'], capture_output=True, text=True).stdout
        open(cache, 'w').write(o)
    for ln in open(cache):
        if fn in ln: return float(ln.split('%')[0]) / 100 * M
    return 0.0
A, C = win(wa), win(wc); ids = sorted(set(A) & set(C))
rows = []
for i in ids:
    fa = fins(wa, i, ea, A[i][1], A[i][2]); fc = fins(wc, i, ec, C[i][1], C[i][2])
    rows.append((i, A[i][0], C[i][0], fa, fc)); print('  s%03d  A %9.0f  C %9.0f  C/A %.4f  d %+8.0f   %s insns A %7.0f C %7.0f  d/insnA %+.3f' % (i, A[i][0], C[i][0], C[i][0] / A[i][0], C[i][0] - A[i][0], fn[:20], fa, fc, (C[i][0] - A[i][0]) / fa if fa else float('nan')))
def est(rs):
    sf = sum(r[3] for r in rs); sd = sum(r[2] - r[1] for r in rs)
    return sd / sf if sf else float('nan')
if not rows: sys.exit('no paired windows yet')
if EXT:
    M = 200000
    def it_est(rs):
        uA = sum(r[1] - oc * (M - r[3]) for r in rs) / sum(r[3] / ipa for r in rs)
        uC = sum(r[2] - oc * (M - r[4]) for r in rs) / sum(r[4] / ipc for r in rs)
        return uA, uC
    uA, uC = it_est(rows); rng2 = random.Random(2)
    bd = sorted((lambda t: t[1] - t[0])(it_est([rng2.choice(rows) for _ in rows])) for _ in range(10000))
    print('per-iteration (other CPI %.2f; %.2f A / %.2f C insns per iteration): A %.1f cyc, C %.1f cyc, d %+.1f boot95 [%+.1f, %+.1f] -> delta %+.3e = ratio %.4f [%.4f, %.4f]' % (
        oc, ipa, ipc, uA, uC, uC - uA, bd[250], bd[9749], (uC - uA) * iters, 1 + (uC - uA) * iters / ncyc, 1 + bd[250] * iters / ncyc, 1 + bd[9749] * iters / ncyc))
def estc(rs, o):
    sf = sum(r[3] for r in rs); sd = sum(r[2] - r[1] + o * (r[4] - r[3]) for r in rs)
    return sd / sf
OC = float(os.environ.get('OTHER_CPI', '0.7'))
for o in (OC - 0.2, OC, OC + 0.2):
    cc = estc(rows, o); rq = random.Random(3); bq = sorted(estc([rq.choice(rows) for _ in rows], o) for _ in range(10000))
    print('work-corrected (C window covers fC-fA fewer other insns, at CPI %.2f): cost per A insn %+.3f [%+.3f, %+.3f] -> ratio %.4f [%.4f, %.4f]' % (
        o, cc, bq[250], bq[9749], 1 + cc * tot / ncyc, 1 + bq[250] * tot / ncyc, 1 + bq[9749] * tot / ncyc))
c = est(rows); rng = random.Random(1); bs = sorted(est([rng.choice(rows) for _ in rows]) for _ in range(10000))
print('n=%d  cost per A %s-insn %+.3f cyc  boot95 [%+.3f, %+.3f]  -> whole-program delta %+.3e cyc = ratio %.4f [%.4f, %.4f] vs %.4g cyc' % (
    len(rows), fn[:20], c, bs[250], bs[9749], c * tot, 1 + c * tot / ncyc, 1 + bs[250] * tot / ncyc, 1 + bs[9749] * tot / ncyc, ncyc))
