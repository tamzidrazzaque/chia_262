#!/bin/bash
# submit_img.sh LABEL IDS : like submit.sh but the job is named e_<12 hex of the loadable-image sha> (shared with the loop's evaluator: identical code is simulated once)
D=/scratch/trazzaque/SLICE/boom-research/p8-bench/exchange2_r; L=$1; IDS=$2; B=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/exchange2_r; E=$D/builds/$L/s0/exchange2; [ -f $E ] || E=$B/builds/$L/s0/exchange2
J=e_$(python3 -c "import sys;sys.path.insert(0,'$D/code');import ex2tool;print(ex2tool.image_sha('$E')[:12])")
$D/code/qpush.sh bq "python3 code/ex2tool.py validate $E --input train >> logs/val_$L.txt 2>&1" "MODE=prep code/rtljob.sh $J $E $IDS >> logs/rtl_$J.txt 2>&1" "code/qpush.sh sq 'MODE=sim code/rtljob.sh $J $E $IDS >> logs/rtl_$J.txt 2>&1'"
echo "$L -> job $J"
