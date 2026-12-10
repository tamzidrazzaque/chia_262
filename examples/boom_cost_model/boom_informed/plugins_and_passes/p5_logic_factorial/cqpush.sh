#!/bin/bash
# cqpush.sh [-f] "cmd" ... : append (or with -f prepend) commands to the queue
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; Q=$D/results/cq.txt; touch $Q
front=0; [ "$1" = -f ] && { front=1; shift; }
exec 7>$D/locks/cq.lock; flock 7
if [ $front = 1 ]; then { printf '%s\n' "$@"; cat $Q; } > $Q.tmp; mv $Q.tmp $Q; else printf '%s\n' "$@" >> $Q; fi
