#!/bin/bash
# collect.sh : pull ~/results (uartlogs + rdumped /p4out) from my instance via the manager into
# private/results/, then summarize.py validates (SPEC compare) and tabulates. No SPEC material here.
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
K="-i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key}"; M=ubuntu@${F2_MANAGER_HOST}
mkdir -p $P/private/results $P/results
ssh $K $M 'mkdir -p ~/megaboom-driver/results && rsync -a -e "ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/known_hosts" ubuntu@192.168.1.82:/home/ubuntu/results/ ~/megaboom-driver/results/ && tar -C ~/megaboom-driver -cf - results' > $P/private/results.raw
python3 - "$P/private/results.raw" "$P/private/results.tar" <<'PY'
import sys
b = open(sys.argv[1], 'rb').read()
while b.startswith(b'Agent pid'):          # manager bashrc prints this before the stream
    b = b[b.index(b'\n') + 1:]
open(sys.argv[2], 'wb').write(b)
PY
tar -C $P/private -xf $P/private/results.tar && rm -f $P/private/results.raw
python3 $P/code/summarize.py
