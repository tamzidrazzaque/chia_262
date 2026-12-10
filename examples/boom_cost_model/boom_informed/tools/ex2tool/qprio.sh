#!/bin/bash
# sqprio.sh PATTERN [front|back]: move the queued sim commands matching PATTERN to the back (default) or front of results/sq.q (atomic, under the queue lock)
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; Q=$D/results/${3:-sq}.q; pat=$1; where=${2:-back}
exec 7>$D/locks/${3:-sq}.lock; flock 7
grep -- "$pat" $Q > $Q.m; grep -v -- "$pat" $Q > $Q.r
if [ "$where" = back ]; then cat $Q.r $Q.m > $Q.tmp; else cat $Q.m $Q.r > $Q.tmp; fi
mv $Q.tmp $Q; rm -f $Q.m $Q.r; wc -l $Q
