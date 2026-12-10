#!/usr/bin/env python3
"""funcshare.py: per-function dynamic instruction counts from the bpstat T lines (addr ninsn count) of a QEMU run [qemu-icount].
usage: funcshare.py LABEL  -> prints train/ref function table for the exchange2 candidate LABEL (private/run/LABEL.{train,ref}/bp)"""
import bisect, collections, re, subprocess, sys, json, os
H = "/scratch/trazzaque/SLICE/boom-research/p8-generalization"
NM = "/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm"
def syms(exe):
    out = subprocess.run([NM, "-n", exe], capture_output=True, text=True).stdout.splitlines()
    a, n = [], []
    for l in out:
        t = l.split()
        if len(t) == 3 and t[1] in "tTwW":
            a.append(int(t[0], 16)); n.append(t[2])
    return a, n
def norm(s): return re.sub(r"(\.(isra|part|constprop|cold|lto_priv)\.\d+)+|\.\d+$", "", s)
def profile(label, size):
    exe = f"{H}/private/exe/{label}/exchange2_r"; a, n = syms(exe)
    tot = collections.Counter(); N = 0
    for l in open(f"{H}/private/run/{label}.{size}/bp"):
        if l[0] != "T": continue
        _, ad, k, c = l.split(); ad = int(ad, 16); w = int(k) * int(c); N += w
        i = bisect.bisect_right(a, ad) - 1
        tot[norm(n[i]) if i >= 0 else "?"] += w
    return N, tot
if __name__ == "__main__":
    lab = sys.argv[1]; res = {}
    for sz in ("train", "ref"):
        if os.path.exists(f"{H}/private/run/{lab}.{sz}/bp"):
            N, t = profile(lab, sz); res[sz] = (N, t)
    for sz, (N, t) in res.items():
        print(f"== {lab} {sz} N={N/1e9:.2f}e9")
        for f, w in t.most_common(8): print(f"   {f:40s} {w/1e9:9.2f}e9 {100*w/N:5.1f}%")
