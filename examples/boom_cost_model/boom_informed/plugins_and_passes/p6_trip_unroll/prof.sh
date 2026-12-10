#!/bin/bash
# prof.sh BENCH SIZE VARIANT [plugin]: run the P6_MODE=prof binary under p6prof; profile -> private/prof/BENCH.SIZE.json
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll; I=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU
B=$1; S=$2; s=${B#*.}; Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
E=$P/private/build/$B/prof/$s.prof; L=$P/private/prof/$s.loops
[ -f $L ] || python3 $P/code/mkloops.py $E $L
D=$P/private/rd/prof_$B.$S; mkdir -p $D; cp -rn $I/$B/data/all/input/. $D/ 2>/dev/null; cp -rn $I/$B/data/$S/input/. $D/ 2>/dev/null; cd $D
case $B.$S in
 548*test) A=0;; 548*train) A=1;; 541*test) A=test.sgf;; 541*train) A=train.sgf;; 531*test) A=test.txt;; 531*train) A=train.txt;;
 523*test) A="-v test.xml xalanc.xsl";; 523*refrate) A="-v t5.xml xalanc.xsl";; 523*train) A="-v allbooks.xml xalanc.xsl";;
 525*) A="$X264ARGS"; ln -sf $X264YUV BuckBunny.yuv;;
esac
t0=$(date +%s)
nice -n 15 $Q -plugin $P/code/plugin/libp6prof.so,out=$P/private/prof/$s.$S,loops=$L${LIMIT:+,limit=$LIMIT} $E $A > out.txt 2> err.txt
echo "$B $S rc=$? $(( $(date +%s)-t0 ))s" >> $P/private/prof/status.txt
mv $P/private/prof/$s.$S.[0-9]* $P/private/prof/$s.$S.json
