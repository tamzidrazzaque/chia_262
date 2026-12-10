#!/bin/bash
# run_val.sh LABEL PAR BENCH... : validate + icount, PAR at a time, nice 15, idempotent (cached results skipped)
P=/scratch/trazzaque/SLICE/boom-research/p9-union
L=$1; PAR=$2; shift 2
mkdir -p $P/logs/val
printf "%s\n" "$@" | xargs -P $PAR -I{} bash -c "nice -n 15 python3 $P/code/p9val.py $L {} ${IC---icount} >> $P/logs/val/${L}__{}.log 2>&1"
