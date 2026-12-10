#!/bin/bash
# after_builds.sh: once p5_Sren / p5_Sbp validate, queue their safety-window chains (leela 1,4; dj 0,5; x264 0,6).
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; cd $D
for L in p5_Sren p5_Sbp; do
  until grep -q "$L val" logs/build_status.txt; do sleep 60; done
  grep "$L val" logs/build_status.txt | grep -q "Success: 1x525.x264_r 1x531.deepsjeng_r 1x541.leela_r" || { echo "$L validation problem"; continue; }
  R=$D/spec/out-$L/benchspec/CPU; n=${L#p5_}
  code/cqpush.sh -f "code/chain.sh leela_$n $R/541.leela_r/run/run_base_train_$L.0000/leela_r_base.$L $D/jobs/refs/leela_ref.json _ZN7Playout3runER9FastStateb 10 1,4" \
    "code/chain.sh dj_$n $R/531.deepsjeng_r/run/run_base_train_$L.0000/deepsjeng_r_base.$L $D/jobs/refs/dj_ref.json _Z14drawn_endgamesP7state_tiii 1000 0,5" \
    "code/chain.sh x264_$n $R/525.x264_r/run/run_base_train_$L.0000/x264_r_base.$L $D/jobs/refs/x264_ref.json x264_macroblock_analyse 1 0,6"
  echo "$L queued"
done
