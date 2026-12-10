#!/bin/bash
# Runs ON my own F2 instance in its own screen ("p4q"). Processes ~/queue/*.img.zst in name order:
# for each: unpack, boot it on FireSim (start_sim.sh), wait for the driver to exit, then keep the
# uartlog/heartbeat and rdump /p4out from the image into ~/results/NAME/. Stops if ~/queue/STOP exists.
set -u
S=/home/ubuntu/sim; Q=/home/ubuntu/queue; R=/home/ubuntu/results
mkdir -p $R
while true; do
  while screen -ls | grep -q fsim0; do sleep 30; done   # never overlap a running driver
  [ -e $Q/STOP ] && { echo "$(date -u +%FT%TZ) STOP file"; break; }
  next=$(ls $Q/*.img.zst 2>/dev/null | head -1)
  [ -z "$next" ] && { sleep 30; continue; }
  name=$(basename $next .img.zst)
  [ -f $S/uartlog ] && cp -f $S/uartlog $R/prev_$(date -u +%Y%m%dT%H%M%S).uartlog   # keep the previous boot's log
  echo "$(date -u +%FT%TZ) begin $name"
  mkdir -p $R/$name
  zstd -dqf $next -o $S/cur.img && mv $next $Q/done_$name.img.zst.used
  bash /home/ubuntu/start_sim.sh $S $S/cur.img $S/br-base-bin > $R/$name/start.txt 2>&1 || { echo "start failed"; cat $R/$name/start.txt; break; }
  while screen -ls | grep -q fsim0; do sleep 30; cp -f $S/uartlog $R/$name/uartlog 2>/dev/null; done
  cp -f $S/uartlog $S/heartbeat.csv $S/driver_args.txt $R/$name/ 2>/dev/null
  debugfs -R "rdump /p4out $R/$name" $S/cur.img > $R/$name/rdump.log 2>&1
  echo "$(date -u +%FT%TZ) end $name results=$(ls $R/$name/p4out 2>/dev/null | wc -l)"
  rm -f $S/cur.img
done
