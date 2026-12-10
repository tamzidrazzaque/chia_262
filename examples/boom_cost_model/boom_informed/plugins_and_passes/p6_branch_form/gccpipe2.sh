#!/bin/bash
# gccpipe2: fix of gccpipe.sh (its arg grep dropped the command line, which starts with "-o"; the first profile ran gcc with NO input: 1 s, invalid -> invalid/gcc_noargs)
# gccpipe.sh : bform pipeline for 502.gcc_r (same steps as was done for deepsjeng/leela/mcf):
#  marked build (bform mode=disc, .text identical to stock) + feature list build -> test-input setup -> pc map ->
#  bfprof TAGE+timing profile on the TEST input (t1.c; train inputs 200.c/scilab.c/train01.c are never profiled)
#  -> decisions P (program only), H (hardware only), HP (both) -> builds -> SPEC train validation under QEMU.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=502.gcc_r; s=gcc; cd $D
[ -f sites/$s.sites ] || code/mkmark.sh $b
[ -f feat/$s.feat ] || code/mklist.sh $b
( cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null && runcpu --config=$D/spec/configs/mk_$s.cfg --output_root=$D/spec/out-mk_$s --size=test --action=setup --nobuild $b > /dev/null 2>&1 )
rd=$(ls -d $D/spec/out-mk_$s/benchspec/CPU/$b/run/run_base_test_mk_$s.0000); exe=$(ls $rd/*_base.mk_$s)
[ -f prof/$s.map ] || python3 code/pcmap.py $exe sites/$s.sites prof/$s.map >> logs/gccpipe.log 2>&1
A=$(grep -o "_base.mk_$s t1.c[^>]*" $rd/speccmds.cmd | head -1 | sed "s/_base.mk_$s //") ; [ -n "$A" ] || { echo "gcc args not found" >> logs/gccpipe.log; exit 1; }
echo "gcc test args: $A" >> logs/gccpipe.log
[ -f prof/$s.test2 ] || MAP=$D/prof/$s.map code/prof.sh $exe $rd $D/prof/$s.test2 0 $A
for P in P H HP; do python3 code/decide.py sites/$s.sites prof/$s.test2 $P decs/${s}_$P.dec --feat feat/$s.feat --chain >> logs/gccpipe.log 2>&1; done
for P in P HP H; do code/mkuse.sh $b $P; done
