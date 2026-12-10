#!/bin/bash
# kr.sh <cell> [seed]: build (if missing) + RTL-HPM run of the logic kernel -> results/rtl/lk-<cell>-s<seed>.log
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; c=$1; s=${2:-0}
[ -f $D/builds/$c/s$s/lk.elf ] || $D/code/bk.sh $c $s > /dev/null 2>&1 || { echo "build fail $c $s"; exit 1; }
exec $D/code/sim.sh $D/builds/$c/s$s/lk.elf $D/results/rtl/lk-$c-s$s.log
