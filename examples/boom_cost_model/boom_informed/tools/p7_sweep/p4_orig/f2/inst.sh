#!/bin/bash
# inst.sh 'CMD' : run CMD on MY F2 instance only (i-096e5833923c87770, 192.168.1.82) via the manager.
IP=${P4_INST_IP:-192.168.1.82}
case "$IP" in 192.168.1.82) ;; *) echo "refusing: $IP is not my instance"; exit 9 ;; esac
ssh -i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key} ubuntu@${F2_MANAGER_HOST} \
  "ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=~/megaboom-driver/known_hosts -o ConnectTimeout=20 ubuntu@$IP $(printf '%q' "$1")" 2>&1 | grep -v '^Agent pid'
