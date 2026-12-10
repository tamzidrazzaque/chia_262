#!/bin/bash
# qrun.sh <mode: inline|bp> <outfile> <exe> args...   (run in cwd)
#  inline: exact icount + per-TB counts [qemu-icount];  bp: + branch taken counts [qemu-icount] and predictor-model misses [model]
D=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation
m=$1; out=$2; shift 2
opt=""; [ "$m" = inline ] && opt=",mode=inline"
exec nice -n 15 $D/qemu-build/qemu-riscv64 -plugin $D/qemu-build/libbpstat.so,outfile=$out$opt "$@"
