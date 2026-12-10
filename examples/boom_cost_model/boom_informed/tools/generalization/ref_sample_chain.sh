#!/bin/bash
# Restartable sampled-RTL chain for exchange2 REF (puzzle 6): stock (reference), A, Slc at matched program points.
# Uses p5-sampling code READ-ONLY; all state under p8-generalization/samp. [verilator-megaboom-rtl-sampled] / [qemu-icount]
set -u
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
P5=/scratch/trazzaque/SLICE/boom-research/p5-sampling
P3=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling
export RVS_QEMU=$P3/qemu/qemu-9.2.4/build/qemu-riscv64 RVS_PLUGIN=$P5/code/qemu-plugin/librvckpt.so
export RVS_NM=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm
export RVS_SPIKE_BIN=$P3/spike/bin/spike RVS_LOCKDIR=$H/samp/locks
R="python3 $P5/code/rvsample.py"; cd $H/samp/jobs
MARK=${MARK:-update.6}; MEVERY=${MEVERY:-100}
step() { [ -e "$2" ] && { echo "skip $1"; return; }; echo "[$(date +%T)] $1"; shift; "$@"; }
# 1 profile+markers (one functional pass per binary)
for l in stock A Slc; do
  ( [ -s ex2ref_$l/profile.json ] || nice -n 15 $R profile ex2ref_$l.json --interval 1000000000 --marker $MARK --mevery $MEVERY > ex2ref_$l.profile.log 2>&1 ) &
done; wait
[ -s ex2ref_stock/plan.json ] || $R matchplan ex2ref_stock.json ex2ref_A.json --n 12 --warm 600000 --len 200000 --seed 11 --tick 50000 --interp > matchplan.log 2>&1
[ -s ex2ref_Slc/plan.json ] || $R matchto ex2ref_stock.json ex2ref_Slc.json > matchto_slc.log 2>&1
for l in stock A Slc; do ( [ -d ex2ref_$l/ckpt ] && [ -n "$(ls ex2ref_$l/ckpt 2>/dev/null)" ] || nice -n 15 $R ckpt ex2ref_$l.json > ex2ref_$l.ckpt.log 2>&1 ) & done; wait
for l in stock A Slc; do $R build ex2ref_$l.json > ex2ref_$l.build.log 2>&1; done
for l in stock A Slc; do ( $R run ex2ref_$l.json --par 2 > ex2ref_$l.run.log 2>&1 ) & done; wait
echo DONE
