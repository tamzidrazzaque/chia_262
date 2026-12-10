#!/bin/bash
# Runs ON the p7 sweep instance. start_sim.sh RUNDIR IMG BOOTBIN  (copy of p4-fpga-spec code/f2/start_sim.sh)
# Launches the FireSim driver in screen exactly like FireSim/CHIA (script -f -> uartlog).
set -eu
R=$1; IMG=$2; BIN=$3
cd $R
sudo fpga-describe-local-image -S 0 -R -H | grep -q 'agfi-0f4582f3f39b9a8a4' || { echo "AGFI not loaded"; exit 1; }
rm -f uartlog heartbeat.csv
ARGS="+permissive +blkdev0=$IMG +blkdev-log0=blkdev-log0 +trace-select=1 +trace-start=0 +trace-end=-1 +trace-output-format=0 +dwarf-file-name=$BIN-dwarf +autocounter-readrate=0 +autocounter-filename-base=AUTOCOUNTERFILE +print-start=0 +print-end=-1 +slotid=0 +permissive-off +prog0=$BIN"
echo "$ARGS" > driver_args.txt
screen -S fsim0 -d -m bash -c "script -f -c 'stty intr ^] && sudo LD_LIBRARY_PATH=$R ./FireSim-f2 $ARGS && stty intr ^c' uartlog"
sleep 2; screen -ls || true
