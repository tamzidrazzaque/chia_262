#!/bin/bash
# watch2.sh : every 5 min print new P4RESULT lines (all boots) and queue.log events from my instance.
D=$(dirname $0); declare -A seen
while true; do
  out=$($D/inst.sh 'cat ~/results/queue.log 2>/dev/null; grep -ahE "P4RESULT|P4ALLDONE|Kernel panic|deadlock|Assertion" ~/sim/uartlog ~/results/*/uartlog ~/results/prev_*.uartlog 2>/dev/null | sort -u' 2>/dev/null)
  while IFS= read -r l; do [ -z "$l" ] && continue; [ -n "${seen[$l]}" ] && continue; seen[$l]=1; echo "$l"; done <<< "$out"
  sleep 300
done
