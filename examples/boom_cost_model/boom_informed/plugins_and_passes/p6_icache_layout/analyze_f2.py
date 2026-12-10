#!/usr/bin/env python3
"""analyze_f2.py: apply log.md decision rules to p6x_* F2 rows (fpga_results.tsv, read-only). Prints cycles, instret, CPI, ratio vs p6x_def."""
import csv, re, sys
T = '/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/results/fpga_results.tsv'
rows = {}
for r in csv.reader(open(T), delimiter='\t'):
    if len(r) < 12 or r[1] != '523.xalancbmk_r' or r[11] != 'PASS' or not re.match(r'p6x_|p4stock|xS\d|p4A$|xA\d', r[3]): continue
    rows[r[3]] = (float(r[8]), float(r[9]))
if 'p6x_def' not in rows: sys.exit('no p6x_def row yet: ' + ' '.join(sorted(rows)))
d = rows['p6x_def'][0]
for k, (c, i) in sorted(rows.items()): print('%-18s cyc %.3fG instret %.3fG CPI %.4f ratio_vs_def %.4f' % (k, c / 1e9, i / 1e9, c / i, c / d))
null = [rows[k][0] / d for k in ['p6x_def', 'p6x_rand1', 'p6x_rand2', 'p6x_rand3', 'p6x_rand4'] if k in rows]
lo, hi = min(null), max(null); print('code-only null (n=%d): min %.4f max %.4f range %.4f' % (len(null), lo, hi, hi - lo))
def below(*ks):
    v = [rows[k][0] / d for k in ks if k in rows]
    return len(v) == len(ks) and all(x < lo - (hi - lo) / 2 for x in v)
print('rule1 c3 below null by >half range:', below('p6x_c3', 'p6x_c3_sh1424'))
print('rule2 c3pad(3 shifts) < both c3:', all(k in rows for k in ['p6x_c3pad','p6x_c3pad_sh1424','p6x_c3pad_sh2896','p6x_c3','p6x_c3_sh1424']) and max(rows[k][0] for k in ['p6x_c3pad','p6x_c3pad_sh1424','p6x_c3pad_sh2896']) < min(rows[k][0] for k in ['p6x_c3','p6x_c3_sh1424']))
print('rule4 static below null min:', rows.get('p6x_static', (1e30,))[0] / d < lo)
