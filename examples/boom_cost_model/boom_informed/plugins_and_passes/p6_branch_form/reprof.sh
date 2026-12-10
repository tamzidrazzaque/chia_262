#!/bin/bash
# reprof.sh S ARG: re-profile the marked stock build on TEST with the interval-capable bfprof -> prof/<s>.test2
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; s=$1; A=$2; cd $D
rd=$(ls -d spec/out-mk_$s/benchspec/CPU/*_r/run/run_base_test_mk_$s.0000); exe=$(ls $D/$rd/*_base.mk_$s)
MAP=$D/prof/$s.map code/prof.sh $exe $D/$rd $D/prof/$s.test2 0 $A
