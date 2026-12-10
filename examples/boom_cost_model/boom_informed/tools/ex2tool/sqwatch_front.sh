#!/bin/bash
# sqwatch_front.sh PATTERN...: keep sim-queue lines matching a PATTERN at the front of results/sq.q (high-priority candidates)
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r
while [ ! -f $D/results/sqwatch.stop ]; do for p in "$@"; do grep -q -- "$p" $D/results/sq.q 2>/dev/null && $D/code/sqprio.sh "$p" front > /dev/null; done; sleep 30; done
