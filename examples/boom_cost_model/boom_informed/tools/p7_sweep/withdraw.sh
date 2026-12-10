#!/bin/bash
# withdraw.sh NAME : take a pushed boot that has NOT started back out of the instance queue (atomic mv; if the runner
# already claimed it, nothing happens). Its jobs return to the plan. Used when wave-2 configs arrive.
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep; N=$1
out=$($P/code/f2/inst2.sh "mv ~/p7/queue/$N.img.zst ~/p7/queue/$N.withdrawn 2>/dev/null && rm -f ~/p7/queue/$N.withdrawn && echo WITHDRAWN")
if echo "$out" | grep -q WITHDRAWN; then
  python3 -c "
import sys,time; sys.path.insert(0,'$P/code'); from p7lib import *
f='$P/state/boots/$N.json'; b=load_json(f); b['status']='withdrawn'; b['t_withdrawn']=time.strftime('%F %T'); save_json(f,b)
import os; os.path.exists(b['img_zst']) and os.remove(b['img_zst'])"
  echo "withdrawn $N"
else echo "$N not withdrawn (already started or absent)"; fi
