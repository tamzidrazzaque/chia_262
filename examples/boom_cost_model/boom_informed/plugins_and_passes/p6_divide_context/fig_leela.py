#!/usr/bin/env python3
"""fig_leela.py OUTDIR : poster figures for the divide-context study (numbers transcribed from log.md; no SPEC material)."""
import sys, os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
O = sys.argv[1]; os.makedirs(O, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#52514e', 'axes.labelcolor': '#0b0b0b', 'xtick.color': '#52514e', 'ytick.color': '#52514e'})
C1, C2, GR = '#2a78d6', '#eb6834', '#b9b8b2'
# (1) leela ablation: measured per-child saving (sampled RTL, work-corrected) vs pre-registered model, + isolated replay
arms = ['hw rule\n(guard, no profile)', 'HW model\n(FP-div, no profile)', 'program only\n(value profile = FDO)', 'both\n(profile + HW model)']
meas = [0.2, -8.8, -13.0, -13.8]; lo = [-1.1, -10.4, -14.6, -16.1]; hi = [1.3, -6.9, -11.7, -11.6]
pred = [-2.6, -12.0, -13.5, -21.9]; replay = [None, -9.4, -11.9, -16.2]
fig, ax = plt.subplots(figsize=(7.2, 3.8)); x = range(4); w = 0.26
ax.bar([i - w for i in x], pred, w, color=GR, label='model, pre-registered')
ax.bar(x, meas, w, color=C1, yerr=[[m - l for m, l in zip(meas, lo)], [h - m for m, h in zip(meas, hi)]], capsize=3, ecolor='#0b0b0b', label='in situ: sampled RTL, train')
ax.bar([i + w for i in x if replay[i] is not None], [r for r in replay if r is not None], w, color=C2, label='isolated replay of real code (RTL)')
for i in x: ax.text(i, min(meas[i], lo[i]) - 1.2, '%+.1f' % meas[i], ha='center', fontsize=9)
ax.axhline(0, color='#52514e', lw=0.8); ax.set_xticks(list(x)); ax.set_xticklabels(arms, fontsize=8.5)
ax.set_ylabel('cycles saved per child (negative = faster)'); ax.set_ylim(-25, 3)
ax.set_title('leela uct_select_child: which division decision?\nwhole program: hw 1.000, HW model 0.992, program 0.988, both 0.988 x stock', fontsize=10)
ax.legend(fontsize=8, loc='lower left', frameon=False); ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout(); plt.savefig(os.path.join(O, 'leela_ablation.png'), dpi=170); plt.savefig(os.path.join(O, 'leela_ablation.pdf'))
# (2) occupancy sweep: two unpipelined dividers
k = ['k=0', '4', '8', '14', '20', 'q0']
intd = [7.5, 11.3, 15.2, 21.2, 27.2, 68.3]; chain = [9.4, 13.4, 17.3, 23.3, 29.3, 70.4]
fig, ax = plt.subplots(1, 2, figsize=(8.4, 3.4))
ax[0].plot(range(6), intd, 'o-', color=C1, lw=2, label='integer divider (throughput)')
ax[0].plot(range(6), chain, 's--', color=C1, lw=1.5, label='integer divider (dependent chain)')
ax[0].axhline(20.2, color=C2, lw=2, label='FP divider, throughput (any k)'); ax[0].axhline(37.5, color=C2, lw=1.5, ls='--', label='FP divider, dependent chain')
ax[0].set_xticks(range(6)); ax[0].set_xticklabels(k); ax[0].set_xlabel('operand gap msb(a)-msb(d)'); ax[0].set_ylabel('cycles per s32 divide'); ax[0].set_yscale('log')
ax[0].set_title('Two unpipelined dividers on MegaBOOM (RTL)', fontsize=10); ax[0].legend(fontsize=7, frameon=False)
one = [1.35, 0.90, 0.67, 0.50, 0.50, 0.50]; alone = [2.73, 1.78, 1.32, 0.95, 0.74, 0.30]; ch = [3.98, 2.80, 2.16, 1.61, 1.28, 0.53]
ax[1].plot(range(6), one, 'o-', color=C1, lw=2, label='2 divides/iter, move 1'); ax[1].plot(range(6), alone, '^-', color='#1baf7a', lw=2, label='1 divide/iter, move it')
ax[1].plot(range(6), ch, 's-', color=C2, lw=2, label='divide on a dependence chain'); ax[1].axhline(1, color='#52514e', lw=0.8)
ax[1].set_xticks(range(6)); ax[1].set_xticklabels(k); ax[1].set_yscale('log'); ax[1].set_ylabel('cycles vs integer divide'); ax[1].set_xlabel('operand gap')
ax[1].set_title('Same rewrite, sign set by context + values', fontsize=10); ax[1].legend(fontsize=7, frameon=False)
for a in ax: a.spines[['top', 'right']].set_visible(False)
plt.tight_layout(); plt.savefig(os.path.join(O, 'fdiv_sweep.png'), dpi=170); plt.savefig(os.path.join(O, 'fdiv_sweep.pdf'))
print('ok')
