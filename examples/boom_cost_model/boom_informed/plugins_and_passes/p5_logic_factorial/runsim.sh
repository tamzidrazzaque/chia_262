#!/bin/bash
# runsim.sh <elf> <log> [maxcycles]: one run on the HPM-enabled MegaBoomV3 Verilator sim (WithNPerfCounters(6);
# timing bit-identical to MegaBoomV3Config per p3-rtl-spec-sampling), nice 15.
S=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/sim/hpm/simulator-chipyard.harness-MegaBoomV3HpmConfig
export LD_LIBRARY_PATH=/scratch/trazzaque/megaboom-hw/verilator/lib
e=$1; log=$2; mc=${3:-400000000}; t0=$(date +%s)
nice -n 15 $S +permissive +max-cycles=$mc +loadmem=$e +permissive-off $e > $log 2> $log.err
echo "rc=$? wall=$(( $(date +%s)-t0 )) sha=$(sha256sum $e | cut -c1-16)" >> $log
