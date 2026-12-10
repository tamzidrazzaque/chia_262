#!/bin/bash
# loop_driver.sh RUNID [extra uloop args]: run the unified loop on this benchmark, re-entering until it reports a final status.
# Restartable (every stage short-circuits on its receipt). Stop: touch runs/RUNID/STOP.  Log: logs/loop_RUNID.log
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; RUN=$1; shift
SP=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad
export PYTHONPATH=/scratch/trazzaque/SLICE/boom-research/p8-loop/code:$D/code:$SP/chia_main ULOOP_CHIA_PATH=$SP/chia_main PYTHONDONTWRITEBYTECODE=1 EX2_DIR=$D
cd $D
while [ ! -f ${RUNROOT:-runs}/$RUN/STOP ]; do
  nice -n 15 $SP/venv/bin/python -m uloop run --arch arch/exchange2.yaml --bench exchange2 --run-root ${RUNROOT:-runs} --run-id $RUN --executor chia --cpus 4 --wait-s 30 --no-novelty "$@" >> logs/loop_$RUN.log 2>&1
  st=$(python3 -c "import json;print(json.load(open('${RUNROOT:-runs}/$RUN/exchange2/state.json')).get('phase'))" 2>/dev/null)
  echo "$(date +%T) loop pass ended, phase=$st" >> logs/loop_$RUN.log
  [ "$st" = done ] && break
  sleep 300
done
