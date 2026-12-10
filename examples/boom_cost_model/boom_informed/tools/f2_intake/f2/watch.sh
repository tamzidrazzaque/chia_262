#!/bin/bash
# watch.sh : poll my instance's uartlog; print new P4*/FireSim summary lines; exit when the sim screen is gone.
D=$(dirname $0); seen=0
while true; do
  out=$($D/inst.sh 'grep -naE "P4|Simulation complete|Emulation Performance|Wallclock|Target Cycles|Frequency|FAIL|rror|panic|deadlock" ~/sim/uartlog | tail -40; screen -ls | grep -c fsim0' 2>/dev/null)
  alive=$(echo "$out" | tail -1)
  echo "$out" | head -n -1 | while IFS= read -r l; do n=${l%%:*}; [ "$n" -gt "$seen" ] 2>/dev/null && echo "$l"; done
  last=$(echo "$out" | head -n -1 | tail -1); n=${last%%:*}; [ -n "$n" ] && [ "$n" -gt "$seen" ] 2>/dev/null && seen=$n
  [ "$alive" = 0 ] && { echo "SIM_EXITED"; exit 0; }
  sleep 60
done
