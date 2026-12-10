#!/bin/bash
# intake_watch.sh : poll every 30 min (up to N=${1:-12} times) until req_diff.sh reports a NEW/CHANGED/GONE entry or a queue/collect problem; prints it and exits.
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
for i in $(seq 1 ${1:-12}); do
  sleep 1800
  out=$($P/code/req_diff.sh 2>&1); [ -n "$out" ] && { echo "REQ CHANGE:"; echo "$out"; exit 0; }
  tail -1 $P/logs/collect_tick.log
done
echo "no change after $1 polls"
