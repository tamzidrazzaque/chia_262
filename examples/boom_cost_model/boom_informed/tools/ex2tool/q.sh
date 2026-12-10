#!/bin/bash
# q.sh NAME: FIFO command-queue worker (one command at a time); queue file results/NAME.q, log results/NAME.log; stop: touch results/NAME.stop
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; Q=$D/results/$1.q; touch $Q
while [ ! -f $D/results/$1.stop ]; do
  exec 7>$D/locks/$1.lock; flock 7
  line=$(grep -v '^#' $Q | grep -v '^$' | head -1)
  [ -n "$line" ] && { awk -v l="$line" 'BEGIN{d=0} {if(!d && $0==l){d=1; next} print}' $Q > $Q.tmp; mv $Q.tmp $Q; }
  flock -u 7; exec 7>&-
  [ -z "$line" ] && { sleep 20; continue; }
  echo "$(date +%F_%T) start $line" >> $D/results/$1.log
  (cd $D && bash -c "$line") >> $D/logs/q_$1.out 2>&1
  echo "$(date +%F_%T) done rc=$? $line" >> $D/results/$1.log
done
