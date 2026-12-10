#!/bin/bash
# hpm_run.sh : wait for given PIDs, then HPM re-run (rvs_hpm.py from p5-combined, read-only use) of xalanc stock seed0 vs seed1
# windows 1,4,7 (same windows as p5-combined's A/F** HPM), at most 2 sims. [verilator-megaboom-rtl-hpm]
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout
for p in "$@"; do while kill -0 $p 2>/dev/null; do sleep 60; done; done
free=$(df --output=avail -BG /scratch | tail -1 | tr -dc 0-9); [ "$free" -lt 40 ] && { echo "STOP free ${free}G"; exit 1; }
export RVS_HPM_SIM=/scratch/trazzaque/SLICE/boom-research/p3-uarch-opps/tools/hpm/simulator-chipyard.harness-MegaBoomV3HpmConfig
export RVS_HPM_LIB=/scratch/trazzaque/megaboom-hw/verilator/lib RVS_NM=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm
R=/scratch/trazzaque/SLICE/boom-research/p5-combined/tools/rvs/code/rvs_hpm.py
cd $D/hpm
for j in xalan_s0_h xalan_s1_h; do echo "$(date) build $j"; nice -n 15 python3 $R build $j.json --ids 1,4,7 || exit 1; done
echo "$(date) run"; nice -n 15 python3 $R run xalan_s0_h.json --ids 1,4,7 --par 1 & nice -n 15 python3 $R run xalan_s1_h.json --ids 1,4,7 --par 1; wait
echo "$(date) done"; python3 $R report xalan_s0_h.json xalan_s1_h.json --json $D/results/hpm_xalan_s0_s1.json
