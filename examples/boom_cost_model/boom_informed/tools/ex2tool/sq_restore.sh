#!/bin/bash
# waits until the F4 sim job has started (sq.log) and then re-appends the deferred sim lines
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r
until grep -q "start MODE=sim code/rtljob.sh e_e313edbe38ae" $D/results/sq.log 2>/dev/null; do sleep 30; done
exec 7>$D/locks/sq.lock; flock 7; cat $D/results/sq.deferred >> $D/results/sq.q; rm -f $D/results/sq.deferred
