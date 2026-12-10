#!/usr/bin/env python3
"""dp_agg.py DIR EXE [EXE...] : aggregate divprof outputs (<exe>.<pid>) for one or more labels.
Prints per program: invocations, instructions [qemu-icount], executed HW divides, model divider cycles,
q0 share, and the top functions by divider cycles (symbolized with nm on the given ELF)."""
import sys, glob, os, subprocess, bisect, collections


def syms(elf):
    out = subprocess.run(["nm", "-n", "--defined-only", elf], capture_output=True, text=True).stdout
    a, n = [], []
    for l in out.splitlines():
        p = l.split()
        if len(p) == 3 and p[1] in "tTwW":
            a.append(int(p[0], 16)); n.append(p[2])
    return a, n


def main():
    d = sys.argv[1]
    for elf in sys.argv[2:]:
        base = os.path.basename(elf)
        files = glob.glob(os.path.join(d, base + ".*"))
        if not files:
            print(f"{base}: no data"); continue
        a, n = syms(elf)
        ins = 0; tot = collections.Counter(); fn = collections.Counter(); fnn = collections.Counter()
        for f in files:
            for l in open(f):
                p = l.split()
                if p[0] == "insns":
                    ins += int(p[1]); continue
                pc, cnt, lat, q0, lq0, ml = int(p[0], 16), int(p[3]), int(p[4]), int(p[5]), int(p[6]), int(p[7])
                tot["n"] += cnt; tot["lat"] += lat; tot["q0"] += q0; tot["lat_q0"] += lq0; tot["msblt"] += ml
                i = bisect.bisect_right(a, pc) - 1
                name = n[i] if i >= 0 else hex(pc)
                fn[name] += lat; fnn[name] += cnt
        print(f"{base}: runs={len(files)} insns={ins:,d} hwdiv={tot['n']:,d} div_cyc={tot['lat']:,d} "
              f"per1k_insn={1000*tot['lat']/max(1,ins):.2f} q0_cyc_share={tot['lat_q0']/max(1,tot['lat']):.3f}")
        for name, c in fn.most_common(6):
            print(f"    {c:>15,d} cyc {fnn[name]:>13,d} divs  {name[:70]}")


if __name__ == "__main__":
    main()
