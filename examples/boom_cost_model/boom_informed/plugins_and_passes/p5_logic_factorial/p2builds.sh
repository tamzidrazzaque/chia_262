#!/bin/bash
# p2builds.sh: phase-2 SPEC builds for the F2 requests (all 10 intrate): Smri16 and Sbp remaining benchmarks, train validation under QEMU.
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial
B5="500.perlbench_r 502.gcc_r 505.mcf_r 520.omnetpp_r 523.xalancbmk_r"
$D/code/spec_build.sh p5_Smri16 "$B5"
$D/code/spec_val.sh p5_Smri16 "$B5 541.leela_r 531.deepsjeng_r 557.xz_r"
$D/code/spec_build.sh p5_Sbp "$B5"
$D/code/spec_val.sh p5_Sbp "$B5"
