#!/usr/bin/env python3
"""footprint.py LABEL_A LABEL_B : static function-level difference between two exe sets (nm -S sizes) [static-asm]; exe dirs under p7-sweep/private/exe or my private/exe."""
import glob, os, subprocess, sys
TC='/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-'
INT="500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r".split()
R=["/scratch/trazzaque/SLICE/boom-research/p9-union/private/exe","/scratch/trazzaque/SLICE/boom-research/p7-sweep/private/exe"]
def exe(l,b):
    for r in R:
        fs=[f for f in glob.glob(f"{r}/{l}/{b}/*_base.{l}") if not any(h in f for h in ("ldecod","imagevalidate"))]
        if fs: return fs[0]
def syms(p):
    o=subprocess.run([TC+'nm','-S','--defined-only',p],capture_output=True,text=True).stdout
    d={}
    for l in o.splitlines():
        t=l.split()
        if len(t)==4 and t[2] in 'tTwW': d[t[3]]=int(t[1],16)
    return d
def textsize(p):
    o=subprocess.run([TC+'size','-A',p],capture_output=True,text=True).stdout
    for l in o.splitlines():
        if l.startswith('.text'): return int(l.split()[1])
a,b=sys.argv[1:3]
print("bench\tfuncs\tchanged\tonlyA\tonlyB\ttextA\ttextB\tdelta%")
for bn in INT:
    pa,pb=exe(a,bn),exe(b,bn)
    if not pa or not pb: print(bn,"missing"); continue
    sa,sb=syms(pa),syms(pb)
    ch=sum(1 for k in sa if k in sb and sa[k]!=sb[k]); 
    ta,tb=textsize(pa),textsize(pb)
    print(f"{bn}\t{len(sa)}\t{ch}\t{len(set(sa)-set(sb))}\t{len(set(sb)-set(sa))}\t{ta}\t{tb}\t{(tb/ta-1)*100:+.2f}")
