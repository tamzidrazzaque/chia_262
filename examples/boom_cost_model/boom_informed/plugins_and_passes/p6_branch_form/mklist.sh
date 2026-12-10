#!/bin/bash
# mklist.sh BENCH: feature table (bform mode=list) from a stock -O3 -g build -> feat/<s>.feat
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; s=${b#*.}; s=${s%_r}; L=ls_$s
rm -f $D/feat/$s.feat $D/feat/$s.feat.next
$D/code/spec_cfg.sh $L "-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=list -fplugin-arg-bform-out=$D/feat/$s.feat"
$D/code/spec_build.sh $L $b
