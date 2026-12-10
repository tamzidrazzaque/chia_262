#!/usr/bin/env python3
"""fit_ub4.py: calibrate the 2 free constants of the unroll cycle model on ub4 RTL data (p5-closures, 4 layouts),
with the mispredict penalty fixed at the HPM-measured 15.0 cycles:
  dcyc = 15*dM + b*dI + c*dT,  dT = change of taken control transfers (rolled: one taken back edge per iteration;
  unrolled x8: one per 8 iterations + 1 dispatch transfer per entry + 1 jump into the main loop per entry with n%8 != 0).
Inputs: RTL logs (cycles, instret, mispredicts per timed call) and the p6prof profile of the rolled kernels (E, iterations, n%8).
Labels: [verilator-megaboom-rtl-hpm] inputs, [model] output."""
import glob, json, re, sys, collections
import numpy as np
R = collections.defaultdict(list)
for f in glob.glob('/scratch/trazzaque/SLICE/boom-research/p5-closures/work/ub4/rtl/ub_L*.log'):
    for l in open(f):
        m = re.match(r'UB4 var=(\S+) .*cyc=(\d+) ins=(\d+) mp=(\d+)', l)
        m = re.match(r'UB4 var=(\S+) warm_cyc=\d+ warm_mp=\d+ cyc=(\d+) ins=(\d+) mp=(\d+)', l)
        if m: R[m.group(1)].append(tuple(map(int, m.groups()[1:])))
d = json.load(open(sorted(glob.glob('work/ub/ub4p.prof.*'))[-1]))
P = {l['key'].split(':')[0][2:]: l for l in d['loops']}
X, Y, names = [], [], []
for k in ['VS', 'VL', 'VM', 'C5', 'C12', 'C40']:
    r = np.mean(R[k + 'R'], axis=0); u = np.mean(R[k + 'U8'], axis=0); p = P[k + 'R']
    E, I = p['entries'] / 2, p['iters'] / 2
    nz = (sum(p['m8']) - p['m8'][0]) / 2
    dT = (I / 8 + E + nz) - I
    dM = u[2] - r[2]; dI = u[1] - r[1]; dc = u[0] - r[0]
    # model (p6prof what-if) split of the mispredict change: in-loop/after-loop vs dispatch chain (per call = /2)
    mL = (p['mU'][2] + p['postU'][2] - p['mR'] - p['postR']) / 2; mD = p['dU'][2] / 2
    X.append([dI, mD]); Y.append(dc - 15 * mL); names.append((k, dc, dM, dI, dT, mL, mD))
X = np.array(X); Y = np.array(Y)
b, c = np.linalg.lstsq(X, Y, rcond=None)[0]  # c = cycles per DISPATCH mispredict (model count)
print('fit: b (cyc per extra instruction) = %.3f  c (cyc per dispatch mispredict) = %.2f; in-loop mispredict fixed 15.0  [model, 6 ub4 pairs]' % (b, c))
for (k, dc, dM, dI, dT, mL, mD), x in zip(names, X):
    print('%-4s RTL dcyc %+7.0f  model %+7.0f   (RTL dM %+5.0f | model dM loop %+5.0f disp %+5.0f | dI %+6.0f)' % (k, dc, 15 * mL + b * x[0] + c * x[1], dM, mL, mD, dI))
json.dump({'b': b, 'md': c, 'mp': 15.0}, open('results/cost_fit_ub4.json', 'w'))
