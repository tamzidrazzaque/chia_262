#!/bin/bash
# sqwatch.sh PATTERN...: keep sim-queue lines matching any PATTERN at the back of results/sq.q (low-priority candidates, e.g. the generalized-model seed)
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r
while [ ! -f $D/results/sqwatch.stop ]; do for p in "$@"; do grep -q -- "$p" $D/results/sq.q 2>/dev/null && $D/code/sqprio.sh "$p" back > /dev/null; done; sleep 30; done
