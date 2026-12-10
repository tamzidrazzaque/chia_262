#!/bin/bash
# Runs ON my own F2 instance (never on Corey's/Anish's hosts). Mirrors chia/firesim/run_node.py
# _infrasetup_host: install firesim aws-fpga SDK, clear slot 0, load the MegaBOOM AGFI, verify.
set -u
AGFI=${AGFI:-agfi-0f4582f3f39b9a8a4}
cd /home/ubuntu
[ -d aws-fpga ] || git clone -q https://github.com/firesim/aws-fpga-firesim-f2.git aws-fpga
(cd aws-fpga && source sdk_setup.sh > /home/ubuntu/sdk_setup.log 2>&1); echo "sdk_setup rc=$?"
sudo fpga-clear-local-image -S 0 -A
until sudo fpga-describe-local-image -S 0 -R -H | grep -q cleared; do sleep 1; done
sudo fpga-load-local-image -S 0 -I $AGFI -A
until sudo fpga-describe-local-image -S 0 -R -H | grep -q loaded; do sleep 1; done
sudo fpga-describe-local-image -S 0 -R -H
