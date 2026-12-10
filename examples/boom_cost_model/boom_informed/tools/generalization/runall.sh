#!/bin/bash
# runall.sh SIZE LABEL... : sequential (restartable: skips labels with a result json)
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
SZ=$1; shift
for l in "$@"; do [ -s $H/results/qrun/$l.$SZ.json ] || $H/code/qrun.sh $l $SZ; done
