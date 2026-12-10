#!/bin/bash
# fdo_build.sh BENCH : closest existing GCC mechanism = F** + GCC FDO (-fprofile-generate on the SPEC TEST input, -fprofile-use),
# replaying the reference build's compile lines in a private copy of the source farm. Output private/build/BENCH/fdo/<exe>.gccfdo
set -eu
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll; B=$1; s=${B#*.}
I=/home/eecs/trazzaque/spec2017-research/install/benchspec/CPU
Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
W=$P/private/fdo/$B; rm -rf $W; mkdir -p $W; cp -rL $P/private/farm/$B/. $W/src/
REF=/scratch/trazzaque/SLICE/boom-research/p5-combined/private/spec-out/pFss/benchspec/CPU/$B/build/build_base_pFss.0000
MK=$REF/make.out; [ $B = 525.x264_r ] && MK=$REF/make.x264_r.out
grep "^/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/bin/" $MK | sed "s#/scratch/trazzaque/SLICE/boom-research/p3-combine-anish/compilers/F/bin/#$P/compilers/Ptu/bin/#; s# -g # #" > $W/cmds.txt
run() { # FLAGS
  cd $W/src
  grep -- ' -c ' $W/cmds.txt | sed "s#\$# $1#" | xargs -P 1 -I{} -d '\n' nice -n 15 bash -c '{}'
  grep -v -- ' -c ' $W/cmds.txt | sed "s#\$# $1#" | bash
}
env -u P6_MODE true
run "-fprofile-generate -fprofile-update=single"
EXE=$(grep -v -- ' -c ' $W/cmds.txt | grep -o -- '-o [^ ]*' | tail -1 | cut -c4-)
mkdir -p $W/train; cp -r $I/$B/data/all/input/. $W/train/ 2>/dev/null || true; cp -r $I/$B/data/test/input/. $W/train/
cd $W/train
case $B in
 548*) A=0;; 541*) A=test.sgf;; 531*) A=test.txt;; 523*) A="-v test.xml xalanc.xsl";;
 525*) ln -sf /tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/trip-unroll/x264test/BuckBunny.yuv .; A="--dumpyuv 50 --frames 156 -o BuckBunny_New.264 BuckBunny.yuv 1280x720";;
esac
nice -n 15 $Q $W/src/$EXE $A > out.txt 2>&1
ls $W/src | head -0; find $W/src -name '*.gcda' | wc -l
cd $W/src; find . -name '*.o' -delete; rm -f $EXE
run "-fprofile-use -fprofile-correction -Wno-missing-profile -fopt-info-loop-optimized" 2> $W/optinfo.txt
mkdir -p $P/private/build/$B/gccfdo; cp $W/src/$EXE $P/private/build/$B/gccfdo/$(basename $EXE).gccfdo
echo built $P/private/build/$B/gccfdo/$(basename $EXE).gccfdo
