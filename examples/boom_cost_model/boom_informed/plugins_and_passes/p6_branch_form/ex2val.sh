#!/bin/bash
# ex2val.sh EXE [size=train]: exchange2 under QEMU-user with the bpstat inline icount plugin; s.txt must be byte-identical
# to the SPEC reference output (exchange2's SPEC compare is an exact file compare) [qemu-functional] + exact icount [qemu-icount].
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; exe=$1; sz=${2:-train}
Q=/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build; S=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/548.exchange2_r/data
B=/tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/branch-form
t=$(mktemp -d $B/ex2v.XXXX); cp $S/all/input/puzzles.txt $S/$sz/input/control $t/; cd $t
arg=$(cat control)
nice -n 15 $Q/qemu-riscv64 -plugin $Q/libbpstat.so,outfile=$t/bp.out,mode=inline $exe $arg > stdout.txt 2> stderr.txt; rc=$?
ok=$(cmp -s s.txt $S/$sz/output/s.txt && echo IDENTICAL || echo DIFFERENT)
echo "$(date +%F_%T) $exe $sz rc=$rc out=$ok $(grep '^I' bp.out | head -1) sha256=$(sha256sum $exe | cut -c1-64)" >> $D/logs/ex2val.txt
cd /; rm -rf $t
