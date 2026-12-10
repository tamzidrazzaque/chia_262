#!/bin/bash
# Detached refresher (every 10 min): regenerate fpga_requests.json from validated exes and pool whatever sampled ref windows are finished.
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization; P5=/scratch/trazzaque/SLICE/boom-research/p5-sampling
while true; do
  python3 $H/code/model3.py > $H/results/model3_partial.txt 2>&1; python3 $H/code/icount_table.py > $H/results/icount_table.txt 2>&1
  python3 $H/code/mk_requests.py > $H/results/mk_requests.out 2>&1
  python3 $P5/code/rvs_group.py pool $H/samp/groups/ex2ref.json --from 200000 --calib $P5/results/calib_vv.json --json $H/results/pool_ref.json > $H/results/pool_ref_latest.txt 2>&1
  [ -e $H/state_STOP ] && break
  sleep 600
done
