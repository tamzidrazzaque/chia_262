#!/bin/bash
P=/scratch/trazzaque/SLICE/boom-research/p9-union
INT="500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r 525.x264_r 531.deepsjeng_r 541.leela_r 548.exchange2_r 557.xz_r"
NCPU=3 $P/code/build_u.sh p9U1 $P/private/bin_Fru "" $INT
