#!/bin/bash
# screenpre.sh BENCH LABEL POLNAME: model screen of an already-built label (test input), results/screen/<s>_<POLNAME>.{prof,cnt}
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; L=$2; pol=$3; s=${b#*.}; s=${s%_r}
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null; runcpu --config=$D/spec/configs/$L.cfg --output_root=$D/spec/out-$L --size=test --action=setup --nobuild $b > /dev/null 2>&1; cd $D
rd=$(ls -d $D/spec/out-$L/benchspec/CPU/$b/run/run_base_test_$L.0000); exe=$(ls $rd/*_base.$L)
case $s in exchange2) A="0";; deepsjeng) A="test.txt";; leela) A="test.sgf";; mcf) A="inp.in";; esac
PERIOD=50000000 LEN=2000000 MAP=/dev/null code/prof.sh $exe $rd $D/results/screen/${s}_$pol.prof 10000000000 $A; code/icount.sh $exe $rd $D/results/screen/${s}_$pol.cnt $A
