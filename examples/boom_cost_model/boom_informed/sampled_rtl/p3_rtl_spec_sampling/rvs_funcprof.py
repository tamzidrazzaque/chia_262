#!/usr/bin/env python3
"""rvs_funcprof: whole-run per-function instruction counts from a profile's bbmap.txt ([qemu-icount]), and a
two-binary comparison.

usage: rvs_funcprof.py JOB.json [JOB_B.json] [--top 20] [--strip-clone]
JOB's profile must have been made with the current rvckpt plugin (`rvsample.py profile`, interval > 0), which
writes profile/bbmap.txt (tb_index pc n_insns insns_executed). Instructions are attributed to the function that
contains the TB's first instruction. With two jobs, functions are matched by name (GCC clone suffixes such as
.constprop.N/.isra.N/.part.N are stripped with --strip-clone, since clone numbering differs between compilers).
Contains no SPEC material."""
import argparse, bisect, collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvs_pcprof


def funcprof(job, strip=False):
    j = json.load(open(job))
    work = j.get('work') or os.path.join(os.path.dirname(os.path.abspath(job)), j['name'])
    addrs, names = rvs_pcprof.symbols(j['exe'])
    cnt = collections.Counter()
    for ln in open(os.path.join(work, 'profile', 'bbmap.txt')):
        t = ln.split()
        pc, c = int(t[1], 16), int(t[3])
        i = bisect.bisect_right(addrs, pc) - 1
        f = names[i] if i >= 0 else '?'
        if strip:
            f = re.sub(r'(\.(constprop|isra|part|cold|lto_priv)\.?\d*)+$', '', f)
        cnt[f] += c
    return j['name'], cnt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job', nargs='+'); ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--strip-clone', action='store_true'); ap.add_argument('--json')
    a = ap.parse_args()
    profs = [funcprof(x, a.strip_clone) for x in a.job]
    n0, c0 = profs[0]; T0 = sum(c0.values())
    out = {}
    if len(profs) == 1:
        print('%s: %d insns [qemu-icount]' % (n0, T0))
        for f, c in c0.most_common(a.top):
            print('  %6.2f%%  %15d  %s' % (100.0 * c / T0, c, f))
        out = {n0: dict(c0)}
    else:
        n1, c1 = profs[1]; T1 = sum(c1.values())
        print('%s %d insns, %s %d insns (%+.2f%%) [qemu-icount]' % (n0, T0, n1, T1, 100.0 * (T1 / T0 - 1)))
        print('  %-40s %8s %15s %15s %8s %9s' % ('function', 'share0', n0, n1, 'ratio', 'dInsn%tot'))
        for f in sorted(set(c0) | set(c1), key=lambda f: -(c0[f] + c1[f]))[:a.top]:
            print('  %-40s %7.2f%% %15d %15d %8.4f %+8.3f%%' % (f[:40], 100.0 * c0[f] / T0, c0[f], c1[f],
                  c1[f] / c0[f] if c0[f] else float('inf'), 100.0 * (c1[f] - c0[f]) / T0))
        out = {n0: dict(c0), n1: dict(c1)}
    if a.json:
        json.dump(out, open(a.json, 'w'))


if __name__ == '__main__':
    main()
