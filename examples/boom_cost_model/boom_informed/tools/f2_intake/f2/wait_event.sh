#!/bin/bash
# wait_event.sh [SECONDS=580] : block until a p5/p6 fpga_requests.json appears/changes, or my instance's queue.log gains a line.
# State in ~/.p4wait (so consecutive calls see changes that happened between them).
cd /scratch/trazzaque/SLICE/boom-research
ST=$HOME/.p4wait; mkdir -p $ST
snap() { ls -l --time-style=+%s p[568]-*/fpga_requests.json p8-bench/*/fpga_requests.json 2>/dev/null | awk '{print $6,$7}'; }
q() { /scratch/trazzaque/SLICE/boom-research/p4-fpga-spec/code/f2/inst.sh 'tail -1 ~/results/queue.log' 2>/dev/null | grep -v 'Agent pid'; }
[ -f $ST/req ] || snap > $ST/req
[ -f $ST/q ] || q > $ST/q
end=$(( $(date +%s) + ${1:-580} )); n=0
while [ $(date +%s) -lt $end ]; do
  s=$(snap); if [ "$s" != "$(cat $ST/req)" ]; then diff <(cat $ST/req) <(echo "$s") | grep '^>' | sed 's/^> /REQ /'; echo "$s" > $ST/req; exit 0; fi
  if [ $((n % 4)) = 0 ]; then m=$(q); if [ -n "$m" ] && [ "$m" != "$(cat $ST/q)" ]; then echo "QUEUE $m"; echo "$m" > $ST/q; exit 0; fi; fi
  n=$((n+1)); sleep 30
done
echo "timeout $(date -u +%FT%TZ)"
