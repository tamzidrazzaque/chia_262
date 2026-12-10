#!/bin/bash
# gccpipe3.sh : 502.gcc_r bform pipeline, profile input = REF input ref32.c (-O5), first 60e9 instructions (bfprof limit).
# Why not TEST: the test input t1.c is a trivial file (17M instructions, gccpipe2) -> no usable profile. Train inputs (200.c,
# scilab.c, train01.c) are the MEASURED inputs and are never profiled. Then P/H/HP decisions -> builds -> SPEC train validation.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=502.gcc_r; s=gcc; cd $D
rd=$(ls -d $D/spec/out-mk_$s/benchspec/CPU/$b/run/run_base_test_mk_$s.0000); exe=$(ls $rd/*_base.mk_$s)
B=/tmp/claude-200366/-scratch-trazzaque/31af023b-5761-4394-876f-37fad2d60a90/scratchpad/p6-bulk/branch-form/gccref; mkdir -p $B
cp /home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/$b/data/refrate/input/ref32.c $B/
[ -f prof/$s.ref60 ] || MAP=$D/prof/$s.map code/prof.sh $exe $B $D/prof/$s.ref60 60000000000 ref32.c -O5 -o ref32.s
grep -q "insns=" prof/$s.ref60 || { echo "gcc ref profile failed" >> logs/gccpipe.log; exit 1; }
for P in P H HP; do python3 code/decide.py sites/$s.sites prof/$s.ref60 $P decs/${s}_$P.dec --feat feat/$s.feat --chain >> logs/gccpipe.log 2>&1; done
for P in P HP H; do code/mkuse.sh $b $P; done
