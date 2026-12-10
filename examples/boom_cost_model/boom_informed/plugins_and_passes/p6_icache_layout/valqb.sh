#!/bin/bash
# valq.sh LANE BENCH SIZE EXE... : sequential valrun.sh over EXEs (outputs results/val_<SIZE>/<name>)
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; L=$1; B=$2; S=$3; shift 3
for e in "$@"; do echo "$(date) $e"; $D/code/valrun.sh $B $S $e $D/results/val_$S/${B%%.*}_$(basename $e); tail -1 $D/results/val_$S/${B%%.*}_$(basename $e).val; done
