#!/usr/bin/env python3
"""rvs_fstrat: function-group regression estimator for sampled RTL windows.

usage: rvs_fstrat.py JOB.json [JOB_B.json] --groups 'g1=REGEX;g2=REGEX' [--fp JOB_fp.json[,JOB_B_fp.json]]
                     [--from 200000] [--seg 100000] [--boot 2000]

Phase-mix variance dominates plain window sampling when a program interleaves short phases with very different
CPI. This estimator removes it with exact whole-run instruction counts per function group N_g ([qemu-icount],
rvs_funcprof / profile/bbmap.txt) and per-group CPI fitted from the simulated windows:
  each window's region [FROM, W+M) is cut into segments of SEG instructions; spike gives the instructions per
  group in every segment (n_sg), the RTL series gives the segment's cycles (c_s); CPI_g = argmin sum_s
  (c_s - sum_g n_sg CPI_g)^2 (non-negative); cycles = sum_g N_g CPI_g. Functions not matching any group form
  'other'. CIs: bootstrap over windows (paired by window id for two jobs).
Assumes CPI_g is roughly context independent (checked by the residuals printed). Labels: cycles and CPIs
[verilator-megaboom-rtl-sampled]; N_g [qemu-icount]. Contains no SPEC material."""
import argparse, bisect, collections, json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvs_pcprof
import rvs_funcprof
import rvsample as R


def group_of(name, groups):
    for g, rx in groups:
        if rx.search(name):
            return g
    return 'other'


def segment_counts(elf, exe, lo, hi, seg, spike=None):
    """per-segment function counts of U-mode instructions [lo, hi) after the restore (spike commit log)"""
    spike = spike or os.environ.get('RVS_SPIKE_BIN', os.path.join(HERE, '..', 'spike', 'bin', 'spike'))
    addrs, names = rvs_pcprof.symbols(exe)
    cmd = ['nice', '-n', '15', spike, '--isa=rv64gc', '-m0x80000000:0x10000000', '-l', '--log-commits', elf]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
    n = 0; segs = []; cur = collections.Counter()
    for ln in p.stderr:
        if not ln.startswith('core'):
            continue
        t = ln.split()
        if len(t) < 4 or t[2] != '0':
            continue
        if n >= lo:
            pc = int(t[3], 16)
            i = bisect.bisect_right(addrs, pc) - 1
            cur[names[i] if i >= 0 else '?'] += 1
            if (n + 1 - lo) % seg == 0:
                segs.append(dict(cur)); cur = collections.Counter()
        n += 1
        if n >= hi:
            break
    p.kill(); p.wait()
    if cur:
        segs.append(dict(cur))
    return segs


def window_data(j, lo_off, seg, tag=''):
    """[(sid, [(cycles, {func: n})...])] for every finished window; spike results cached in the job dir"""
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    cache_p = os.path.join(j['work'], 'fstrat_cache.json')
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    rd = os.path.join(j['work'], 'rtl' + (('-' + tag) if tag else ''))
    out = []
    for s in plan['samples']:
        r = L.parse_rtl_log(os.path.join(rd, 's%03d.log' % s['id']))
        if not r['end'] or not s.get('warm'):
            continue
        M = s.get('len', plan['M']); hi = s['warm'] + M
        lo = max(0, lo_off)
        key = '%d:%d:%d:%d' % (s['id'], lo, hi, seg)
        if key not in cache:
            cache[key] = segment_counts(s['elf'], j['exe'], lo, hi, seg)
            json.dump(cache, open(cache_p, 'w'))
        rows = []
        a = lo
        for fc in cache[key]:
            nn = sum(fc.values()); c = L.window_cycles(r['series'], a, a + nn)
            if c is not None:
                rows.append((c, fc))
            a += nn
        out.append((s['id'], rows))
    return out


def design(data, groups, gnames):
    X = []; y = []; wid = []
    for sid, rows in data:
        for c, fc in rows:
            v = collections.Counter()
            for f, n in fc.items():
                v[group_of(f, groups)] += n
            X.append([v[g] for g in gnames]); y.append(c); wid.append(sid)
    return np.array(X, float), np.array(y, float), np.array(wid)


def nnls_fit(X, y):
    try:
        from scipy.optimize import nnls
        return nnls(X, y)[0]
    except Exception:
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        return np.maximum(b, 0)


MIN_SHARE = 0.02


def wfit(X, y, w):
    """weighted fit; groups with < MIN_SHARE of the sampled instructions get the pooled CPI (not fitted: a
    rarely sampled group would otherwise absorb unrelated cycles, e.g. cold-start effects)"""
    Xw = X * w[:, None]
    pooled = (y * w).sum() / Xw.sum()
    share = Xw.sum(0) / Xw.sum()
    cols = share >= MIN_SHARE
    b = np.full(X.shape[1], pooled)
    if cols.any():
        yr = y - X[:, ~cols] @ b[~cols]
        sw = np.sqrt(w)
        b[cols] = nnls_fit(X[:, cols] * sw[:, None], yr * sw)
    return b, cols, pooled


