#!/bin/bash
# qemu wrapper with the bpstat inline instruction counter; per-process outfile in $BPDIR
Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build
ulimit -s 8192
OMP_NUM_THREADS=1 exec $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=$BPDIR/bp.$$.$RANDOM,mode=inline "$@"
