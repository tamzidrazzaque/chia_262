#!/bin/bash
# inst2.sh 'CMD' : run CMD on the p7 sweep instance ONLY (i-0ccdf7323fadefce0, 192.168.1.240) via the manager.
# Refuses any other IP (never Corey's/Anish's hosts, never the p4/phase-3 lane i-096e5833923c87770 / 192.168.1.82).
IP=${P7_INST_IP:-192.168.1.240}
case "$IP" in 192.168.1.240) ;; *) echo "refusing: $IP is not the p7 sweep instance"; exit 9 ;; esac
exec 3>&1
ssh -i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key} -o ConnectTimeout=30 -o ServerAliveInterval=30 -o BatchMode=yes ubuntu@${F2_MANAGER_HOST} \
  "ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts -o ConnectTimeout=30 -o ServerAliveInterval=30 -o BatchMode=yes ubuntu@$IP $(printf '%q' "$1")" 2>&1 | grep -v '^Agent pid'
exit ${PIPESTATUS[0]}
