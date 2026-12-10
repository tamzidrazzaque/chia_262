#!/bin/bash
# collect_tick.sh : ONE idempotent headless collect pass for the p4 lane (instance 192.168.1.82 only), run every 30 min by cron.
# Finds boots that ended in ~/results/queue.log on .82 but have no private/results/<boot>/.collected marker, pulls only those
# (collect_new.sh: md5 vs manager copy, SPEC validation, results/fpga_results.tsv), marks them, backs up the tsv.
# Lock: state/collect.lock. Log: logs/collect_tick.log. Pause: touch state/STOP_COLLECT. Never touches the queue or the runner.
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
exec 9> $P/state/collect.lock; flock -n 9 || exit 0
[ -e $P/state/STOP_COLLECT ] && exit 0
ts() { date -u '+%FT%TZ'; }
free=$(df -BG --output=avail /scratch | tail -1 | tr -dc 0-9)
[ "$free" -lt 20 ] && { echo "$(ts) DISK GUARD free=${free}G: no pull" ; exit 0; }
ended=$($P/code/f2/inst.sh 'grep " end " ~/results/queue.log' | awk '{print $3}')
[ -z "$ended" ] && { echo "$(ts) could not read queue.log on .82"; exit 0; }
new=""; for d in $ended; do [ -e $P/private/results/$d/.collected ] || [ -e $P/state/skip_$d ] || new="$new $d"; done
[ -z "$new" ] && exit 0
echo "$(ts) collecting:$new"
if $P/code/collect_new.sh $new; then
  for d in $new; do date -u +%FT%TZ > $P/private/results/$d/.collected; done
  cp $P/results/fpga_results.tsv /home/eecs/trazzaque/boom-research-backup/fpga_results_$(date -u +%Y%m%d).tsv
  awk -F'\t' 'NR>2 && $12!="PASS"{print "  NOT-PASS", $1, $4, $5, $12}' $P/results/fpga_results.tsv | grep -v -E ' (ck[ab]j|cjj|cij|cej0[5-8])' 
  echo "$(ts) done:$new rows=$(($(wc -l < $P/results/fpga_results.tsv)-2))"
else
  echo "$(ts) collect_new FAILED for:$new (will retry next tick)"
fi
