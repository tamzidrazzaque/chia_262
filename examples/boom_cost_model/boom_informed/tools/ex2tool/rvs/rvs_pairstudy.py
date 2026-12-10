#!/usr/bin/env python3
"""rvs_pairstudy: offline study of A/B speedup estimation error from two FULL RTL runs (ground truth).

Windows are drawn from the full-run (cycle, instret) series (in-context, i.e. perfectly warm), so the study isolates
sampling error.  Compares
  unpaired: independent systematic samples in each binary, ratio of the two whole-program estimates;
  matched : systematic points in binary B, mapped to binary A at the same fraction between common markers
            (piecewise-linear progress map built from marker icounts that are identical program points).
usage: rvs_pairstudy.py FULL_A.log FULL_B.log MARKERS_A MARKERS_B [--trials N]
MARKERS_x: text files with one icount per line (all hits of all marker functions, any order; same count in both).
Contains no SPEC material."""
import argparse, bisect, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rvs_lib as L


def load_marks(p):
    return sorted(int(x.split()[-1]) for x in open(p).read().strip().splitlines())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('fa'); ap.add_argument('fb'); ap.add_argument('ma'); ap.add_argument('mb')
    ap.add_argument('--trials', type=int, default=2000)
    ap.add_argument('--offset-a', type=int, default=0, help='full-run instret = icount - offset')
    ap.add_argument('--offset-b', type=int, default=0)
    a = ap.parse_args()
    A = L.parse_rtl_log(a.fa); B = L.parse_rtl_log(a.fb)
    Na, Nb = int(A['end']['uins']), int(B['end']['uins'])
    Ta, Tb = int(A['end']['ucyc']), int(B['end']['ucyc'])
    truth = Ta / Tb
    ma = [0] + load_marks(a.ma) + [Na]; mb = [0] + load_marks(a.mb) + [Nb]
    assert len(ma) == len(mb), 'marker counts differ'
    rng = random.Random(5)
    out = dict(truth_ratio=truth, Ta=Ta, Tb=Tb, Na=Na, Nb=Nb, n_markers=len(ma) - 2, study={})

    def cpi(series, s, M):
        return L.window_cycles(series, s, s + M) / M

    def mapb2a(t):
        i = bisect.bisect_right(mb, t) - 1
        i = min(i, len(mb) - 2)
        f = (t - mb[i]) / max(1, mb[i + 1] - mb[i])
        rho = (ma[i + 1] - ma[i]) / max(1, mb[i + 1] - mb[i])   # local A insns per B insn
        return int(ma[i] + f * (ma[i + 1] - ma[i])), rho

    for M in (20000, 50000, 100000):
        for K in (5, 10, 20, 40):
            res = {}
            for mode in ('unpaired', 'matched', 'matched_w'):
                errs = []; cover = 0
                for _ in range(a.trials):
                    xb = []; xa = []
                    for k in range(K):
                        tb = int((Nb - M) * (k + rng.random()) / K)
                        xb.append(cpi(B['series'], tb, M))
                        rho = 1.0
                        if mode != 'unpaired':
                            ta, rho = mapb2a(tb); ta = min(ta, Na - M - 1)
                        else:
                            ta = int((Na - M) * (k + rng.random()) / K)
                        c = cpi(A['series'], ta, M)
                        # matched_w: cycles of A per B instruction at this program point = rho * CPI_A
                        xa.append(c * rho * Nb / Na if mode == 'matched_w' else c)
                    mA, mB = sum(xa) / K, sum(xb) / K
                    r = (Na * mA) / (Nb * mB)
                    # delta-method CI (successive-difference variances; covariance only when paired)
                    vA = L.systematic_se(xa) ** 2; vB = L.systematic_se(xb) ** 2
                    cov = 0.0
                    if mode != 'unpaired':
                        cov = sum((xa[i] - xa[i - 1]) * (xb[i] - xb[i - 1]) for i in range(1, K)) / (2 * (K - 1)) / K
                    rel = max(0.0, vA / mA ** 2 + vB / mB ** 2 - 2 * cov / (mA * mB))
                    hw = L.tq(K - 1) * r * math.sqrt(rel)
                    if mode != 'unpaired':
                        # ratio-estimator variance from paired residuals d_k = xa_k - (mA/mB) xb_k
                        rr = mA / mB
                        d = [xa[i] - rr * xb[i] for i in range(K)]
                        md = sum(d) / K
                        se_rr = math.sqrt(sum((x - md) ** 2 for x in d) / (K - 1) / K) / mB
                        hw = L.tq(K - 1) * se_rr * Na / Nb
                    errs.append(r / truth - 1)
                    cover += abs(r - truth) <= hw
                res[mode] = dict(rms=math.sqrt(sum(e * e for e in errs) / len(errs)),
                                 p95abs=sorted(abs(e) for e in errs)[int(0.95 * len(errs))],
                                 bias=sum(errs) / len(errs), ci_coverage=cover / a.trials)
            out['study']['M%d_K%d' % (M, K)] = res
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
