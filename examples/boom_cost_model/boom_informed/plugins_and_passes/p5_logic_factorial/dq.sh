#!/bin/bash
# dq.sh: worker; pops lines "<elf> <log>" from results/rtl/queue.txt (top first) and runs them; start 2 workers max.
# stop: touch results/rtl/dq.stop
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; Q=$D/results/rtl/queue.txt; touch $Q
while [ ! -f $D/results/rtl/dq.stop ]; do
  exec 7>$D/locks/q.lock; flock 7
  line=$(grep -v '^#' $Q | grep -v '^$' | head -1)
  if [ -n "$line" ]; then grep -vxF "$line" $Q > $Q.tmp; mv $Q.tmp $Q; fi
  flock -u 7; exec 7>&-
  if [ -z "$line" ]; then sleep 30; continue; fi
  set -- $line
  [ -f "$2" ] && grep -q "LK-END\|RVS-END" "$2" && continue
  echo "$(date +%F_%T) start $line" >> $D/results/rtl/dq.log
  $D/code/runsim.sh $1 $2
  echo "$(date +%F_%T) done $line $(tail -1 $2)" >> $D/results/rtl/dq.log
done
