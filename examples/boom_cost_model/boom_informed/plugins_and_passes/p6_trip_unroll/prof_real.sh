#!/bin/bash
# prof_real.sh BENCH VARIANT : model mispredicts of the REAL stream of an existing binary (no what-if), SPEC test input.
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll; I=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU
B=$1; V=$2; s=${B#*.}; Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
E=$P/private/build/$B/$V/$s.$V; D=$P/private/rd/real_$B.$V; mkdir -p $D; cp -rn $I/$B/data/all/input/. $D/ 2>/dev/null; cp -rn $I/$B/data/test/input/. $D/; cd $D
case $B in 548*) A=0;; 541*) A=test.sgf;; 531*) A=test.txt;; esac
nice -n 15 $Q -plugin $P/code/plugin/libp6prof.so,out=$P/private/prof/real_$s.$V $E $A > out.txt 2> err.txt
mv $P/private/prof/real_$s.$V.[0-9]* $P/private/prof/real_$s.$V.json; echo "real $B $V rc=$?" >> $P/private/prof/status.txt
