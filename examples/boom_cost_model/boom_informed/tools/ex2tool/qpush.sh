#!/bin/bash
# qpush.sh QUEUE "cmd"...: append commands to a queue (atomic)
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; Q=$D/results/$1.q; shift; touch $Q
exec 7>$D/locks/$(basename $Q .q).lock; flock 7; printf '%s\n' "$@" >> $Q
