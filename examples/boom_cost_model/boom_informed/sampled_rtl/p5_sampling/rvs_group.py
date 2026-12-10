#!/usr/bin/env python3
"""rvs_group: multi-invocation, multi-marker matched A/B sampling on top of rvsample.py (p5-sampling).

A *group* is one benchmark = one or more invocations (separate processes, e.g. SPEC gcc's 3 inputs), each run by a
reference binary (normally stock) and one or more variant binaries. Group file (JSON):
  {"name": "gcc", "ref": "stock", "variants": ["A", "Ap"], "inv": ["gcc1", "gcc2", "gcc3"], "jobdir": "/abs/jobs"}
job file of invocation I and binary V = <jobdir>/<I>_<V>.json (rvsample.py job format). An explicit map
"jobs": {"<I>_<V>": "/abs/path.json"} overrides the naming rule (used to re-analyse older jobs).

Sub-commands
  choose GROUP   pick up to --n marker functions per invocation from the REFERENCE profile only (bbmap + 100M BBVs):
                 function symbols present by name in all binaries, entry TB executed >= --min times; greedy
                 maximisation of the number of BBV intervals in which some chosen marker is entered >= --minper times.
                 Writes <ref work>/markers.json.
  plan GROUP     systematic windows over the concatenated reference instruction stream: K_i = max(2, round(K N_i/N))
                 per invocation, one uniformly placed window per stratum (seed). Writes <ref work>/plan.json.
  match GROUP    for each variant: common program points = union over markers with identical hit counts of the hits
                 h % E == 0 (E = max of both final thinning steps) in markers_all.txt, ordered by reference icount,
                 non-monotone points dropped (longest increasing subsequence); each reference start is mapped to the
                 same fraction between its bracketing points. Writes <variant work>/plan.json (+ rho, bracket span).
  pool GROUP     pooled estimator: T_V = sum_i N_V,i * CPI_V,i with N exact [qemu-icount] and CPI_V,i = cycles/insns
                 over [--from, W+M) of all matched windows of invocation i; ratio T_V / T_ref, basic bootstrap CI
                 (pairs resampled within invocation). Prints per-invocation detail. [verilator-megaboom-rtl-sampled]
Reference profile:  rvsample.py profile REF.json --interval 100000000
Reference markers+checkpoints in ONE pass:  rvsample.py ckpt REF.json --marker f1,f2,.. --mall 20000 (after plan)
Variant: rvsample.py profile VAR.json --interval 100000000 --marker f1,f2,.. --mall 20000 ; match ; ckpt ; build ; run
Contains no SPEC material."""
import argparse, bisect, collections, json, math, os, random, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvsample as R

LABEL = '[verilator-megaboom-rtl-sampled]'


def load_group(p):
    g = json.load(open(p))
    g.setdefault('jobdir', os.path.dirname(os.path.abspath(p)))
    g.setdefault('jobs', {})
    return g


def job(g, inv, var):
    k = '%s_%s' % (inv, var)
    return R.load_job(g['jobs'].get(k, os.path.join(g['jobdir'], k + '.json')))


def symtab(exe):
    nm = os.environ.get('RVS_NM', 'riscv64-unknown-linux-gnu-nm')
    out = subprocess.run([nm, exe], capture_output=True, text=True).stdout
    d = {}
    for ln in out.splitlines():
        t = ln.split()
        if len(t) == 3 and t[1] in 'tT':
            d.setdefault(t[2], int(t[0], 16))
    return d


def read_mall(d):
    """markers_all.txt + trailer of syscalls.txt in directory d -> (points {(m,h): icount}, hits[m], every[m])"""
    hits, every = {}, {}
    for ln in open(os.path.join(d, 'syscalls.txt')):
        if ln.startswith('# mall '):
            t = ln.split()
            m = int(t[2]); hits[m] = int(t[4].split('=')[1]); every[m] = int(t[5].split('=')[1])
    pts = {}
    with open(os.path.join(d, 'markers_all.txt')) as f:
        for ln in f:
            m, h, c = ln.split()
            pts[(int(m), int(h))] = int(c)
    return pts, hits, every


