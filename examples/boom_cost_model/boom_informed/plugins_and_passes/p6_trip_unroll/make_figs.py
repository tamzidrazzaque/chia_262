#!/usr/bin/env python3
"""make_figs.py: poster figures from results/summary.tsv (bench policy source ratio lo hi) and results/ub4_model_vs_rtl.tsv.
Writes results/fig_policies.{png,svg}, results/fig_ub4_model.{png,svg}. No benchmark material (ratios only)."""
import csv, collections, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
C = {'none': '#2a78d6', 'all': '#eb6834', 'program-only': '#1baf7a', 'both': '#eda100'}
LBL = {'none': 'never unroll (hardware-only)', 'all': 'blanket -funroll-loops (F**)', 'program-only': 'program-only rule', 'both': 'program x hardware (this work)'}
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': '#52514e', 'axes.labelcolor': '#0b0b0b', 'xtick.color': '#52514e', 'ytick.color': '#52514e'})
rows = [r for r in csv.DictReader(open('results/summary.tsv'), delimiter='\t') if r['source'] == 'sampled']
benches = list(dict.fromkeys(r['bench'] for r in rows)); pols = ['none', 'all', 'program-only', 'both']
D = {(r['bench'], r['policy']): r for r in rows}
fig, ax = plt.subplots(figsize=(9, 4.2)); w = 0.2
for j, p in enumerate(pols):
    for i, b in enumerate(benches):
        r = D.get((b, p))
        if not r: continue
        v = float(r['ratio']); x = i + (j - 1.5) * w
        ax.bar(x, v - 1, w * 0.9, bottom=1, color=C[p], label=LBL[p] if i == 0 or (b, p) == next(k for k in D if k[1] == p) else None, zorder=2)
        if r['lo']:
            ax.plot([x, x], [float(r['lo']), float(r['hi'])], color='#52514e', lw=1, zorder=3)
        if r.get('note'): ax.text(x, max(v, 1) + 0.004, r['note'], ha='center', fontsize=7, color='#52514e')
ax.axhline(1, color='#0b0b0b', lw=0.8); ax.set_xticks(range(len(benches))); ax.set_xticklabels(benches)
ax.set_ylabel('cycles vs stock GCC 15.1 -O3 (lower = faster)'); ax.grid(axis='y', color='#e4e3df', zorder=0)
h, l = ax.get_legend_handles_labels(); seen = {}; [seen.setdefault(b, a) for a, b in zip(h, l)]
ax.legend(seen.values(), seen.keys(), frameon=False, fontsize=9, ncol=2, loc='upper left')
ax.set_title('Per-loop runtime-unroll policy on MegaBOOM (sampled RTL, SPEC train; profile from test input)', fontsize=11)
for s in ['top', 'right']: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig('results/fig_policies.png', dpi=200); fig.savefig('results/fig_policies.svg')
u = list(csv.DictReader(open('results/ub4_model_vs_rtl.tsv'), delimiter='\t'))
fig, ax = plt.subplots(figsize=(4.6, 4.2))
xs = [float(r['rtl']) for r in u]; ys = [float(r['model']) for r in u]
ax.plot([-500, 450], [-500, 450], color='#a9a8a3', lw=1, ls='--', zorder=1)
ax.scatter(xs, ys, s=60, color='#2a78d6', edgecolor='#fcfcfb', lw=2, zorder=3)
for r, x, y in zip(u, xs, ys): ax.annotate(r['kernel'], (x, y), xytext=(6, -12), textcoords='offset points', fontsize=9, color='#0b0b0b')
ax.set_xlabel('RTL (HPM): change in mispredicts, x8 unroll'); ax.set_ylabel('model what-if from ROLLED binary')
ax.set_title('Predictor what-if vs RTL (ub4)', fontsize=11); ax.grid(color='#e4e3df', zorder=0)
for s in ['top', 'right']: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig('results/fig_ub4_model.png', dpi=200); fig.savefig('results/fig_ub4_model.svg')
print('ok')
