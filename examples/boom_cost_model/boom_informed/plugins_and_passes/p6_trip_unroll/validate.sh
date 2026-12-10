#!/bin/bash
# validate.sh NAME BENCH : SPEC specdiff of the train outputs produced by the chain's QEMU profile pass (job NAME). [qemu-functional]
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll; I=/home/eecs/trazzaque/spec2017-research/install
N=$1; B=$2; O=$I/benchspec/CPU/$B/data/train/output; J=$P/work/jobs/$N; CWD=$P/private/rd/$N
case $B in
  548*) A="$O/s.txt $CWD/s.txt"; X="";;
  541*) A="$O/train.out $J/profile.stdout"; X="";;
  531*) A="$O/train.out $J/profile.stdout"; X="--obiwan";;
  523*) A="$O/train-allbooks.out $J/profile.stdout"; X="";;
esac
r=$(env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && specperl $I/bin/harness/specdiff -m -l 10 $X $A" 2>&1)
echo "$r" | grep -q 'specdiff run completed' && v=PASS || v=FAIL
echo "$(date +%F' '%T) $N $B $v" | tee -a $P/results/validation.txt
