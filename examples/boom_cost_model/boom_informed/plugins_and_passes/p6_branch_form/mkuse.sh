#!/bin/bash
# mkuse.sh BENCH POL [EXTRAFLAGS]: build stock -O3 (+ bform mode=use with decs/<s>_<POL>.dec unless POL starts with x_) and validate train under QEMU
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; pol=$2; X=$3; s=${b#*.}; s=${s%_r}; L=u_${s}_$pol
if [[ $pol == x_* ]]; then F="$X"; else F="-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=use -fplugin-arg-bform-dec=$D/decs/${s}_$pol.dec $X"; fi
$D/code/spec_cfg.sh $L "$F" && $D/code/spec_build.sh $L $b && $D/code/spec_val.sh $L $b train
