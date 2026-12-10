#!/bin/bash
# screen.sh BENCH POL [EXTRA]: build variant (mkuse without train val), SPEC-validate on TEST under QEMU, then bfprof timing model on the
# test input (in-sample for the profile: SCREEN ONLY) -> results/screen/<s>_<pol>.prof
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; pol=$2; X=$3; s=${b#*.}; s=${s%_r}; L=u_${s}_$pol
if [[ $pol == x_* ]]; then F="$X"; else F="-fplugin=$D/code/bform/bform.so -fplugin-arg-bform-mode=use -fplugin-arg-bform-verbose=1 -fplugin-arg-bform-dec=$D/decs/${s}_$pol.dec $X"; fi
[ "$pol" = stock ] && F=""
if [ "$pol" = x_fdo ]; then $D/code/mkfdo.sh $b || exit 1; else $D/code/spec_cfg.sh $L "$F" && $D/code/spec_build.sh $L $b || exit 1; fi
grep -h "bform: total" $D/spec/out-$L/benchspec/CPU/$b/build/build_base_$L.0000/make.out $D/spec/out-$L/benchspec/CPU/$b/build/build_base_$L.0000/make.err 2>/dev/null | awk '{a[$3]+=substr($4,9); f[$3]+=substr($5,8)} END{for(k in a) printf "%s:%d/%d ", k, a[k], a[k]+f[k]; print ""}' > $D/results/screen/${s}_$pol.applied
$D/code/spec_val.sh $L $b test
cd /home/eecs/trazzaque/spec2017-research/install && . ./shrc >/dev/null
runcpu --config=$D/spec/configs/$L.cfg --output_root=$D/spec/out-$L --size=test --action=setup --nobuild $b > /dev/null 2>&1
rd=$(ls -d $D/spec/out-$L/benchspec/CPU/$b/run/run_base_test_$L.0000); exe=$(ls $rd/*_base.$L)
cd $D; mkdir -p results/screen
case $s in exchange2) A="0";; deepsjeng) A="test.txt";; leela) A="test.sgf";; mcf) A="inp.in";; xz) A="";; esac
if [ $s = xz ]; then
  for k in 4-1 1-1; do X2=$(grep "$k.out" $rd/speccmds.cmd | grep -o "cpu2006docs.tar.xz.*" | sed 's/ >.*//'); PERIOD=50000000 LEN=2000000 MAP=/dev/null code/prof.sh $exe $rd $D/results/screen/${s}_${pol}_$k.prof 10000000000 $X2; code/icount.sh $exe $rd $D/results/screen/${s}_${pol}_$k.cnt $X2; done
else PERIOD=50000000 LEN=2000000 MAP=/dev/null code/prof.sh $exe $rd $D/results/screen/${s}_$pol.prof 10000000000 $A; code/icount.sh $exe $rd $D/results/screen/${s}_$pol.cnt $A; fi
