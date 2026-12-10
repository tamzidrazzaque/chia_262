#!/usr/bin/env python3
"""layfit.py : layout-controlled brute-phase comparison on exchange2 train brute windows (1,5,9,14).
Per job and window: ratio of cycles per unit reference work vs the stock plain logs (pcmp 'matched' per window) and HPM
mispredicts/ki. Groups: stock-order layouts (same digits_2 instructions as stock, code shifted) vs each reordered variant at
several pads. Estimate = mean over windows of (variant layout-mean / stock layout-mean) with a two-level bootstrap
(windows, and layouts within each group). Count/residual split: within-window slope of CPI on mispredicts over stock-order
layouts. [verilator-megaboom-rtl-sampled] (HPM sim); fit = [model]. No SPEC material."""
import sys, os, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, 'rvs'))
src = open(os.path.join(H, 'pcmp.py')).read().split('ap = argparse.ArgumentParser()')[0]; exec(src)
D = os.path.dirname(H); J = D + '/jobs/'; RV = '/scratch/trazzaque/SLICE/boom-research/p5-review-logic-factorial/jobs/'
W = [1, 5, 9, 14]
nr, wr, sr, pr, Nr = load(J + 'refs/ex2s_ref.json:rtl'); REF = wins(wr, sr, pr, 200000)
def get(spec):
    out = {}
    for sp in spec.split('+'):
        try: n, w, s, p, N = load(sp)
        except Exception: continue
        for i, x in wins(w, s, p, 200000).items():
            if i in W: out[i] = ((x['c'] / x['n'] * x['rho']) / (REF[i]['c'] / REF[i]['n'] * REF[i]['rho']),
                                 1000 * x['ev'][0] / x['n'] if x['ev'] else np.nan, x['c'] / x['n'])
    return out
STOCK = {'p0': J + 'refs/ex2s_ref.json:rtl-hpm+' + J + 'ex2s_B0h.json', 'p2': J + 'ex2s_B0_p2.json', 'p6': J + 'ex2s_lay6.json',
         'p12': J + 'ex2s_B0_p12.json', 'p22': J + 'ex2s_lay22.json', 'p42': RV + 'rv_lay42.json'}
if '--with-slc' in sys.argv: STOCK['slc'] = J + 'ex2s_Slc.json'
VAR = {'Bren': {'p0': J + 'ex2s_Bren.json', 'p6': J + 'ex2s_Bren_p6.json', 'p42': J + 'ex2s_Bren_p42.json'},
       'Bbp3': {'p0': J + 'ex2s_Bbp3.json+' + J + 'ex2s_Bbp3h.json', 'p6': J + 'ex2s_Bbp3_p6.json', 'p42': J + 'ex2s_Bbp3_p42.json'},
       'Snsp': {'p0': J + 'ex2s_Snsp.json+' + J + 'ex2s_Bnsp0.json', 'p6': J + 'ex2s_Bnsp_p6.json', 'p42': J + 'ex2s_Bnsp_p42.json'}}
S = {k: get(v) for k, v in STOCK.items()}
S['p0'] = {i: (1.0, S['p0'][i][1] if i in S['p0'] else np.nan, REF[i]['c'] / REF[i]['n']) for i in W}
print('stock-order layouts (ratio vs stock per window; misp/ki):')
for k, v in S.items():
    print('  %-4s ' % k + '  '.join('s%03d %.4f/%5.2f' % (i, v[i][0], v[i][1]) if i in v else 's%03d   -   ' % i for i in W) +
          ('   mean %.4f' % np.mean([v[i][0] for i in W]) if all(i in v for i in W) else ''))
sl = [np.mean([S[k][i][0] for i in W]) for k in S if all(i in S[k] for i in W)]
print('  stock-order layout means: n=%d mean %.4f sd %.4f' % (len(sl), np.mean(sl), np.std(sl, ddof=1)))
# count slope over stock-order layouts (CPI vs misp, window fixed effects)
X, Y = [], []
for i in W:
    pts = [(S[k][i][2] * S[k][i][0] / S['p0'][i][0], S[k][i][1]) for k in S if i in S[k] and not np.isnan(S[k][i][1])]
    pts = [(S[k][i][0] * REF[i]['c'] / REF[i]['n'], S[k][i][1]) for k in S if i in S[k] and not np.isnan(S[k][i][1])]
    if len(pts) < 2: continue
    mc, mm = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
    for c, m in pts: X.append(m - mm); Y.append(c - mc)
X, Y = np.array(X), np.array(Y); slope = X @ Y / (X @ X); res = Y - slope * X
print('within-window slope over stock-order layouts: %.1f cycles/mispredict (n=%d, resid sd %.4f CPI) [model]' % (1000 * slope, len(X), res.std(ddof=1)))
rng = np.random.default_rng(7)
for vn, spec in VAR.items():
    V = {k: get(v) for k, v in spec.items()}
    print(vn + ':')
    for k, v in V.items():
        print('  %-4s ' % k + '  '.join('s%03d %.4f/%5.2f' % (i, v[i][0], v[i][1]) if i in v else 's%03d   -   ' % i for i in W))
    ww = [i for i in W if all(i in V[k] for k in V)]
    sk = [k for k in S if all(i in S[k] for i in ww)]; vk = [k for k in V if all(i in V[k] for i in ww)]
    if not ww: continue
    def est(wi, si, vi):
        return np.mean([np.mean([V[vk[a]][w][0] for a in vi]) / np.mean([S[sk[b]][w][0] for b in si]) for w in wi])
    e0 = est(ww, range(len(sk)), range(len(vk)))
    bs = [est([ww[j] for j in rng.integers(0, len(ww), len(ww))], rng.integers(0, len(sk), len(sk)), rng.integers(0, len(vk), len(vk))) for _ in range(4000)]
    q = np.percentile(bs, [2.5, 97.5])
    vm = [np.mean([V[k][w][0] for w in ww]) for k in vk]
    print('  layout-averaged ratio vs stock-layout mean: %.4f  basic95 [%.4f, %.4f]  (windows %s, %d variant x %d stock layouts; variant layout means %s)'
          % (e0, 2 * e0 - q[1], 2 * e0 - q[0], ww, len(vk), len(sk), ' '.join('%.4f' % x for x in vm)))
    # count / residual split per window, averaged over variant layouts
    for w in ww:
        cs = np.mean([S[k][w][0] * REF[w]['c'] / REF[w]['n'] for k in sk if not np.isnan(S[k][w][1])])
        ms = np.mean([S[k][w][1] for k in sk if not np.isnan(S[k][w][1])])
        cv = np.mean([V[k][w][0] * REF[w]['c'] / REF[w]['n'] for k in vk]); mv = np.mean([V[k][w][1] for k in vk])
        d = cv - cs; ex = slope * (mv - ms) / 1.0
        print('   s%03d dCPI %+.2f%%  dmisp %+.2f/ki  count part %+.2f%%  residual %+.2f%%' % (w, 100 * d / cs, mv - ms, 100 * ex / cs, 100 * (d - ex) / cs))
