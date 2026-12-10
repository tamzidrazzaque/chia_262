#!/bin/bash
# bpbrute.sh NAME... : per-branch execution/taken/software-TAGE misses [qemu-icount]/[model] for brute builds, exchange2 arg 0 (short input).
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build
for n in "$@"; do d=$D/spec-private/brute/$n; mkdir -p $d/bp0; cd $d/bp0; cp $D/spec-private/brute/Bren/puzzles.txt .
  e=$(ls $d/exchange2_$n); /usr/bin/time -f "%e s" nice -n 15 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=bp.out $e 0 > out.txt 2> time.txt
  echo "$n $(cat time.txt | tail -1) $(grep '^I' bp.out)"; done