def fit(X, y, wid, ids):
    w = np.isin(wid, ids).astype(float)
    b, cols, _ = wfit(X, y, w)
    return b, cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job', nargs='+'); ap.add_argument('--groups', required=True)
    ap.add_argument('--fp', help='job(s) whose profile has bbmap.txt (comma-separated, default: the jobs)')
    ap.add_argument('--from', dest='lo', type=int, default=200000, help='first instruction (after restore) measured')
    ap.add_argument('--seg', type=int, default=100000); ap.add_argument('--boot', type=int, default=2000)
    ap.add_argument('--tag', default=''); ap.add_argument('--json')
    ap.add_argument('--min-share', type=float, default=0.02, help='groups below this sampled share use the pooled CPI')
    ap.add_argument('--align-max', type=float, default=0.3, help='flag matched pairs whose group-mix L1 distance exceeds this')
    a = ap.parse_args()
    global MIN_SHARE; MIN_SHARE = a.min_share
    groups = [(kv.split('=', 1)[0], re.compile(kv.split('=', 1)[1])) for kv in a.groups.split(';') if kv]
    gnames = [g for g, _ in groups] + ['other']
    jobs = [R.load_job(p) for p in a.job]
    fps = a.fp.split(',') if a.fp else a.job
    res = []
    for j, fpj in zip(jobs, fps):
        name, cnt = rvs_funcprof.funcprof(fpj)
        Ng = collections.Counter()
        for f, n in cnt.items():
            Ng[group_of(f, groups)] += n
        N = np.array([Ng[g] for g in gnames], float)
        data = window_data(j, a.lo, a.seg, a.tag)
        X, y, wid = design(data, groups, gnames)
        res.append(dict(j=j, N=N, X=X, y=y, wid=wid, ids=sorted(set(wid.tolist()))))
    common = sorted(set.intersection(*[set(r['ids']) for r in res]))
    rng = np.random.default_rng(1)
    for r in res:
        b2, cols = fit(r['X'], r['y'], r['wid'], common)
        r['b'] = b2; r['cyc'] = float(r['N'] @ b2); r['fitted'] = cols.tolist()
        pred = r['X'] @ b2; m = np.isin(r['wid'], common)
        r['r2'] = 1 - ((r['y'][m] - pred[m]) ** 2).sum() / ((r['y'][m] - r['y'][m].mean()) ** 2).sum()
    boots = []
    for _ in range(a.boot):
        ids = rng.choice(common, len(common), replace=True)
        vals = []
        for r in res:
            # bootstrap weights: rows weighted by their window's multiplicity in the resample
            mult = collections.Counter(ids.tolist())
            w = np.array([mult.get(x, 0) for x in r['wid']], float)
            bb, _, _ = wfit(r['X'], r['y'], w)
            vals.append(float(r['N'] @ bb))
        boots.append(vals)
    boots = np.array(boots)
    out = dict(groups=gnames, windows=common, label=R.LABEL, jobs=[])
    for k, r in enumerate(res):
        lo, hi = np.percentile(boots[:, k], [2.5, 97.5])
        T = r['N'].sum()
        print('%s: K=%d windows, %d segments, R^2 %.3f; cycles %.4g [%.4g, %.4g]  CPI %.4f  %s' % (
            r['j']['name'], len(common), int(np.isin(r['wid'], common).sum()), r['r2'], r['cyc'], lo, hi, r['cyc'] / T, R.LABEL))
        for g, n, b, f in zip(gnames, r['N'], r['b'], r['fitted']):
            print('   %-12s N=%15d (%5.2f%%) [qemu-icount]  CPI_g %.4f%s  cycles share %5.2f%%' % (
                g, n, 100 * n / T, b, '' if f else ' (pooled)', 100 * n * b / r['cyc']))
        out['jobs'].append(dict(name=r['j']['name'], N=r['N'].tolist(), cpi_g=r['b'].tolist(), cycles=r['cyc'],
                                ci95=[lo, hi], r2=r['r2']))
    if len(res) == 2:
        rat = boots[:, 0] / boots[:, 1]
        lo, hi = np.percentile(rat, [2.5, 97.5])
        print('cycles(%s)/cycles(%s) = %.4f  bootstrap 95%% [%.4f, %.4f]  %s' % (
            res[0]['j']['name'], res[1]['j']['name'], res[0]['cyc'] / res[1]['cyc'], lo, hi, R.LABEL))
        for g, k in zip(gnames, range(len(gnames))):
            ca, cb = res[0]['N'][k] * res[0]['b'][k], res[1]['N'][k] * res[1]['b'][k]
            print('   %-12s cycles A/B %.4f  contribution to total change %+.2f%%' % (
                g, ca / cb if cb else float('nan'), 100 * (ca - cb) / res[1]['cyc']))
        out['ratio'] = res[0]['cyc'] / res[1]['cyc']; out['ratio_ci95'] = [lo, hi]
        # alignment diagnostic for matched windows: L1 distance between the two binaries' group mixes
        al = {}
        for i in common:
            sh = []
            for r in res:
                v = r['X'][r['wid'] == i].sum(0); sh.append(v / v.sum())
            al[int(i)] = float(np.abs(sh[0] - sh[1]).sum())
        out['align_l1'] = al
        bad = {i: d for i, d in al.items() if d > a.align_max}
        print('   window group-mix L1 distance A vs B: median %.3f; > %.2f (likely misaligned matched pair): %s' % (
            float(np.median(list(al.values()))), a.align_max, ', '.join('s%03d %.2f' % kv for kv in sorted(bad.items())) or 'none'))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
