#!/bin/bash
# rtlprep.sh BENCH POL : SPEC train validation of u_<s>_<POL> then queue the sampled-RTL chain (matched to the p3 stock plans)
D=/scratch/trazzaque/SLICE/boom-research/p6-branch-form; b=$1; pol=$2; s=${b#*.}; s=${s%_r}; L=u_${s}_$pol
$D/code/spec_val.sh $L $b train
grep -q "$L val train rc=0 .*Success" $D/logs/build_status.txt || { echo "train validation failed $L"; exit 1; }
rd=$D/spec/out-$L/benchspec/CPU/$b/run/run_base_train_$L.0000; exe=$(ls $rd/*_base.$L)
case $s in
  deepsjeng) J=dj_$pol; R=dj_ref; M=_Z14drawn_endgamesP7state_tiii; E=1000; I=0,5,10;;
  leela) J=leela_$pol; R=leela_ref; M=_ZN7Playout3runER9FastStateb; E=10; I=1,4,8;;
  exchange2) J=ex2s_$pol; R=ex2s_ref; M=update.6; E=1; I=0,1,7,9,12;;
esac
cd $D && code/chain.sh $J $exe $D/jobs/refs/$R.json $M $E $I
