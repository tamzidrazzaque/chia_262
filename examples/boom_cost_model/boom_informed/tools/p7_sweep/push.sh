#!/bin/bash
# push.sh NAME : copy built boot image private/img/NAME.img.zst to the p7 instance queue via the manager
# (~/megaboom-driver/sweep/stage). Order: NAME.sha256 + NAME.deadline first, image as NAME.part, sha256 verified
# on the instance, then atomic rename to NAME.img.zst (the runner only picks *.img.zst). Manager copy removed after.
# Marks state/boots/NAME.json status=pushed. Idempotent (re-pushing a pushed boot is a no-op).
set -e
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
N=$1; J=$P/state/boots/$N.json
K="-i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key}"; M=ubuntu@${F2_MANAGER_HOST}; IP=192.168.1.240
read -r st img sha dl < <(python3 -c "import json;b=json.load(open('$J'));print(b['status'],b['img_zst'],b['img_sha256'],b['deadline_wall_s'])")
[ "$st" = built ] || { echo "$N is $st, not pushing"; exit 0; }
[ "$(sha256sum < $img | cut -d' ' -f1)" = "$sha" ] || { echo "local image sha mismatch $N"; exit 2; }
I="ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts -o BatchMode=yes ubuntu@$IP"
ssh $K $M "cat > ~/megaboom-driver/sweep/stage/$N.img.zst.part" < $img
ssh $K $M "cd ~/megaboom-driver/sweep/stage && echo $sha > $N.sha256 && echo $dl > $N.deadline && \
  [ \$(sha256sum < $N.img.zst.part | cut -d' ' -f1) = $sha ] && \
  scp -q -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts $N.sha256 $N.deadline ubuntu@$IP:p7/queue/ && \
  scp -q -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts $N.img.zst.part ubuntu@$IP:p7/queue/$N.part && \
  $I '[ \$(sha256sum < ~/p7/queue/$N.part | cut -d\" \" -f1) = $sha ] && mv ~/p7/queue/$N.part ~/p7/queue/$N.img.zst' && \
  rm -f $N.img.zst.part && echo PUSHED" 2>&1 | grep -v '^Agent pid' | tee /dev/stderr | grep -q PUSHED || { echo "push failed $N"; exit 3; }
python3 - <<PY
import sys, time; sys.path.insert(0, "$P/code")
from p7lib import load_json, save_json
b = load_json("$J"); b["status"] = "pushed"; b["t_pushed"] = time.strftime("%F %T"); save_json("$J", b)
PY
echo "pushed $N"
