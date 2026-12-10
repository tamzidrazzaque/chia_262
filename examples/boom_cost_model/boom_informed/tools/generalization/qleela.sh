#!/bin/bash
# qleela.sh KEY : QEMU-user REFRATE validation + icount of a leela exe listed in private/leela_exes.json (exe sha256 checked).
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
BK=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/generalization
SPEC=/home/eecs/trazzaque/spec2017-research/install
K=$1; mkdir -p $H/results/qleela
EXE=$(python3 -c "import json;print(json.load(open('$H/private/leela_exes.json'))['$K']['exe'])"); SHA=$(python3 -c "import json;print(json.load(open('$H/private/leela_exes.json'))['$K']['sha256'])")
got=$(sha256sum $EXE | cut -d' ' -f1); [ "$got" = "$SHA" ] || { echo "SHA MISMATCH $K"; exit 4; }
W=$BK/runl/$K; rm -rf $W; mkdir -p $W/bpd; cp $BK/stage_ref/p4/ref/541.leela_r/ref.sgf $W/; cp $EXE $W/leela_r; cd $W; export BPDIR=$W/bpd
t0=$(date +%s); nice -n 15 $H/code/qw.sh ./leela_r ref.sgf > ref.out 2> ref.err; rc=$?; t1=$(date +%s)
ins=$(cat bpd/bp.* | awk '$1=="I"{s+=$2}END{print s}')
cmp=$(cd $SPEC && . ./shrc >/dev/null 2>&1; cd $W; $SPEC/bin/specperl $SPEC/bin/harness/specdiff -m -l 10 $SPEC/benchspec/CPU/541.leela_r/data/refrate/output/ref.out ref.out > ref.out.cmp 2>&1 && echo PASS || echo FAIL)
echo "{\"key\":\"$K\",\"size\":\"ref\",\"rc\":$rc,\"icount\":$ins,\"specdiff\":\"$cmp\",\"wall_s\":$((t1-t0)),\"sha256\":\"$SHA\",\"source\":\"qemu-icount+qemu-functional\"}" > $H/results/qleela/$K.ref.json
cat bpd/bp.* | awk '$1=="T"' > $BK/runl/$K.T; cat $H/results/qleela/$K.ref.json
