#!/bin/bash
# relval.sh BENCH EXE : train run of EXE under QEMU-user in a fresh copy of the SPEC train inputs; every reference output file
# must be byte-identical (used for relinked layout-control binaries whose objects were already SPEC-validated) [qemu-functional]
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; exe=$(readlink -f $2)
S=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/$b/data; Q=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
B=/tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/branch-form
t=$(mktemp -d $B/rv.XXXX); cp -r $S/train/input/. $t/; [ -d $S/all/input ] && cp -r $S/all/input/. $t/; cd $t
case $b in
  505.mcf_r) nice -n 15 $Q $exe inp.in > inp.out 2> err.txt;;
  541.leela_r) nice -n 15 $Q $exe train.sgf > train.out 2> err.txt;;
  531.deepsjeng_r) nice -n 15 $Q $exe train.txt > train.out 2> err.txt;;
esac
r=OK; for f in $S/train/output/*; do cmp -s $f $(basename $f) || r="DIFF:$(basename $f)"; done
echo "$(date +%F_%T) $b $exe $r sha256=$(sha256sum $exe | cut -c1-64)" >> $D/logs/relval.txt
cd /; rm -rf $t
