#!/bin/bash
# after_mri.sh: after p5_Smri16 builds, queue its train validation then x264 (0,6) and exchange2 brute (1,9) windows.
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; cd $D; L=p5_Smri16; R=$D/spec/out-$L/benchspec/CPU
until grep -q "$L build" logs/build_status.txt; do sleep 60; done
code/cqpush.sh -f "code/spec_val.sh $L '548.exchange2_r 525.x264_r' && code/cqpush.sh -f 'code/chain.sh x264_Smri16 $R/525.x264_r/run/run_base_train_$L.0000/x264_r_base.$L $D/jobs/refs/x264_ref.json x264_macroblock_analyse 1 0,6' 'code/chain.sh ex2s_Smri16 $R/548.exchange2_r/run/run_base_train_$L.0000/exchange2_r_base.$L $D/jobs/refs/ex2s_ref.json update.6 1 1,9'"
echo queued
