#!/bin/bash
P=/scratch/trazzaque/SLICE/boom-research/p9-union
INT="500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r"
# U2 objects: TU-level pattern gate (lop0 + condinc only where condinc converts >= 1 site), -ffunction-sections for the placement relink
export GATE_LOG=$P/logs/gate_decisions.tsv
NCPU=3 $P/code/build_u.sh p9U2gfs $P/private/bin_gate "-ffunction-sections" $INT
