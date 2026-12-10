#!/bin/bash
# boot_setup.sh : (on the instance) after a reboot (@reboot cron) or at first setup: aws-fpga SDK, load the MegaBOOM
# AGFI on slot 0, verify, then start the runner. Mirrors p4-fpga-spec code/f2/infrasetup.sh. Idempotent.
AGFI=agfi-0f4582f3f39b9a8a4
cd /home/ubuntu
exec >> /home/ubuntu/p7/boot_setup.log 2>&1
echo "== $(date -u +%FT%TZ) boot_setup"
[ -d aws-fpga ] || git clone -q https://github.com/firesim/aws-fpga-firesim-f2.git aws-fpga
(cd aws-fpga && source sdk_setup.sh > /home/ubuntu/sdk_setup.log 2>&1); echo "sdk_setup rc=$?"
if ! sudo fpga-describe-local-image -S 0 -R -H | grep -q "$AGFI"; then
  sudo fpga-clear-local-image -S 0 -A
  until sudo fpga-describe-local-image -S 0 -R -H | grep -q cleared; do sleep 1; done
  sudo fpga-load-local-image -S 0 -I $AGFI -A
  until sudo fpga-describe-local-image -S 0 -R -H | grep -q loaded; do sleep 1; done
fi
sudo fpga-describe-local-image -S 0 -R -H
bash /home/ubuntu/p7/ensure_runner.sh
