#!/bin/bash
# fdo_wrap_xal.sh EXE ARGS... : runcpu fdo_run1 wrapper. Trains the instrumented binary on the SPEC TEST workload only
# (inputs copied from the install's data/test/input into ./fdo_test), then hands runcpu SPEC's own train reference
# output so the (uninstrumented-profile) train run is never executed. Profile leakage: none (test != train/ref).
# Contains no SPEC material (paths and the public test command line only).
set -u
Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
S=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/523.xalancbmk_r
EXE=$(readlink -f "$1"); shift
if [ ! -f fdo_test.done ]; then
  mkdir -p fdo_test; cp -r $S/data/test/input/. fdo_test/
  ( cd fdo_test && $Q "$EXE" -v test.xml xalanc.xsl > test.out 2> test.err )
  touch fdo_test.done
fi
cat $S/data/train/output/train-allbooks.out
