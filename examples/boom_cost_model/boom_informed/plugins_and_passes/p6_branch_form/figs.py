#!/usr/bin/env python3
"""figs.py: poster figures for the branch-form stream (no benchmark material; numbers from results/ and log.md)."""
import os, re, glob, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__)) + '/..'; O = D + '/figs/'
C = dict(blue='#2a78d6', orange='#eb6834', aqua='#1baf7a', yellow='#eda100', magenta='#e87ba4', green='#008300', violet='#6250d6', gray='#8a8984')
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#52514e',
                     'axes.labelcolor': '#0b0b0b', 'xtick.color': '#52514e', 'ytick.color': '#52514e', 'figure.facecolor': '#fcfcfb', 'axes.facecolor': '#fcfcfb'})
def lk(path):
    t = open(path).read(); m = re.search(r'LK-END cycles=(\d+) insns=(\d+) hpm=([\d,]+)', t)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3).split(',')[0])) if m else None
P5 = D + '/../p5-logic-factorial/results/rtl/'
cells = [('stock', P5 + 'lk-S-b3-s0.log', 'gray'), ('GCC FDO', D + '/results/rtl/lk-Sfdo.log', 'gray'), ('-mmovcc bc12', P5 + 'lk-S-m12-s0.log', 'gray'),
         ('lop0', P5 + 'lk-Sl-b3-s0.log', 'gray'), ('tree-loop-if-convert', P5 + 'lk-St-b3-s0.log', 'gray'), ('lop0 + tlic', D + '/results/rtl/lk-Slt.log', 'gray'),
         ('condinc', P5 + 'lk-Sc-b3-s0.log', 'blue'), ('bform HP', D + '/results/rtl/lk-bHP.log', 'aqua'), ('bform ALL', D + '/results/rtl/lk-bALL.log', 'aqua'),
         ('lop0 + condinc (Slc)', P5 + 'lk-Slc-b3-s0.log', 'blue'), ('lop0 + bform H', D + '/results/rtl/lk-lH.log', 'orange'),
         ('lop0 + bform P', D + '/results/rtl/lk-lP.log', 'violet'), ('lop0 + bform HP', D + '/results/rtl/lk-lHP.log', 'aqua'), ('lop0 + bform ALL', D + '/results/rtl/lk-lALL.log', 'aqua')]
rows = [(n, lk(p), c) for n, p, c in cells if os.path.exists(p) and lk(p)]
S = rows[0][1]
fig, ax = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw=dict(width_ratios=[1.3, 1]))
y = np.arange(len(rows))[::-1]
ax[0].barh(y, [r[1][0] / S[0] for r in rows], color=[C[r[2]] for r in rows], height=0.62)
for yi, r in zip(y, rows): ax[0].text(r[1][0] / S[0] + 0.01, yi, '%.3f' % (r[1][0] / S[0]), va='center', fontsize=9, color='#52514e')
ax[0].set_yticks(y); ax[0].set_yticklabels([r[0] for r in rows]); ax[0].set_xlabel('cycles vs stock (RTL, logic kernel)'); ax[0].axvline(1, color='#d6d5cf', lw=1)
ax[0].set_title('exchange2 logic kernel on MegaBOOM RTL', loc='left', fontsize=12)
for r, c in zip(rows, [C[r[2]] for r in rows]):
    ax[1].scatter(r[1][1] / S[1], r[1][2] / S[2], s=60, color=c, edgecolor='#fcfcfb', linewidth=2, zorder=3)
    lab = {'stock': (5, 3), 'lop0': (5, 3), 'GCC FDO': (5, 3), 'condinc': (6, 6), 'bform HP': (6, -12), 'tree-loop-if-convert': (-30, 8),
           '-mmovcc bc12': (-40, 8), 'lop0 + bform ALL': (5, 5), 'lop0 + tlic': (-25, -16), 'bform ALL': (5, -12)}
    if r[0] in lab: ax[1].annotate(r[0], (r[1][1] / S[1], r[1][2] / S[2]), fontsize=8, xytext=lab[r[0]], textcoords='offset points', color='#52514e')
ax[1].set_ylim(0.1, 1.05); ax[1].annotate('lop0 + {condinc, bform H/P/HP}', (0.87, 0.215), fontsize=8, xytext=(-30, -30), textcoords='offset points', color='#52514e')
ax[1].set_xlabel('instructions vs stock'); ax[1].set_ylabel('branch mispredicts vs stock (HPM)'); ax[1].set_title('what each form trades', loc='left', fontsize=12)
fig.tight_layout(); fig.savefig(O + 'kernel_rtl.png', dpi=180)
# exposed cost per mispredict distribution
fig, ax = plt.subplots(figsize=(7, 4.4))
for (b, fs), c in zip([('exchange2', ['exchange2.test']), ('deepsjeng', ['deepsjeng.test']), ('leela', ['leela.test']), ('mcf', ['mcf.test']), ('xz', ['xz1.test', 'xz2.test'])],
                      ['blue', 'orange', 'aqua', 'yellow', 'violet']):
    cc, ww = [], []
    for f in fs:
        for l in open(D + '/prof/' + f):
            x = l.split()
            if x[0] == 'S' and x[1] != '0' and int(x[6]) >= 30: cc.append(float(x[7]) / int(x[6])); ww.append(int(x[4]))
    cc = np.array(cc); ww = np.array(ww, float); o = np.argsort(cc)
    ax.plot(cc[o], np.cumsum(ww[o]) / ww.sum(), color=C[c], lw=2, label=b)
