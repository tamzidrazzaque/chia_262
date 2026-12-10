#!/bin/bash
# train-input qbench (stock, A) for the other 9 intrate benchmarks, 1 worker, small (2-5 min each)
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
act() { pgrep -fc "^/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build/qemu-riscv64 -plugin"; }
while [ "$(act)" -gt 2 ]; do sleep 30; done
for b in 541.leela_r 531.deepsjeng_r 557.xz_r 520.omnetpp_r 523.xalancbmk_r 500.perlbench_r 525.x264_r 502.gcc_r 505.mcf_r; do for l in p4stock p4A; do echo "$b $l train"; done; done | xargs -P1 -L1 $H/code/qbench.sh >> $H/bulk/qbench_train.log 2>&1
