#!/usr/bin/env python3
"""rvs_dynmix: whole-run dynamic instruction mix per function group from a profile's bbmap.txt (exact per-TB
execution counts from the rvckpt QEMU plugin) joined with objdump of the same ELF.

usage: rvs_dynmix.py JOB.json [JOB2.json ...] --groups 'g1=RX;g2=RX' [--json out]
Columns per group: instructions, conditional branches, set-compare (slt/sltu/seqz/snez/...), loads, stores,
jumps/calls/returns; all [qemu-icount]. Contains no SPEC material."""
import argparse, collections, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rvsample as R
OBJ = os.environ.get('RVS_OBJDUMP', '/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump')
CB = set('beq bne blt bge bltu bgeu beqz bnez bgtz blez bltz bgez bgt ble bgtu bleu'.split())
SC = set('slt sltu slti sltiu seqz snez sgtz sltz'.split())
LD = set('lb lh lw ld lbu lhu lwu flw fld c.ld c.lw c.fld c.ldsp c.lwsp c.fldsp'.split())
ST = set('sb sh sw sd fsw fsd c.sd c.sw c.fsd c.sdsp c.swsp c.fsdsp'.split())
JP = set('j jal jalr jr ret call tail'.split())


def dis(exe):
    ins = {}; fn = {}; cur = None
    for ln in subprocess.run([OBJ, '-d', '--no-show-raw-insn', exe], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'^([0-9a-f]+) <(.+)>:', ln)
        if m:
            cur = m.group(2); continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(\S+)', ln)
        if m:
            a = int(m.group(1), 16); ins[a] = m.group(2); fn[a] = cur
    return ins, fn


def mix(j, groups):
    ins, fn = dis(j['exe']); addrs = sorted(ins); idx = {a: i for i, a in enumerate(addrs)}
    tot = collections.defaultdict(collections.Counter)
    gcache = {}
    for ln in open(os.path.join(j['work'], 'profile', 'bbmap.txt')):
        t = ln.split(); pc = int(t[1], 16); n = int(t[2]); w = int(t[3]); c = w // n
        if pc not in idx:
            continue
        i = idx[pc]
        for k in range(n):
            if i + k >= len(addrs):
                break
            a = addrs[i + k]; f = fn[a] or '?'
            if f not in gcache:
                gcache[f] = next((g for g, rx in groups if rx.search(f)), 'other')
            g = gcache[f]; op = ins[a]; T = tot[g]
            T['insn'] += c
            if op in CB: T['condbr'] += c
            if op in SC: T['setcc'] += c
            if op in LD: T['load'] += c
            if op in ST: T['store'] += c
            if op in JP: T['jump'] += c
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job', nargs='+'); ap.add_argument('--groups', required=True); ap.add_argument('--json')
    a = ap.parse_args()
    groups = [(kv.split('=', 1)[0], re.compile(kv.split('=', 1)[1])) for kv in a.groups.split(';') if kv]
    out = {}
    for p in a.job:
        j = R.load_job(p); t = mix(j, groups); out[j['name']] = {g: dict(c) for g, c in t.items()}
        print('%s [qemu-icount]' % j['name'])
        for g in [x for x, _ in groups] + ['other']:
            c = t.get(g, collections.Counter())
            print('  %-10s insn %.4e condbr %.4e setcc %.4e load %.4e store %.4e jump %.4e' % (
                g, c['insn'], c['condbr'], c['setcc'], c['load'], c['store'], c['jump']))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