ax.axvline(15.0, color='#8a8984', lw=1, ls='--'); ax.text(15.3, 0.05, 'HPM-fitted constant 15.0', fontsize=8, color='#52514e')
ax.set_xlim(0, 80); ax.set_xlabel('exposed cycles per mispredict at a branch site [trace model]'); ax.set_ylabel('share of mispredicts (CDF)')
ax.legend(frameon=False); ax.set_title('Mispredict cost is a per-branch property', loc='left', fontsize=12)
fig.tight_layout(); fig.savefig(O + 'exposed_cost_cdf.png', dpi=180)
# model vs RTL microkernels
mk = dict(IL=(16.6, 14.7), IE=(9.3, 5.1), GL=(16.6, 8.1), GE=(9.4, 3.1), P0=(11.8, 13.1), P15=(11.6, 12.6), P30=(14.1, 14.9), M10L=(14.1, 14.8),
          M20L=(16.6, 16.1), M20E=(10.5, 12.1), A0=(12.9, 12.6), A30=(13.2, 12.7), LBE=(3.1, 6.0), LBL=(16.9, 14.7), MBE=(0, 0), MBL=(0, 0))
fig, ax = plt.subplots(figsize=(5, 4.6))
for k, (m, r) in mk.items():
    ax.scatter(r, m, s=50, color=C['blue'], edgecolor='#fcfcfb', linewidth=2, zorder=3); ax.annotate(k, (r, m), fontsize=7, xytext=(4, 2), textcoords='offset points', color='#52514e')
ax.plot([0, 18], [0, 18], color='#d6d5cf', lw=1); ax.set_xlabel('RTL extra cycles per mispredict (HPM)'); ax.set_ylabel('trace model exposed cycles per mispredict')
ax.set_title('Exposed-cost model vs RTL (16 kernels)', loc='left', fontsize=11); fig.tight_layout(); fig.savefig(O + 'model_vs_rtl_kernels.png', dpi=180)
#print('ok', [os.path.basename(f) for f in glob.glob(O + '*.png')])
# deepsjeng ablation on sampled RTL (results/*_vs_stockplain.json)
import json
lab = [('dj_rev', 'stock relinked\n(layout control)', 'gray'), ('dj_H', 'H: hardware only', 'orange'), ('dj_P', 'P: program only', 'violet'),
       ('dj_HP', 'HP: both (static\nrecurrence cost)', 'aqua'), ('dj_HP4', 'HP4: both\n(exposed slack)', 'aqua'), ('dj_x_fdo', 'GCC FDO', 'gray'), ('dj_FHP', 'FDO + HP', 'blue')]
rows = [(n, json.load(open(D + '/results/%s_vs_stockplain.json' % j)), c) for j, n, c in lab if os.path.exists(D + '/results/%s_vs_stockplain.json' % j)]
if rows:
    fig, ax = plt.subplots(figsize=(8, 4.6)); x = np.arange(len(rows))
    v = [r[1]['pooled'] for r in rows]; lo = [r[1]['pooled'] - r[1]['ci_pooled'][0] for r in rows]; hi = [r[1]['ci_pooled'][1] - r[1]['pooled'] for r in rows]
    ax.bar(x, [1 - t for t in v], color=[C[r[2]] for r in rows], width=0.6)
    ax.errorbar(x, [1 - t for t in v], yerr=[hi, lo], fmt='none', ecolor='#52514e', lw=1, capsize=3)
    for xi, t, l_, h_ in zip(x, v, lo, hi): ax.text(xi + 0.32, (1 - t), '%+.1f%%' % (100 * (1 - t)), ha='left', va='center', fontsize=9, color='#0b0b0b')
    ax.axhline(0, color='#8a8984', lw=1); ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows], fontsize=8)
    ax.set_ylabel('speedup vs stock (sampled RTL, train)'); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=1))
    ax.set_title('deepsjeng: branch-form selection ablation (3 train windows, 95% CI)', loc='left', fontsize=11)
    fig.tight_layout(); fig.savefig(O + 'deepsjeng_ablation.png', dpi=180)
print('ok', sorted(os.listdir(O)))
