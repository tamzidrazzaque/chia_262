#!/bin/bash
# enqueue.sh LOCAL_IMG_ZST QNAME : local image -> manager stage -> my instance ~/queue/QNAME.img.zst (atomic rename, sha256 checked)
set -e
P=/scratch/trazzaque/SLICE/boom-research/p4-fpga-spec
L=$1; Q=$2; h=$(sha256sum $L | cut -d' ' -f1)
$P/code/f2/put.sh $L /home/ubuntu/megaboom-driver/p4lane/stage/$Q.img.zst
ssh -i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key} ubuntu@${F2_MANAGER_HOST} "cd ~/megaboom-driver/p4lane/stage && scp -q -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/known_hosts $Q.img.zst ubuntu@192.168.1.82:/home/ubuntu/queue/$Q.part" 2>&1 | grep -v '^Agent pid' || true
r=$($P/code/f2/inst.sh "sha256sum ~/queue/$Q.part" | cut -d' ' -f1)
[ "$r" = "$h" ] || { echo "HASH MISMATCH on instance for $Q"; exit 2; }
$P/code/f2/inst.sh "mv ~/queue/$Q.part ~/queue/$Q.img.zst && ls ~/queue | grep -v done_"
