#!/bin/bash
# loop_driver3.sh RUNID [uloop args]: re-enter the loop every 10 min until every candidate is in a terminal state (decided/pruned/invalid/failed/identical) or STOP exists.
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; RUN=$1; shift
SP=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad
export PYTHONPATH=/scratch/trazzaque/SLICE/boom-research/p8-loop/code:$D/code:$SP/chia_main ULOOP_CHIA_PATH=$SP/chia_main PYTHONDONTWRITEBYTECODE=1 EX2_DIR=$D
RR=${RUNROOT:-$D/runs}; cd $D
while [ ! -f $RR/$RUN/STOP ]; do
  nice -n 15 $SP/venv/bin/python -m uloop run --arch arch/exchange2.yaml --bench exchange2 --run-root $RR --run-id $RUN --executor chia --cpus 4 --wait-s 30 --no-novelty "$@" >> logs/loop_$RUN.log 2>&1
  pend=$(python3 - <<PY
import json,glob
n=0
for f in glob.glob('$RR/$RUN/exchange2/cands/*/state.json'):
    if '/stock/' in f: continue
    s=json.load(open(f)).get('state')
    if s not in ('decided','pruned','invalid','failed','identical_to_control','unrankable'): n+=1
print(n)
PY
)
  echo "$(date +%T) loop pass ended, pending candidates: $pend" >> logs/loop_$RUN.log
  [ "$pend" = 0 ] && break
  sleep 600
done
