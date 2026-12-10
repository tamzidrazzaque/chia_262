#!/bin/bash
# prof.sh EXE RUNDIR OUT LIMIT args... : run EXE under QEMU + bfprof (scratch output files go to a temp copy)
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
exe=$1; rd=$2; out=$3; lim=$4; shift 4
t=$(mktemp -d /tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/branch-form/run.XXXX); cp -r $rd/. $t/; cd $t
SECONDS=0; nice -n 15 $Q -plugin $D/code/bfprof/libbfprof.so,outfile=$out,map=${MAP},limit=$lim,period=${PERIOD:-100000000},len=${LEN:-4000000} $exe "$@" > stdout.txt 2> stderr.txt; rc=$?; echo "$out rc=$rc ${SECONDS}s out_md5=$(cat stdout.txt *.out 2>/dev/null | md5sum | cut -c1-12) $(tail -1 $out)" >> $D/logs/prof.log
cd /; rm -rf $t
