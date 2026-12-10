#!/bin/bash
# layout-seed exes: ref + train validation, sequential, started when the CPU allows
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
act() { pgrep -fc "^/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build/qemu-riscv64 -plugin"; }
for sz in ref train; do for l in "$@"; do
  while [ "$(act)" -gt 3 ]; do sleep 60; done
  [ -s $H/results/qrun/$l.$sz.json ] || $H/code/qrun.sh $l $sz
done; done
