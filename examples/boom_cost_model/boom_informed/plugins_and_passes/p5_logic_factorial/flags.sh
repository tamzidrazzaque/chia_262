#!/bin/bash
# flags.sh <cell> : compiler + flags for a factorial cell name.
#  cell = [S|A|F]u?l?t?c?-{b3,b4,m12}[+extra]   S = stock GCC 15.1 (-mtune=rocket default, branch_cost 3),
#  A = rtl-tune variant A (-mtune=boom), F = combine-anish F (A + int_div 34/67 + divmod expansion) + peel 128 (F**).
#  u: -funroll-loops   l: --param=logical-op-non-short-circuit=0   t: -ftree-loop-if-convert   c: boom_condinc plugin
#  bd: tune default (S 3, A/F 12)  b3: branch cost 3 (stock default; on A/F explicit -mbranch-cost=3)  b4: -mbranch-cost=4  m12: -mmovcc -mbranch-cost=12
#  +nsp: -fno-sched-pressure  +nounroll: -fno-unroll-loops (A/F unroll by default)
c=$1; base=${c:0:1}; rest=${c:1}; facs=${rest%%-*}; br=${rest#*-}; br=${br%%+*}
extra=""; [[ "$c" == *+* ]] && extra=${c#*+}
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-
CI=/scratch/trazzaque/SLICE/boom-research/p3-uarch-opps/tools/plugins/ci1/boom_condinc.so
CI2=/scratch/trazzaque/SLICE/boom-research/p3-uarch-opps/tools/plugins/ci2/boom_condinc.so
case $base in
  S) CC="${T}gfortran"; F=""; PL=$CI;;
  A) CC="${T}gfortran -B/scratch/trazzaque/SLICE/boom-research/rtl-tune/compilers/A/frontends/ -mtune=boom"; F=""; PL=$CI2;;
  F) CC="${T}gfortran -B/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/frontends/ -mtune=boom"; F="--param=max-completely-peeled-insns=128"; PL=$CI2;;
esac
[[ $facs == *u* ]] && F="$F -funroll-loops"
[[ $facs == *l* ]] && F="$F --param=logical-op-non-short-circuit=0"
[[ $facs == *t* ]] && F="$F -ftree-loop-if-convert"
[[ $facs == *c* ]] && F="$F -fplugin=$PL"
case $br in bd) ;; b3) [ $base != S ] && F="$F -mbranch-cost=3";; b4) F="$F -mbranch-cost=4";; m12) F="$F -mmovcc -mbranch-cost=12";; esac
for e in ${extra//+/ }; do case $e in nsp) F="$F -fno-sched-pressure";; nounroll) F="$F -fno-unroll-loops";; esac; done
echo "$CC|$F"