def lis_keep(vals):
    """indices of a longest strictly increasing subsequence of vals"""
    tails, tidx, prev = [], [], [-1] * len(vals)
    for i, v in enumerate(vals):
        k = bisect.bisect_left(tails, v)
        if k == len(tails):
            tails.append(v); tidx.append(i)
        else:
            tails[k] = v; tidx[k] = i
        prev[i] = tidx[k - 1] if k > 0 else -1
    out, i = [], tidx[-1] if tidx else -1
    while i >= 0:
        out.append(i); i = prev[i]
    return out[::-1]


def common_points(dref, dvar, Nref, Nvar):
    pr, hr, er = read_mall(dref)
    pv, hv, ev = read_mall(dvar)
    ok = [m for m in hr if hv.get(m) == hr[m] and hr[m] > 0]
    bad = {m: (hr.get(m), hv.get(m)) for m in set(hr) | set(hv) if m not in ok}
    pts = []
    for m in ok:
        E = max(er[m], ev[m])
        for h in range(E, hr[m] + 1, E):
            a, b = pr.get((m, h)), pv.get((m, h))
            if a is not None and b is not None:
                pts.append((a, b, m, h))
    pts.sort()
    # drop duplicate reference positions, then non-monotone variant positions
    ded = []
    for p in pts:
        if ded and ded[-1][0] == p[0]:
            continue
        ded.append(p)
    keep = lis_keep([p[1] for p in ded])
    pts = [(0, 0, -1, 0)] + [ded[i] for i in keep] + [(Nref, Nvar, -1, 0)]
    return pts, dict(markers_ok=ok, markers_bad=bad, n_points=len(pts) - 2, n_dropped=len(ded) - len(keep))


def cmd_choose(g, a):
    for inv in g['inv']:
        jr = job(g, inv, g['ref'])
        syms = [symtab(job(g, inv, v)['exe']) for v in [g['ref']] + g['variants']]
        common = set(syms[0])
        for s in syms[1:]:
            common &= set(s)
        # entry counts and per-interval entries from the reference profile
        tbs = {}
        for ln in open(os.path.join(jr['work'], 'profile', 'bbmap.txt')):
            idx, pc, n, c = ln.split()
            tbs[int(idx)] = (int(pc, 16), int(n), int(c))
        addr2name = {syms[0][f]: f for f in common}
        entry_tb = {}  # idx -> name
        for idx, (pc, n, c) in tbs.items():
            if pc in addr2name:
                entry_tb[idx] = addr2name[pc]
        tot = collections.Counter()
        for idx, f in entry_tb.items():
            tot[f] += tbs[idx][2] // tbs[idx][1]
        cand = [f for f, c in tot.items() if c >= a.min]
        cover = {f: set() for f in cand}
        per = collections.defaultdict(collections.Counter)
        nint = 0
        for k, ln in enumerate(open(os.path.join(jr['work'], 'profile', 'bbv.txt'))):
            nint += 1
            for tok in ln.split():
                if not tok.startswith(':'):
                    continue
                _, idx, c = tok.split(':')
                idx = int(idx)
                f = entry_tb.get(idx)
                if f in cover:
                    per[f][k] += int(c) // tbs[idx][1]
        for f in cand:
            cover[f] = {k for k, c in per[f].items() if c >= a.minper}
        chosen, covered = [], set()
        while len(chosen) < a.nmark:
            best = max((f for f in cand if f not in chosen), key=lambda f: (len(cover[f] - covered), tot[f]), default=None)
            if best is None:
                break
            chosen.append(best); covered |= cover[best]
        info = dict(markers=chosen, entries={f: tot[f] for f in chosen}, intervals=nint, covered=len(covered),
                    rule='min=%d minper=%d nmark=%d' % (a.min, a.minper, a.nmark))
        json.dump(info, open(os.path.join(jr['work'], 'markers.json'), 'w'), indent=1)
        print('choose %s: %s  coverage %d/%d intervals' % (inv, ','.join('%s(%d)' % (f, tot[f]) for f in chosen),
                                                          len(covered), nint))


