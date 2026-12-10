#!/bin/bash
# launch.sh VARIANT: detached pipeline: sampled-RTL windows {0,7,12 logic; 1,9,4,10 brute} then QEMU validate train. Restartable.
D=/scratch/trazzaque/SLICE/boom-research/p10-ifconv; B=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p10-bulk/ifconv
export EX2_BULK=$B; v=$1; s=${2:-0}; exe=$B/builds/$v/s$s/exchange2; n=${v}_s$s
cd $D/jobs
NS=${NS:-4} NQ=${NQ:-2} $D/code/rtljob.sh $n $exe 0,7,12,1,9,4,10 >> $D/logs/rtljob_$n.log 2>&1
echo "rtljob rc=$? $(date +%T)" >> $D/logs/rtljob_$n.log
