#!/bin/bash
# killsbp.sh: once the phase-2 Smri16 validation is logged, stop the (dropped) p5_Sbp phase-2 build tree (own processes only).
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; cd $D
until [ $(grep -c "p5_Smri16 val train" logs/build_status.txt) -ge 3 ]; do sleep 10; done; sleep 20
kt() { for c in $(pgrep -P $1); do kt $c; done; kill $1 2>/dev/null; }
for p in $(pgrep -f "spec_build.sh p5_Sbp"); do kt $p; done
for p in $(pgrep -f "spec_val.sh p5_Sbp"); do kt $p; done
echo "$(date) killed Sbp phase-2 builds (dropped: F2 Sbp request limited to the 5 built benchmarks)" >> logs/build_status.txt
