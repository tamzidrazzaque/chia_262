#!/bin/bash
# waits until <=2 exchange2 QEMU runs of this stream are active, then starts (a) the sampled-RTL ref chain and (b) qbench
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
act() { pgrep -fc "^/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build/qemu-riscv64 -plugin"; }
while [ "$(act)" -gt 2 ]; do sleep 30; done
echo "start $(date)" >> $H/bulk/phase2.log; df -h /scratch | tail -1 >> $H/bulk/phase2.log
setsid nohup $H/code/ref_sample_chain.sh > $H/bulk/chain.log 2>&1 &
for b in 541.leela_r 531.deepsjeng_r 557.xz_r 520.omnetpp_r 523.xalancbmk_r 500.perlbench_r 525.x264_r 502.gcc_r 505.mcf_r; do for l in p4stock p4A; do echo "$b $l"; done; done | xargs -P2 -L1 $H/code/qbench.sh >> $H/bulk/qbench.log 2>&1
