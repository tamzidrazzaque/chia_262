#!/bin/bash
# cq.sh: command-queue worker (run exactly 2 = the CPU budget). Pops the first line of results/cq.txt and runs it with
# bash -c in $D. All heavy work (Verilator sims, QEMU profiles/checkpoints, SPEC builds) goes through this queue.
# Lines starting with '!' are pushed to the front by cqpush.sh -f. Stop: touch results/cq.stop
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; Q=$D/results/cq.txt; touch $Q
while [ ! -f $D/results/cq.stop ]; do
  exec 7>$D/locks/cq.lock; flock 7
  line=$(grep -v '^#' $Q | grep -v '^$' | head -1)
  if [ -n "$line" ]; then awk -v l="$line" 'BEGIN{d=0} {if(!d && $0==l){d=1; next} print}' $Q > $Q.tmp; mv $Q.tmp $Q; fi
  flock -u 7; exec 7>&-
  if [ -z "$line" ]; then sleep 20; continue; fi
  echo "$(date +%F_%T) [$$] start $line" >> $D/results/cq.log
  (cd $D && bash -c "$line") >> $D/logs/cq_$$.log 2>&1
  echo "$(date +%F_%T) [$$] done rc=$? $line" >> $D/results/cq.log
done
