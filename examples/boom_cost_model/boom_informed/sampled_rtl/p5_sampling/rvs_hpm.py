#!/usr/bin/env python3
"""rvs_hpm: re-run already planned/checkpointed windows on an HPM-enabled MegaBOOM simulator and report
per-window event rates over the measured region.

usage: rvs_hpm.py build JOB.json [--ids 1,7]          restore ELFs with stub/stub_hpm.elf -> JOB/elf-hpm/
       rvs_hpm.py run   JOB.json [--ids ..] [--par 4] simulate on $RVS_HPM_SIM (lib $RVS_HPM_LIB) -> JOB/rtl-hpm/
       rvs_hpm.py report JOBA.json [JOBB.json] [--from 200000] [--json out]
The HPM stub programs mhpmevent3..8 = BOOM v3 {branch mispredict, cfi target mispredict, branch resolved,
flush, I$ miss, D$ miss} and logs the raw counters at every sample. Events per kilo user instruction (PKI)
between --from and the end of the measured region, interpolated at sample points like the cycle series.
Labels: [verilator-megaboom-rtl-sampled]. The plan/ELFs/RTL results of the job are not modified.
Contains no SPEC material."""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_lib as L
import rvsample as R
import rvs_build
EV = ['br_mispred', 'cfi_tgt_mispred', 'dtlb_miss', 'flush', 'icache_miss', 'dcache_miss']
# p5: RVS_HPM_SET=2 uses stub/stub_hpm2.elf (events below) and the elf-hpm2/rtl-hpm2 directories
HSET = os.environ.get('RVS_HPM_SET', '')
if HSET == '2':
    EV = ['br_mispred', 'itlb_miss', 'dtlb_miss', 'l2tlb_miss', 'icache_miss', 'dcache_miss']
SUF = HSET


def samples(j, ids):
    plan = json.load(open(os.path.join(j['work'], 'plan.json')))
    ss = [s for s in plan['samples'] if s.get('ckpt') is not None and s.get('warm')]
    if ids:
        keep = set(int(x) for x in ids.split(','))
        ss = [s for s in ss if s['id'] in keep]
    return plan, ss


def cmd_build(j, a):
    plan, ss = samples(j, a.ids)
    od = os.path.join(j['work'], 'elf-hpm' + SUF); os.makedirs(od, exist_ok=True)
    for s in ss:
        warm = s['warm']; M = s.get('len', plan['M'])
        stop = warm + M + 20000
        out = os.path.join(od, 's%03d.elf' % s['id'])
        argv = [os.path.join(j['work'], 'ckpt', 'ckpt_%d' % s['ckpt']), out, '--stop-uins', str(stop),
                '--tick', str(plan['tick']), '--warm-uins', str(warm), '--meas-uins', str(M),
                '--stub', os.path.join(HERE, 'stub', 'stub_hpm%s.elf' % SUF)]
        for f in j['files']:
            argv += ['--file', os.path.join(j['cwd'], f)]
        pf = s['elf'] + '.pages'
        if s.get('wset') and os.path.exists(pf):
            argv += ['--only-pages', pf]
        rvs_build.build(R.rvs_build_args(argv))
        print('built', out, flush=True)


def cmd_run(j, a):
    plan, ss = samples(j, a.ids)
    rd = os.path.join(j['work'], 'rtl-hpm' + SUF); os.makedirs(rd, exist_ok=True)
    env = dict(os.environ)
    env['RVS_SIM'] = os.environ['RVS_HPM_SIM']; env['RVS_SIM_LIB'] = os.environ['RVS_HPM_LIB']
    todo = []
    for s in ss:
        p = os.path.join(rd, 's%03d' % s['id'])
        if L.parse_rtl_log(p + '.log')['end'] and not a.force:
            continue
        maxc = int((s['warm'] + s.get('len', plan['M'])) * 6) + 3_000_000
        todo.append((os.path.join(j['work'], 'elf-hpm' + SUF, 's%03d.elf' % s['id']), p, maxc))
    print('hpm run %s: %d windows' % (j['name'], len(todo)), flush=True)
    with ThreadPoolExecutor(a.par) as ex:
        list(ex.map(lambda t: subprocess.run([os.path.join(HERE, 'run_rtl.sh'), t[0], t[1], str(t[2])], env=env), todo))


def interp(xs, ys, x):
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), list(zip(xs, ys))[1:]):
        if x1 >= x and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None


def window(j, s, plan, lo):
    r = L.parse_rtl_log(os.path.join(j['work'], 'rtl-hpm' + SUF, 's%03d.log' % s['id']))
    if not r['end'] or not r['hpm']:
        return None
    hi = s['warm'] + s.get('len', plan['M'])
    ins = [0] + [t[1] for t in r['series'][:len(r['hpm'])]]
    out = dict(id=s['id'])
    c = L.window_cycles(r['series'], lo, hi)
    out['cycles'] = c; out['insns'] = hi - lo; out['cpi'] = c / (hi - lo) if c else None
    for e in range(len(EV)):
        v = [0] + [h[e] for h in r['hpm']]
        a_, b_ = interp(ins, v, lo), interp(ins, v, hi)
        out[EV[e]] = (b_ - a_) if (a_ is not None and b_ is not None) else None
    return out


def cmd_report(jobs, a):
    res = []
    for j in jobs:
        plan, ss = samples(j, a.ids)
        rows = [w for w in (window(j, s, plan, a.lo) for s in ss) if w]
        res.append(dict(name=j['name'], rows=rows))
        print('%s %s' % (j['name'], R.LABEL))
        print('  win    CPI  ' + ' '.join('%10s' % (e.replace('_miss', '').replace('_mispred', '_mp') + '/ki') for e in EV))
        for w in rows:
            k = w['insns'] / 1000.0
            print('  s%03d %6.3f ' % (w['id'], w['cpi'] or 0) + ' '.join('%10.3f' % ((w[e] or 0) / k) for e in EV))
    if a.json:
        json.dump(dict(label=R.LABEL, events=EV, lo=a.lo, jobs=res), open(a.json, 'w'), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'run', 'report']); ap.add_argument('job', nargs='+')
    ap.add_argument('--ids', default=''); ap.add_argument('--par', type=int, default=4)
    ap.add_argument('--force', action='store_true'); ap.add_argument('--from', dest='lo', type=int, default=200000)
    ap.add_argument('--json')
    a = ap.parse_args()
    jobs = [R.load_job(p) for p in a.job]
    if a.cmd == 'report':
        cmd_report(jobs, a)
    else:
        for j in jobs:
            globals()['cmd_' + a.cmd](j, a)


if __name__ == '__main__':
    main()
