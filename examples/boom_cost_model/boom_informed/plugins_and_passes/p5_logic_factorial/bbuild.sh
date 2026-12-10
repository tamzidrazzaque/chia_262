#!/bin/bash
# bbuild.sh NAME "extra flags" [march]: build a single-TU exchange2 variant (stock GCC 15.1, -mtune=rocket -O3 -g, static)
# in spec-private/brute/NAME (private: SPEC-derived). Used for the brute-phase mechanism ablation.
set -e
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/spec-private/brute; N=$1; X=$2; M=${3:-rv64gc}
FC=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gfortran
mkdir -p $D/$N; cd $D/$N
nice -n 15 $FC -march=$M -mabi=lp64d -static -mtune=rocket -c -o ex.o -O3 -g $X $D/exchange2.fppized.f90
nice -n 15 $FC -march=$M -mabi=lp64d -static -mtune=rocket -O3 -g ex.o -o exchange2_$N 2>/dev/null
echo "$N: $X march=$M" > flags.txt