def cmd_plan(g, a):
    refs = [job(g, inv, g['ref']) for inv in g['inv']]
    Ns = [json.load(open(os.path.join(j['work'], 'profile.json')))['icount'] for j in refs]
    N = sum(Ns)
    for i, (j, Ni) in enumerate(zip(refs, Ns)):
        prof = json.load(open(os.path.join(j['work'], 'profile.json')))
        Ki = max(a.kmin, int(round(a.n * Ni / N)))
        rng = random.Random(a.seed * 1000 + i)
        W, M = a.warm, a.len
        lo = W; span = Ni - M - W
        samples = []
        for k in range(Ki):
            s = lo + int(span * (k + rng.random()) / Ki)
            s2 = R.place(s, W, M, prof['unsafe'], lo, Ni)
            if s2 is not None:
                samples.append(dict(start=s2, stratum=k, weight=1.0 / Ki))
        for k, s in enumerate(samples):
            s['id'] = k; s['ckpt_req'] = s['start'] - W
        plan = dict(method='systematic', matched=True, N=Ni, W=W, M=M, K=len(samples), seed=a.seed, samples=samples,
                    tick=a.tick, group=g['name'])
        json.dump(plan, open(os.path.join(j['work'], 'plan.json'), 'w'), indent=1)
        print('plan %s: N=%d K=%d starts %s' % (j['name'], Ni, len(samples), [x['start'] for x in samples]))


