#!/bin/bash
# qrun.sh LABEL SIZE(train|ref): QEMU-user run of exchange2 candidate with the bpstat inline instruction counter,
# then SPEC specdiff against the official output. Output: results/qrun/LABEL.SIZE.json  ([qemu-icount] + [qemu-functional])
set -u
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build
SPEC=/home/eecs/trazzaque/spec2017-research/install
LAB=$1; SZ=$2
EXE=$H/private/exe/$LAB/exchange2_r
case $SZ in train) D=train; ARG=1;; ref) D=refrate; ARG=6;; esac
W=$H/private/run/$LAB.$SZ; mkdir -p $W $H/results/qrun; cd $W
cp $SPEC/benchspec/CPU/548.exchange2_r/data/all/input/puzzles.txt .
cp $EXE ./exchange2_r
t0=$(date +%s)
nice -n 15 bash -c "ulimit -s 8192; OMP_NUM_THREADS=1 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=$W/bp,mode=inline ./exchange2_r $ARG > exchange2.txt 2> exchange2.err"; rc=$?
t1=$(date +%s)
ins=$(awk '$1=="I"{s+=$2}END{print s}' bp)
cmp=$(cd $SPEC && . ./shrc >/dev/null 2>&1; cd $W; $SPEC/bin/specperl $SPEC/bin/harness/specdiff -m -l 10 $SPEC/benchspec/CPU/548.exchange2_r/data/$D/output/s.txt s.txt > s.txt.cmp 2>&1 && echo PASS || echo FAIL)
sha=$(sha256sum exchange2_r | cut -d' ' -f1)
echo "{\"label\":\"$LAB\",\"size\":\"$SZ\",\"rc\":$rc,\"icount\":${ins:-0},\"specdiff\":\"$cmp\",\"wall_s\":$((t1-t0)),\"sha256\":\"$sha\",\"source\":\"qemu-icount+qemu-functional\"}" > $H/results/qrun/$LAB.$SZ.json
cat $H/results/qrun/$LAB.$SZ.json
