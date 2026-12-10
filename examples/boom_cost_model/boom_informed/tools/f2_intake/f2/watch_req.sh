#!/bin/bash
# watch_req.sh : emit a line when any p5/p6 fpga_requests.json appears/changes, or my instance's queue.log gains a line.
cd /scratch/trazzaque/SLICE/boom-research
snap() { ls -l --time-style=+%s p[568]-*/fpga_requests.json p8-bench/*/fpga_requests.json 2>/dev/null | awk '{print $6,$7}'; }
q() { /scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/code/f2/inst.sh 'tail -1 ~/results/queue.log' 2>/dev/null | grep -v 'Agent pid'; }
a=$(snap); b=$(q)
while true; do
  sleep 300
  n=$(snap); [ "$n" != "$a" ] && { diff <(echo "$a") <(echo "$n") | grep '^>' | sed 's/^/REQ /'; a=$n; }
  m=$(q); [ -n "$m" ] && [ "$m" != "$b" ] && { echo "QUEUE $m"; b=$m; }
done
