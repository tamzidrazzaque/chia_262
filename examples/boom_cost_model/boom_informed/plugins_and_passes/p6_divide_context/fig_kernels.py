#!/usr/bin/env python3
"""fig_kernels.py RESULTS_DIR : poster figures from fd1 RTL kernel table + dcsim validation (no SPEC material)."""
import sys, os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = sys.argv[1]
rtl, mod = {}, {}
for l in open(os.path.join(R, 'kval_dcsim_vs_rtl.txt')):
    p = l.split()
    if len(p) >= 6 and p[2] == 'RTL' and p[4] == 'model': rtl[(p[0], p[1])] = float(p[3]); mod[(p[0], p[1])] = float(p[5])
lab = {'stock': 'stock (HW div)', 'spec': 'value-spec beta', 'guard': 'q0 guard win', 'spguard': 'spec + guard', 'frr': 'FP-div rave', 'fwin': 'FP-div win',
       'fbeta': 'FP-div beta', 'sp_frr': 'spec + FP-div rave', 'sp_fwin': 'spec + FP-div win', 'sp_frr_g': 'spec+FPdiv rave+guard', 'allf': 'all 3 on FP-div', 'sp_2f': 'spec + 2 on FP-div'}
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
vs = ['stock', 'guard', 'spec', 'frr', 'fwin', 'spguard', 'sp_frr', 'sp_fwin', 'sp_2f', 'allf']
y = [rtl[('uct', v)] for v in vs]
ax[0].barh(range(len(vs)), y, color=['#888' if v == 'stock' else ('#c44' if rtl[('uct', v)] > 1 else '#36c') for v in vs])
ax[0].scatter([mod[('uct', v)] for v in vs], range(len(vs)), marker='|', s=200, color='k', label='dcsim model')
ax[0].set_yticks(range(len(vs))); ax[0].set_yticklabels([lab[v] for v in vs]); ax[0].invert_yaxis(); ax[0].axvline(1, color='k', lw=0.8)
ax[0].set_xlabel('cycles vs stock (UCT-select kernel)'); ax[0].set_title('Divide strategies, MegaBOOM RTL'); ax[0].legend(loc='upper right', bbox_to_anchor=(1.0, 0.93), fontsize=8); ax[0].set_xlim(0, 1.3)
for i, v in enumerate(y): ax[0].text(v + 0.035, i, '%.2f' % v, va='center', fontsize=8)
ks = [('pairs', 'frr', 'throughput-bound\n(2 indep. divides)'), ('dep1', 'frr', 'latency-bound\n(1 divide on a chain)'), ('pairs', 'allf', 'both divides\non FP divider')]
ax[1].bar(range(3), [rtl[(k, v)] for k, v, _ in ks], color=['#36c', '#c44', '#c44'])
ax[1].scatter(range(3), [mod[(k, v)] for k, v, _ in ks], marker='_', s=300, color='k', label='dcsim model')
ax[1].set_xticks(range(3)); ax[1].set_xticklabels([t for _, _, t in ks]); ax[1].axhline(1, color='k', lw=0.8)
ax[1].set_ylabel('cycles vs integer divide'); ax[1].set_title('Same transform (int div -> FP div), three contexts'); ax[1].legend()
for i, (k, v, _) in enumerate(ks): ax[1].text(i, rtl[(k, v)] + 0.03, '%.2f' % rtl[(k, v)], ha='center')
plt.tight_layout(); plt.savefig(os.path.join(R, 'fig', 'fd1_kernels.png'), dpi=160); plt.savefig(os.path.join(R, 'fig', 'fd1_kernels.pdf'))
fig, ax = plt.subplots(figsize=(4.2, 4.2)); xs = [rtl[k] for k in rtl]; ys = [mod[k] for k in rtl]
ax.scatter(xs, ys, s=14); ax.plot([0.3, 2.2], [0.3, 2.2], 'k--', lw=0.8); ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('RTL cycles ratio [verilator-megaboom-rtl-hpm]'); ax.set_ylabel('dcsim prediction [model]'); ax.set_title('36 kernel variants: rms err 2.2%')
plt.tight_layout(); plt.savefig(os.path.join(R, 'fig', 'dcsim_vs_rtl.png'), dpi=160)
print('ok')
