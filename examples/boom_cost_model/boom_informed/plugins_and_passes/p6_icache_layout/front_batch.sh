#!/bin/bash
# front_batch.sh EXELIST OUTDIR RUNDIR NPAR [plugin args] : rvfront over a list of exes, NPAR at a time (skips done ones)
L=$1; O=$2; RD=$3; N=$4; shift 4; H=$(dirname $(readlink -f $0))
cat $L | xargs -P $N -I{} sh -c 'b=$(basename {}); b=${b#cpuxalan_r_base.}; [ -s '$O'/$b ] || '$H'/front_run.sh {} '$O'/$b '$RD' '"$*"
