#!/bin/bash
# qbench.sh BENCH LABEL [SIZE=ref]: run the staged command list of BENCH for p4 LABEL under QEMU with instruction counting (bpstat inline plugin),
# in a copy of the staged inputs under the bulk dir. Result: results/qbench/BENCH.LABEL.SIZE.json ([qemu-icount], rc) and bulk bp files for funcshare.
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
BK=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/generalization
B=$1; L=$2; SZ=${3:-ref}
S=$BK/stage_$([ $SZ = ref ] && echo ref || echo train)/p4/$SZ/$B; W=$BK/runb/$B.$L.$SZ; mkdir -p $H/results/qbench
[ -s $H/results/qbench/$B.$L.$SZ.json ] && exit 0
rm -rf $W; mkdir -p $W; cp -a $S/. $W/; cd $W; export BPDIR=$W/bpd; mkdir -p $BPDIR
sed -e "s#^\./#$H/code/qw.sh ./#" run_$L.sh > go.sh
t0=$(date +%s); nice -n 15 sh go.sh; rc=$?; t1=$(date +%s)
ins=$(cat $BPDIR/bp.* | awk '$1=="I"{s+=$2}END{print s}')
cat $BPDIR/bp.* | awk '$1=="T"' > $BK/runb/$B.$L.$SZ.T 2>/dev/null
echo "{\"bench\":\"$B\",\"label\":\"$L\",\"size\":\"$SZ\",\"rc\":$rc,\"icount\":$ins,\"wall_s\":$((t1-t0)),\"source\":\"qemu-icount\"}" > $H/results/qbench/$B.$L.$SZ.json
cat $H/results/qbench/$B.$L.$SZ.json
rm -rf $W
