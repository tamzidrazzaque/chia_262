#!/bin/bash
# val_exe.sh BENCH EXE : full SPEC train run of EXE under QEMU in a private run dir + specdiff; appends to results/validation.txt
# [qemu-functional] + whole-run instruction count is not collected here.
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll; I=/home/eecs/trazzaque/spec2017-research/install
B=$1; E=$(readlink -f $2); Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
D=$P/private/val/$(basename $E); rm -rf $D; mkdir -p $D; cp -r $I/benchspec/CPU/$B/data/all/input/. $D/ 2>/dev/null; cp -r $I/benchspec/CPU/$B/data/train/input/. $D/; cd $D
O=$I/benchspec/CPU/$B/data/train/output; X=""
case $B in
  548*) nice -n 15 $Q $E 1 > exchange2.txt 2>&1; A="$O/s.txt s.txt";;
  541*) nice -n 15 $Q $E train.sgf > train.out 2>&1; A="$O/train.out train.out";;
  531*) nice -n 15 $Q $E train.txt > train.out 2>&1; A="$O/train.out train.out"; X=--obiwan;;
  505*) nice -n 15 $Q $E inp.in > inp.out 2>&1; A="$O/inp.out inp.out"; X=;;
  525*) # x264: encode the train clip and require a bit-identical bitstream + dumped frames vs the SPEC-validated stock train run
        ln -sf $P/private/rd/x264_both/BuckBunny.yuv .; nice -n 15 $Q $E --dumpyuv 50 --frames 142 -o BuckBunny_New.264 BuckBunny.yuv 1280x720 > x.out 2>&1
        R=$P/private/rd/x264_both; ok=1; for f in BuckBunny_New.264 frame_50.yuv frame_100.yuv frame_141.yuv; do cmp -s $f $R/$f || ok=0; done
        [ $ok = 1 ] && v=PASS || v=FAIL; echo "$(date +%F' '%T) $(basename $E) $B $v (bit-identical vs x264_both train outputs) sha256=$(sha256sum $E | cut -c1-16)" | tee -a $P/results/validation.txt; rm -f *.yuv; exit;;
esac
r=$(env -i HOME=$HOME PATH=/usr/bin:/bin bash -c "cd $I && . ./shrc && cd $D && specperl $I/bin/harness/specdiff -m -l 10 $X $A" 2>&1)
echo "$r" | grep -q 'specdiff run completed' && v=PASS || v=FAIL
echo "$(date +%F' '%T) $(basename $E) $B $v sha256=$(sha256sum $E | cut -c1-16)" | tee -a $P/results/validation.txt
