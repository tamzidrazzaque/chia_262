#!/bin/bash
# runner.sh : runs ON the p7 sweep F2 instance in screen "p7q" (started by ~/p7/ensure_runner.sh, also @reboot cron).
# Derived from p4-fpga-spec code/f2/run_queue.sh. Processes ~/p7/queue/NAME.img.zst in name order, one boot at a time:
#   claim (atomic mv to NAME.claimed) -> sha256 check -> AGFI check/reload -> unzstd -> FireSim driver (start_sim.sh)
#   -> watchdog (wall deadline from NAME.deadline, or no uartlog growth for STALL s) -> rdump /p7out -> results/NAME/end.
# Never exits on a bad boot: it records the status and moves on. ~/p7/queue/STOP pauses before the next boot.
# Restart-safe: if a boot was in progress when the runner died, it re-attaches to the running driver or finalizes it.
set -u
H=/home/ubuntu/p7; S=$H/sim; Q=$H/queue; R=$H/results
AGFI=agfi-0f4582f3f39b9a8a4
STALL=${STALL:-10800}
exec 9> $H/runner.lock
flock -n 9 || { echo "runner already running"; exit 0; }
mkdir -p $R $Q
log() { echo "$(date -u +%FT%TZ) $*" >> $R/queue.log; }
driver_up() { screen -ls | grep -q '\.fsim0'; }
agfi_ok() { sudo fpga-describe-local-image -S 0 -R -H 2>/dev/null | grep -q "$AGFI.*loaded\|loaded.*$AGFI"; }
reload_agfi() {
  log "reloading AGFI"
  sudo fpga-clear-local-image -S 0 -A >/dev/null 2>&1
  for i in $(seq 120); do sudo fpga-describe-local-image -S 0 -R -H | grep -q cleared && break; sleep 1; done
  sudo fpga-load-local-image -S 0 -I $AGFI -A >/dev/null 2>&1
  for i in $(seq 300); do agfi_ok && break; sleep 1; done
  agfi_ok
}
kill_driver() {
  sudo pkill -INT -f 'FireSim-f2 \+permissive' ; sleep 60
  sudo pkill -KILL -f 'FireSim-f2 \+permissive'; sleep 5
  screen -S fsim0 -X quit 2>/dev/null; sleep 2
}
finish() {  # finish NAME STATUS
  local name=$1 st=$2
  cp -f $S/uartlog $S/heartbeat.csv $S/driver_args.txt $R/$name/ 2>/dev/null
  [ -f $S/cur.img ] && debugfs -R "rdump /p7out $R/$name" $S/cur.img > $R/$name/rdump.log 2>&1
  local n=$(ls $R/$name/p7out 2>/dev/null | wc -l)
  echo "$st $(date -u +%FT%TZ) jobs=$n" > $R/$name/end.tmp && mv $R/$name/end.tmp $R/$name/end
  log "end $name status=$st results=$n"
  rm -f $S/cur.img $S/cur.name $Q/$name.claimed
  [ "$st" = ok ] || reload_agfi || log "AGFI reload FAILED"
}
watch_boot() {  # watch_boot NAME : until the driver exits or the watchdog fires
  local name=$1 dl=$(cat $Q/$name.deadline 2>/dev/null || echo 172800)
  local t0=$(stat -c %Y $R/$name/begin) last=0 lastchg=$(date +%s)
  while driver_up; do
    sleep 30
    cp -f $S/uartlog $R/$name/uartlog 2>/dev/null
    local sz=$(stat -c %s $S/uartlog 2>/dev/null || echo 0) now=$(date +%s)
    [ "$sz" != "$last" ] && { last=$sz; lastchg=$now; }
    if [ $((now - t0)) -gt $dl ]; then log "WATCHDOG $name wall deadline ${dl}s"; kill_driver; finish $name watchdog_deadline; return; fi
    if [ $((now - lastchg)) -gt $STALL ]; then log "WATCHDOG $name uartlog stalled ${STALL}s"; kill_driver; finish $name watchdog_stall; return; fi
  done
  if grep -aq P7ALLDONE $S/uartlog 2>/dev/null; then finish $name ok; else finish $name exited_early; fi
}
# --- recovery after a runner restart
if [ -f $S/cur.name ]; then
  name=$(cat $S/cur.name)
  if driver_up; then log "runner restart: re-attaching to $name"; watch_boot $name
  else log "runner restart: $name had no driver"; finish $name aborted_runner; fi
fi
while true; do
  if [ -e $Q/STOP ]; then sleep 60; continue; fi
  next=$(ls $Q/*.img.zst 2>/dev/null | sort | head -1)
  [ -z "$next" ] && { sleep 30; continue; }
  name=$(basename $next .img.zst)
  mv $next $Q/$name.claimed 2>/dev/null || continue
  mkdir -p $R/$name
  if [ "$(sha256sum < $Q/$name.claimed | cut -d' ' -f1)" != "$(cat $Q/$name.sha256 2>/dev/null)" ]; then
    log "begin $name SHA256 MISMATCH"; echo "badsha $(date -u +%FT%TZ)" > $R/$name/end; rm -f $Q/$name.claimed; continue; fi
  if ! agfi_ok && ! reload_agfi; then log "AGFI not loadable; requeue $name, sleep 600"; mv $Q/$name.claimed $Q/$name.img.zst; sleep 600; continue; fi
  [ -f $S/uartlog ] && cp -f $S/uartlog $R/prev_$(date -u +%Y%m%dT%H%M%S).uartlog
  rm -f $S/cur.img; zstd -dqf $Q/$name.claimed -o $S/cur.img || { log "unzstd failed $name"; finish $name unzstd_fail; continue; }
  echo $name > $S/cur.name
  date -u +%FT%TZ > $R/$name/begin
  log "begin $name"
  if ! bash $H/start_sim.sh $S $S/cur.img $S/br-base-bin > $R/$name/start.txt 2>&1; then
    log "start failed $name: $(tail -2 $R/$name/start.txt | tr '\n' ' ')"; finish $name start_fail; sleep 60; continue; fi
  watch_boot $name
done
