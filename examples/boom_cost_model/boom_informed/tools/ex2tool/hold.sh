#!/bin/bash
# hold.sh hold|release: disk-guard for the queues. hold: move the pending commands of bq/sq aside (running commands finish, no new command starts);
# release: put them back (ahead of anything pushed meanwhile). Rule: no new jobs when /scratch free < 40 GB.
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r
for q in bq sq; do
  exec 7>$D/locks/$q.lock; flock 7
  if [ "$1" = hold ]; then [ -s $D/results/$q.q ] && cat $D/results/$q.q >> $D/results/$q.held && : > $D/results/$q.q
  else [ -s $D/results/$q.held ] && { cat $D/results/$q.held $D/results/$q.q > $D/results/$q.tmp; mv $D/results/$q.tmp $D/results/$q.q; rm -f $D/results/$q.held; }
  fi
  flock -u 7; exec 7>&-
done
