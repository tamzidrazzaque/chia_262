#!/bin/bash
# Runs ON my own F2 instance (.82) in screen "p4wd". Kills a wedged FireSim driver (uartlog silent > STALE s) so run_queue.sh moves on.
STALE=${STALE:-10800}
while true; do
  sleep 300
  screen -ls | grep -q fsim0 || continue
  m=$(stat -c %Y /home/ubuntu/sim/uartlog 2>/dev/null) || continue
  age=$(( $(date +%s) - m ))
  if [ "$age" -gt "$STALE" ]; then
    echo "$(date -u +%FT%TZ) uartlog stale ${age}s -> SIGTERM driver" >> /home/ubuntu/results/watchdog.log
    sudo pkill -TERM -f "FireSim-f2 +permissive"
    sleep 120
  fi
done
