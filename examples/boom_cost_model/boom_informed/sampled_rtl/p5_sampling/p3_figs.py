#!/usr/bin/env python3
"""Poster figures for the sampled-RTL estimator (inputs: results/p3_rows.json, results/p3_ablate_*.json). No SPEC material."""
import json, math, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = sys.argv[1] if len(sys.argv) > 1 else 'results/'
rows = json.load(open(R + 'p3_rows.json'))
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
# 1: tool vs F2 scatter
fig, ax = plt.subplots(figsize=(5.2, 5.2))
mk = {'posthoc': ('o', 'none'), 'posthoc-rematch': ('s', 'none'), 'outofsample': ('^', '#555'), 'blind': ('D', 'k')}
lab = {'posthoc': 'A, protocol fixed (F2 known)', 'posthoc-rematch': 'gap re-match after F2', 'outofsample': 'planned before F2', 'blind': 'tool value before F2 row'}
seen = set()
for r in rows:
    m, fc = mk[r['blind']]
    ax.plot(r['f2'], r['tool'], m, mfc=fc, mec='k', ms=6, label=None if r['blind'] in seen else lab[r['blind']]); seen.add(r['blind'])
lo, hi = 0.89, 1.18
ax.plot([lo, hi], [lo, hi], 'k-', lw=0.8); ax.fill_between([lo, hi], [lo * 0.974, hi * 0.974], [lo * 1.035, hi * 1.035], color='0.9', zorder=0, label='v1 95% PI [-2.6%, +3.5%]')
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_xlabel('FPGA (FireSim F2) cycles, variant / stock'); ax.set_ylabel('sampled RTL estimate')
ax.set_title('Sampled MegaBOOM RTL vs FPGA, %d ratios, 10 SPEC int' % len(rows), fontsize=11); ax.legend(fontsize=8, loc='upper left', frameon=False)
fig.tight_layout(); fig.savefig(R + 'fig/tool_vs_f2.png', dpi=200); fig.savefig(R + 'fig/tool_vs_f2.svg')
# 2: ablation of information
ab = json.load(open(R + 'p3_ablate_all.json'))['est']
names = [('null', 'none\n(ratio=1)'), ('static', 'static rule\n(per setting)'), ('program-only', 'program only\n(instr. count)'), ('hardware-only', 'hardware only\n(RTL CPI)'), ('both', 'program x\nhardware')]
fig, ax = plt.subplots(figsize=(6.2, 3.6))
v = [100 * ab[k]['rms'] for k, _ in names]
b = ax.bar(range(5), v, color=['0.85', '0.75', '0.6', '0.45', '0.1'], edgecolor='k')
for i, (k, _) in enumerate(names): ax.text(i, v[i] + 0.1, '%.1f%%\nsign %s' % (v[i], ab[k]['sign']), ha='center', va='bottom', fontsize=8)
ax.set_xticks(range(5)); ax.set_xticklabels([n for _, n in names], fontsize=9); ax.set_ylabel('rms error vs FPGA (%)'); ax.set_ylim(0, 6.2)
ax.set_title('Predicting a compiler variant\'s FPGA speedup (36 ratios)', fontsize=11)
fig.tight_layout(); fig.savefig(R + 'fig/ablation_rms.png', dpi=200); fig.savefig(R + 'fig/ablation_rms.svg')
# 3: per-benchmark selection
se = json.load(open(R + 'p3_ablate_AFss.json'))['select']
keys = [('fixed A', 'fixed A'), ('fixed Fss', 'fixed F**'), ('static (LOO best single setting)', 'static LOO'), ('program-only', 'program only'), ('hardware-only', 'hardware only'), ('both', 'program x hw'), ('oracle (F2)', 'oracle')]
fig, ax = plt.subplots(figsize=(6.2, 3.4))
v = [100 * (se[k]['geomean'] - 1) for k, _ in keys]
ax.bar(range(len(keys)), v, color=['0.85'] * 5 + ['0.1', '0.5'], edgecolor='k'); ax.axhline(0, color='k', lw=0.8)
for i, x in enumerate(v): ax.text(i, x + (0.15 if x >= 0 else -0.15), '%+.1f%%' % x, ha='center', va='bottom' if x >= 0 else 'top', fontsize=8)
ax.set_xticks(range(len(keys))); ax.set_xticklabels([n for _, n in keys], fontsize=8, rotation=15); ax.set_ylabel('FPGA geomean vs stock (%)')
ax.set_title('Per-benchmark choice of {stock, A, F**}, 9 SPEC int (train)', fontsize=11); ax.set_ylim(-2.5, 4)
fig.tight_layout(); fig.savefig(R + 'fig/selection.png', dpi=200); fig.savefig(R + 'fig/selection.svg')
print('ok')
