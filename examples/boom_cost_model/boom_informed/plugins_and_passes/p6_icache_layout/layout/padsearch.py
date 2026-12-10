#!/usr/bin/env python3
"""padsearch.py: hardware refinement of a profile-guided function order (no benchmark material).

Starting from an ordering (e.g. c3), insert never-executed 16-B filler before the K hottest clusters/functions and keep, one
position at a time (coordinate descent), the pad that minimises a MegaBOOM front-end cost evaluated EXACTLY by the rvfront
model on the PROFILE (training) input:
    cost = W_JALR * JALR target mispredicts + W_IMISS * I$ misses + W_BUB * (JAL + taken-branch BTB misses) + insns
Pads shift the BTB set/bank (pc[10:3]), the extended-target (ebtb) slot and the I$ set (pc[11:6]) of everything after them.
Usage: padsearch.py --prof P.json --secs S.json --build BD --exe NAME --rundir RD --work W [--k 24] [--pads 0,16,...]
       [--par 3] [--strategy c3]
Writes W/best.pads.json, W/best.ord, W/best.exe and W/search.tsv.
"""
import argparse, json, os, re, subprocess, sys, concurrent.futures as cf

H = os.path.dirname(os.path.abspath(__file__))
HW = os.path.join(H, 'hwplace.py')
RUN = os.path.join(os.path.dirname(H), 'front_run.sh')
RUNB = os.path.join(os.path.dirname(H), 'frontb.sh')   # multi-command workloads (--bench)
W_JALR, W_IMISS, W_BUB = 15.0, 12.0, 2.0


def cost_of(path):
    t = open(path).read(); d = dict(re.findall(r'(\w+) ([\d.]+)', t))
    c = (W_JALR * (int(d['jalr_mp']) + int(d['ret_mp'])) + W_IMISS * int(d['icache_miss_rand'])
         + W_BUB * (int(d['jal_btbmiss']) + int(d['br_taken_btbmiss'])) + int(d['insns']))
    return c, d


def evaluate(a, tag, pads):
    w = os.path.join(a.work, tag); os.makedirs(w, exist_ok=True)
    pj = os.path.join(w, 'pads.json'); json.dump(pads, open(pj, 'w'))
    ordf = os.path.join(w, 'ord'); exe = os.path.join(w, 'exe'); res = os.path.join(w, 'front')
    if not os.path.exists(res) or os.path.getsize(res) == 0:
        out = subprocess.run([sys.executable, HW, 'order', a.prof, a.strategy, ordf, '--secs', a.secs, '--pads', pj],
                             capture_output=True, text=True).stdout
        npad = int(re.search(r'pads (\d+)', out).group(1))
        po = os.path.join(a.work, 'pad%d.o' % npad)
        if npad and not os.path.exists(po):
            subprocess.run([sys.executable, HW, 'padobj', str(npad), po + '.tmp.o'], check=True); os.replace(po + '.tmp.o', po)
        cmd = [sys.executable, HW, 'link', a.build, a.exe, ordf, exe] + (['--pad-obj', po] if npad else [])
        subprocess.run(cmd, check=True, capture_output=True)
        if a.bench: subprocess.run([RUNB, a.bench, 'test', exe, res], check=True)
        else: subprocess.run([RUN, exe, res, a.rundir], check=True)
        os.remove(exe)   # keep only the model result; the best one is rebuilt at the end
    return cost_of(res)


def main():
    ap = argparse.ArgumentParser()
    for x in ('prof', 'secs', 'build', 'exe', 'work'): ap.add_argument('--' + x, required=True)
    ap.add_argument('--rundir', default=''); ap.add_argument('--bench', default='')
    ap.add_argument('--k', type=int, default=24); ap.add_argument('--par', type=int, default=3)
    ap.add_argument('--pads', default='0,16,32,48,64,96,128,192,256,512,1024')
    ap.add_argument('--strategy', default='c3')
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    pad_opts = [int(x) for x in a.pads.split(',')]
    # positions: the first function of each of the K hottest units in the base order
    base = os.path.join(a.work, 'base.ord')
    subprocess.run([sys.executable, HW, 'order', a.prof, a.strategy, base, '--secs', a.secs], check=True, capture_output=True)
    order = [l.strip()[8:-1] for l in open(base) if l.strip().startswith('*(.text.')]
    P = json.load(open(a.prof))
    wt = {f: P['funcs'][f]['w'] for f in order if f in P['funcs']}
    # candidate positions: functions in order whose weight is in the top K (one pad slot before each)
    pos = sorted(sorted(wt, key=lambda f: -wt[f])[:a.k], key=order.index)
    pads = {}
    best, d = evaluate(a, 'base', pads)
    log = open(os.path.join(a.work, 'search.tsv'), 'a')
    log.write('step\tfunc\tpad\tcost\tjalr_mp\timiss\tinsns\n')
    log.write('0\tbase\t0\t%.0f\t%s\t%s\t%s\n' % (best, d['jalr_mp'], d['icache_miss_rand'], d['insns'])); log.flush()
    for step, f in enumerate(pos, 1):
        cands = {}
        with cf.ThreadPoolExecutor(a.par) as ex:
            fut = {}
            for p in pad_opts:
                if p == pads.get(f, 0): continue
                q = dict(pads); q[f] = p
                tag = 's%02d_%d' % (step, p)
                fut[ex.submit(evaluate, a, tag, q)] = (p, q)
            for fu in cf.as_completed(fut):
                p, q = fut[fu]; c, dd = fu.result(); cands[p] = (c, dd, q)
                log.write('%d\t%s\t%d\t%.0f\t%s\t%s\t%s\n' % (step, f[:60], p, c, dd['jalr_mp'], dd['icache_miss_rand'], dd['insns'])); log.flush()
        p, (c, dd, q) = min(cands.items(), key=lambda kv: kv[1][0])
        if c < best: best, pads = c, q
        print('step %d %s best pad %d cost %.0f (kept %s)' % (step, f[:50], p, c, pads.get(f, 0)), flush=True)
    json.dump(pads, open(os.path.join(a.work, 'best.pads.json'), 'w'), indent=1)
    print('final cost', best, 'pads', pads)


if __name__ == '__main__':
    main()
