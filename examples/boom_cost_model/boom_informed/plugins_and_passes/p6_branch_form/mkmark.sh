#!/bin/bash
# mkmark.sh BENCH: discriminator-marked build (stock -O3 -g + bform mode=disc; code identical to stock), private SPEC build dir
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; s=${b#*.}; s=${s%_r}; L=mk_$s
rm -f $D/sites/$s.sites $D/sites/$s.sites.next
$D/code/spec_cfg.sh $L "-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=disc -fplugin-arg-bform-out=$D/sites/$s.sites"
$D/code/spec_build.sh $L $b
