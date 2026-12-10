#!/usr/bin/env python3
"""screensum.py: table of screened variants (results/screen). est cycles = model CPI over the first 10e9 insns of the TEST run
(sampled 2M per 50M) x exact whole-run instruction count; ratio vs stock. [model] + [qemu-icount]. SCREEN ONLY (test input = the
profiling input of the bform policies: in-sample)."""
import glob, os, re, collections
D = os.path.dirname(os.path.abspath(__file__)) + '/../results/screen/'
def kv(line): return dict(x.split('=', 1) for x in line.split() if '=' in x)
R = collections.defaultdict(dict)
for p in sorted(glob.glob(D + '*.prof')):
    name = os.path.basename(p)[:-5]; m = re.match(r'(\w+?)_(.+?)(_\d-\d)?$', name); b, pol, part = m.group(1), m.group(2), m.group(3) or ''
    c = p[:-5] + '.cnt'
    if not os.path.exists(c): continue
    I = kv(open(p).read().strip().splitlines()[-1]); C = open(c).read().split()
    N = int(C[1]); md5 = C[-1].split('=')[1]
    cpi = int(I['cyc_real']) / int(I['t_insns']); mpki = 1000 * int(I['miss']) / int(I['insns'])
    r = R[b].setdefault(pol, dict(cyc=0, N=0, md5='', mpki=[]))
    r['cyc'] += cpi * N; r['N'] += N; r['md5'] += md5[:4]; r['mpki'].append(mpki)
for b in sorted(R):
    st = R[b].get('stock')
    for pol, r in sorted(R[b].items(), key=lambda x: x[0] != 'stock'):
        ap = open(D + '%s_%s.applied' % (b, pol)).read().strip() if os.path.exists(D + '%s_%s.applied' % (b, pol)) else ''
        print('%-10s %-8s cyc_ratio %s  insn_ratio %s  model_mpki %s  out %s  %s' % (b, pol,
              '%.4f' % (r['cyc'] / st['cyc']) if st else '  -   ', '%.4f' % (r['N'] / st['N']) if st else '  -  ',
              '/'.join('%.2f' % x for x in r['mpki']), '-', ap))
