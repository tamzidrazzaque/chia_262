#!/usr/bin/env python3
"""rvs_archcheck: check that restored windows on the RTL simulator follow QEMU's architectural path.

For every window log of a job (RTL dir rtl[-TAG]) the stub records samples (user cycles, user instructions u, next pc)
at timer ticks and, with stub/stub_regs.elf, the x registers at the stop. QEMU with qemu-plugin/librvpcat.so gives the
exact state after C + u instructions (C = checkpoint icount). A window passes when every sample pc and the final
registers agree. Windows with emulated syscalls or misaligned accesses are skipped (the stub does not count the
emulated instructions as user instructions, QEMU does).

usage: rvs_archcheck.py JOB.json --tags ,a5f [--ids 0,1] [--rtl-suffix ''] [--json out]
Contains no SPEC material."""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvsample as R

PLUG = os.path.join(HERE, 'qemu-plugin', 'librvpcat.so')


def parse(path):
    begin = None; samples = []; regs = None; end = None
    if not os.path.exists(path):
        return None
    for ln in open(path, errors='replace'):
        t = ln.split()
        if not t:
            continue
        if t[0] == 'RVS-BEGIN':
            begin = int(t[1].split('=')[1])
        elif t[0] == 'S' and len(t) >= 4:
            samples.append((int(t[2]), int(t[3], 16)))
        elif t[0] == 'REGS':
            regs = [int(x, 16) for x in t[1:32]]
        elif t[0] == 'RVS-END':
            end = dict(kv.split('=', 1) for kv in t[1:] if '=' in kv)
    if begin is None or end is None:
        return None
    return dict(c=begin, samples=samples, regs=regs, end=end)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job'); ap.add_argument('--tags', default=''); ap.add_argument('--ids', default='')
    ap.add_argument('--rtl', default='rtl', help='rtl dir base name (rtl, rtl-regs, ...)')
    ap.add_argument('--json'); ap.add_argument('--offset', type=int, default=0, help='QEMU count = C + u + offset (accounting check)'); ap.add_argument('--cwd', help='run QEMU in this (private) run directory instead of the job cwd')
    a = ap.parse_args()
    j = R.load_job(a.job)
    if a.cwd:
        j['cwd'] = a.cwd
    tags = a.tags.split(',')
    runs = {}
    for tag in tags:
        d = os.path.join(j['work'], a.rtl + (('-' + tag) if tag else ''))
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not f.endswith('.log'):
                continue
            wid = int(f[1:4])
            if a.ids and wid not in [int(x) for x in a.ids.split(',')]:
                continue
            r = parse(os.path.join(d, f))
            if r:
                runs[(tag, wid)] = r
    targets = set(); skipped = []
    for k, r in runs.items():
        if int(r['end'].get('sys', 0)) or int(r['end'].get('mis', 0)) or int(r['end'].get('ill', 0)):
            skipped.append('%s s%03d sys=%s mis=%s' % (k[0] or 'prim', k[1], r['end'].get('sys'), r['end'].get('mis')))
            continue
        for u, pc in r['samples']:
            targets.update(r['c'] + u + d for d in (a.offset - 1, a.offset, a.offset + 1))
    keys = [k for k in runs if not any(s.startswith('%s s%03d ' % (k[0] or 'prim', k[1])) for s in skipped)]
    out = dict(job=j['name'], windows=[], skipped=skipped)
    if not targets:
        print('nothing to check', skipped); return
    tf = os.path.join(j['work'], 'archcheck.targets'); of = os.path.join(j['work'], 'archcheck.qemu.txt')
    open(tf, 'w').write(''.join('%d\n' % t for t in sorted(targets)))
    cmd = R.qemu_cmd(j, 'x=0')
    i = cmd.index('-plugin'); cmd[i + 1] = PLUG + ',targets=%s,out=%s,exit=1' % (tf, of)
    stdin = open(j['stdin'], 'rb') if j['stdin'] else subprocess.DEVNULL
    subprocess.call(cmd, cwd=j['cwd'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=stdin)
    q = {}
    for ln in open(of):
        t = ln.split()
        if len(t) >= 33:
            q[int(t[0])] = (int(t[1], 16), [int(x, 16) for x in t[2:33]])
    allok = True
    for k in sorted(keys):
        r = runs[k]; n = 0; bad = []
        for u, pc in r['samples']:
            e = q.get(r['c'] + u + a.offset)
            if e is None:
                bad.append('u=%d missing' % u); continue
            n += 1
            if e[0] != pc:
                bad.append('u=%d pc rtl %x qemu %x' % (u, pc, e[0]))
        regok = None
        if r['regs'] is not None and r['samples']:
            u = r['samples'][-1][0]; e = q.get(r['c'] + u + a.offset)
            if e is not None:
                diff = [i + 1 for i in range(31) if e[1][i] != r['regs'][i]]
                regok = not diff
                if diff:
                    bad.append('regs differ at u=%d: x%s' % (u, ',x'.join(map(str, diff))))
        ok = not bad
        allok &= ok
        w = dict(tag=k[0] or 'prim', id=k[1], uins_stop=r['samples'][-1][0] if r['samples'] else None,
                 pcs_checked=n, regs_checked=regok, ok=ok, bad=bad[:5])
        out['windows'].append(w)
        print('%-5s s%03d stop u=%s  pcs %d/%d agree  regs %s  %s' % (
            w['tag'], k[1], w['uins_stop'], n - sum(1 for b in bad if 'pc rtl' in b), len(r['samples']),
            {None: 'n/a', True: 'agree', False: 'DIFFER'}[regok], 'OK' if ok else 'FAIL ' + '; '.join(bad[:3])))
    if skipped:
        print('skipped:', skipped)
    print('ALL OK' if allok else 'MISMATCH')
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