def cmd_match(g, a):
    for inv in g['inv']:
        jr = job(g, inv, g['ref'])
        ref = json.load(open(os.path.join(jr['work'], 'plan.json')))
        Nr = json.load(open(os.path.join(jr['work'], 'profile.json')))['icount']
        dref = os.path.join(jr['work'], a.refdir)
        if not os.path.exists(os.path.join(dref, 'markers_all.txt')):  # per-invocation fallback (ckpt <-> profile)
            alt = os.path.join(jr['work'], 'profile' if a.refdir == 'ckpt' else 'ckpt')
            if os.path.exists(os.path.join(alt, 'markers_all.txt')):
                dref = alt
        for v in g['variants']:
            jv = job(g, inv, v)
            prof = json.load(open(os.path.join(jv['work'], 'profile.json')))
            Nv = prof['icount']
            pts, info = common_points(dref, os.path.join(jv['work'], 'profile'), Nr, Nv)
            xs = [p[0] for p in pts]
            samples = []
            for s in ref['samples']:
                t = s['start']
                i = max(0, min(len(pts) - 2, bisect.bisect_right(xs, t) - 1))
                (a0, b0, _, _), (a1, b1, _, _) = pts[i], pts[i + 1]
                fr = (t - a0) / (a1 - a0) if a1 > a0 else 0.0
                st = int(b0 + fr * (b1 - b0))
                rho = (b1 - b0) / (a1 - a0) if a1 > a0 else 1.0
                st2 = R.place(st, ref['W'], ref['M'], prof['unsafe'], ref['W'], Nv)
                if st2 is None:
                    st2 = min(st, Nv - ref['M'] - 1)
                samples.append(dict(id=s['id'], start=st2, start_interp=st, ckpt_req=st2 - ref['W'], rho=rho,
                                    bracket_ref=a1 - a0, frac=fr, stratum=s.get('stratum', s['id']),
                                    weight=s.get('weight', 1.0 / ref['K'])))
            plan = dict(method='systematic', matched=True, matched_to=jr['name'], N=Nv, W=ref['W'], M=ref['M'],
                        K=len(samples), seed=ref.get('seed'), samples=samples, tick=ref.get('tick', 50000), match=info)
            json.dump(plan, open(os.path.join(jv['work'], 'plan.json'), 'w'), indent=1)
            br = sorted(x['bracket_ref'] for x in samples)
            print('match %s -> %s: points %d (dropped %d), markers ok %s bad %s, N ratio %.5f, bracket median %d max %d, '
                  'rho %s' % (jr['name'], jv['name'], info['n_points'], info['n_dropped'], info['markers_ok'],
                              info['markers_bad'], Nv / Nr, br[len(br) // 2], br[-1],
                              ['%.3f' % x['rho'] for x in samples]))


def window_rows(j, lo, tag=''):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    rd = os.path.join(j['work'], 'rtl' + (('-' + tag) if tag else ''))
    rows = {}
    for s in plan['samples']:
        if 'warm' not in s:
            continue
        r = L.parse_rtl_log(os.path.join(rd, 's%03d.log' % s['id']))
        if not r['end']:
            continue
        hi = s['warm'] + s.get('len', plan['M'])
        c = L.window_cycles(r['series'], lo, hi)
        if c is None:
            continue
        rows[s['id']] = (c, hi - lo)
    return rows


def pool_one(g, v, lo, boot, seed, tag='', tag_ref=None):
    per = []
    for inv in g['inv']:
        jr, jv = job(g, inv, g['ref']), job(g, inv, v)
        Nr = json.load(open(os.path.join(jr['work'], 'profile.json')))['icount']
        Nv = json.load(open(os.path.join(jv['work'], 'profile.json')))['icount']
        rr = window_rows(jr, lo, tag if tag_ref is None else tag_ref); rv = window_rows(jv, lo, tag)
        ids = sorted(set(rr) & set(rv))
        per.append(dict(inv=inv, Nr=Nr, Nv=Nv, ids=ids, rr=rr, rv=rv,
                        K_ref=len(json.load(open(os.path.join(jr['work'], 'plan.json')))['samples'])))

    def est(sel):
        Tr = Tv = 0.0
        for p, ids in zip(per, sel):
            if not ids:
                return None
            cr = sum(p['rr'][i][0] for i in ids) / sum(p['rr'][i][1] for i in ids)
            cv = sum(p['rv'][i][0] for i in ids) / sum(p['rv'][i][1] for i in ids)
            Tr += p['Nr'] * cr; Tv += p['Nv'] * cv
        return Tv / Tr, Tr, Tv
    base = est([p['ids'] for p in per])
    if base is None:
        return None
    rng = random.Random(seed)
    bs = []
    for _ in range(boot):
        sel = [[rng.choice(p['ids']) for _ in p['ids']] for p in per]
        e = est(sel)
        if e:
            bs.append(e[0])
    bs.sort()
    q = lambda f: bs[min(len(bs) - 1, max(0, int(f * len(bs))))]
    r = base[0]
    loo = []
    for k, p in enumerate(per):
        for i in p['ids']:
            sel = [x['ids'] if kk != k else [y for y in x['ids'] if y != i] for kk, x in enumerate(per)]
            e = est(sel)
            if e:
                loo.append(e[0])
    out = dict(variant=v, ratio=r, basic=[2 * r - q(0.975), 2 * r - q(0.025)], pct=[q(0.025), q(0.975)],
               loo=[min(loo), max(loo)] if loo else None, from_=lo, insn_ratio=sum(p['Nv'] for p in per) / sum(p['Nr'] for p in per),
               cpi_ref=base[1] / sum(p['Nr'] for p in per), cpi_var=base[2] / sum(p['Nv'] for p in per),
               inv=[dict(inv=p['inv'], K=len(p['ids']), K_planned=p['K_ref'], Nr=p['Nr'], Nv=p['Nv'],
                         cpi_ref=sum(p['rr'][i][0] for i in p['ids']) / max(1, sum(p['rr'][i][1] for i in p['ids'])),
                         cpi_var=sum(p['rv'][i][0] for i in p['ids']) / max(1, sum(p['rv'][i][1] for i in p['ids'])),
                         win_ratio=[(p['rv'][i][0] / p['rv'][i][1]) / (p['rr'][i][0] / p['rr'][i][1]) for i in p['ids']])
                    for p in per])
    return out


def cmd_pool(g, a):
    res = []
    for v in (a.variants.split(',') if a.variants else g['variants']):
        for lo in [int(x) for x in a.lo.split(',')]:
            o = pool_one(g, v, lo, a.boot, a.seed, a.tag, a.tag_ref)
            if o is None:
                print('pool %s %s: no complete matched pairs' % (g['name'], v)); continue
            res.append(o)
            print('pool %s %s/%s from=%d: %.4f basic[%.4f, %.4f] pct[%.4f, %.4f] loo[%.4f, %.4f]  insn ratio %.4f [qemu-icount]  '
                  'CPI %.4f / %.4f  %s' % (g['name'], v, g['ref'], lo, o['ratio'], *o['basic'], *o['pct'], *o['loo'],
                                           o['insn_ratio'], o['cpi_var'], o['cpi_ref'], LABEL))
            if a.calib:
                cal = json.load(open(a.calib))['summary']
                hs = (math.log(o['basic'][1]) - math.log(o['basic'][0])) / 2   # sampling half-width (log)
                hc = (cal['pi95'][1] - cal['pi95'][0]) / 2                     # calibrated tool-error half-width (log)
                h = math.hypot(hs, hc); rc = o['ratio'] / math.exp(cal['mean'])
                o['total'] = dict(ratio_bias_corrected=rc, ci95=[rc * math.exp(-h), rc * math.exp(h)], calib=a.calib)
                print('   TOTAL (sampling + calibrated tool error vs F2, n=%d): %.4f [%.4f, %.4f]' % (
                    cal['n'], rc, rc * math.exp(-h), rc * math.exp(h)))
            for p in o['inv']:
                print('   %-12s K=%d/%d N %d/%d CPI %.4f/%.4f  window ratios %s' % (
                    p['inv'], p['K'], p['K_planned'], p['Nv'], p['Nr'], p['cpi_var'], p['cpi_ref'],
                    ' '.join('%.3f' % x for x in p['win_ratio'])))
    if a.json:
        json.dump(dict(group=g['name'], tag=a.tag, label=LABEL, results=res), open(a.json, 'w'), indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['choose', 'plan', 'match', 'pool'])
    ap.add_argument('group')
    ap.add_argument('--n', type=int, default=10); ap.add_argument('--kmin', type=int, default=2)
    ap.add_argument('--nmark', type=int, default=8)
    ap.add_argument('--min', type=int, default=2000); ap.add_argument('--minper', type=int, default=10)
    ap.add_argument('--warm', type=int, default=600000); ap.add_argument('--len', type=int, default=200000)
    ap.add_argument('--tick', type=int, default=50000); ap.add_argument('--seed', type=int, default=11)
    ap.add_argument('--refdir', default='ckpt', help='match: reference dir holding markers_all.txt (ckpt or profile)')
    ap.add_argument('--from', dest='lo', default='200000'); ap.add_argument('--boot', type=int, default=2000)
    ap.add_argument('--variants', default=''); ap.add_argument('--tag', default=''); ap.add_argument('--tag-ref', default=None)
    ap.add_argument('--json')
    ap.add_argument('--calib', help='pool: calibration JSON from rvs_calib.py --json; adds a TOTAL interval')
    a = ap.parse_args()
    g = load_group(a.group)
    globals()['cmd_' + a.cmd](g, a)


if __name__ == '__main__':
    main()
