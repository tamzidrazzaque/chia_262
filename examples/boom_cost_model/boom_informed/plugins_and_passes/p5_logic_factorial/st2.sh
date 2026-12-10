#!/bin/bash
# st2.sh NAME FLAGS... : compile x264 pixel.c with the SPEC FDO profile (private copy, spec-private/x264inl) and report
# satd function sizes / sp-relative loads+stores [static-asm]. Prints no SPEC source.
cd /scratch/trazzaque/SLICE/boom-research/p5-logic-factorial/spec-private/x264inl
G=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc
O=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump
n=$1; shift; mkdir -p t2
nice -n 15 $G -std=c99 -march=rv64gc -mabi=lp64d -c -o x264_src/common/pixel.o -DSPEC -DNDEBUG -Ildecod_src/inc -Ix264_src -Ix264_src/extras -Ix264_src/common -DSPEC_AUTO_SUPPRESS_OPENMP -DSPEC_AUTO_BYTEORDER=0x12345678 -O3 -g -fno-strict-aliasing -DSPEC_LP64 "$@" x264_src/common/pixel.c 2> t2/$n.err || { echo FAIL $n; exit 1; }
cp x264_src/common/pixel.o t2/$n.o
for f in x264_pixel_satd_16x16 x264_pixel_satd_8x4; do
 $O -d --no-show-raw-insn --disassemble=$f t2/$n.o | grep -E '^ +[0-9a-f]+:' > t2/.f.$n
 printf "%-14s %-22s insns=%5d sp_ld=%5d sp_st=%5d calls=%d\n" $n $f $(wc -l < t2/.f.$n) $(grep -cE '\sl[dwhb]u?\s+[^,]+,[-0-9]+\(sp\)' t2/.f.$n) $(grep -cE '\ss[dwhb]\s+[^,]+,[-0-9]+\(sp\)' t2/.f.$n) $(grep -cE '\s(jal|call)\s' t2/.f.$n)
done
