#!/bin/bash
# Sampled-RTL chain v3 for exchange2 REF (puzzle 6): REFERENCE = A (its profile finished first), variants Slc then stock (stock profile still running).
# Work dirs under the bulk dir. Result: pooled ratios Slc/A and stock/A on matched windows [verilator-megaboom-rtl-sampled]; F2 ref gives A/stock 0.9542 for chaining.
# Restartable: every step skips if its product exists. Run: setsid nohup code/ref_sample_chain3.sh > bulk/chain3.log 2>&1 &
set -u
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
B=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/generalization
P5=/scratch/trazzaque/SLICE/boom-research/p5-sampling; P3=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling
export RVS_QEMU=$P3/qemu/qemu-9.2.4/build/qemu-riscv64 RVS_PLUGIN=$P5/code/qemu-plugin/librvckpt.so
export RVS_NM=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm
export RVS_SPIKE_BIN=$P3/spike/bin/spike RVS_LOCKDIR=$H/samp/locks
R="python3 $P5/code/rvsample.py"; cd $H/samp/jobs
ok() { python3 -c "import json,sys;d=json.load(open('$1'));sys.exit(0 if d.get('icount') else 1)" 2>/dev/null; }
wdir() { python3 -c "import json;print(json.load(open('$1.json'))['work'])"; }
ok $B/ex2ref_A/profile.json && ok $B/ex2ref_Slc/profile.json || { echo "A/Slc profile missing"; exit 3; }
[ -s $B/ex2ref_A/plan.json ] || $R matchplan ex2ref_A.json ex2ref_Slc.json --n 12 --warm 600000 --len 200000 --seed 11 --tick 50000 --interp > matchplan.log 2>&1
[ -s $B/ex2ref_Slc/plan.json ] || { echo "no Slc plan"; exit 4; }
for l in A Slc; do ( ls $B/ex2ref_$l/ckpt >/dev/null 2>&1 && [ -n "$(ls $B/ex2ref_$l/ckpt)" ] || nice -n 15 $R ckpt ex2ref_$l.json > ex2ref_$l.ckpt.log 2>&1 ) & done; wait
for l in A Slc; do $R build ex2ref_$l.json > ex2ref_$l.build.log 2>&1; done
for l in A Slc; do ( $R run ex2ref_$l.json --par 2 > ex2ref_$l.run.log 2>&1 ) & done
# stock: when its profile pass has finished (it started in samp/jobs/ex2ref_stock), match it to A's windows and run it too
while ! ok ex2ref_stock/profile/../profile.json 2>/dev/null; do ok $B/ex2ref_stock/profile.json && break; ok ex2ref_stock/profile.json && break; sleep 120; done
if [ -d ex2ref_stock ] && [ ! -d $B/ex2ref_stock ]; then mv ex2ref_stock $B/ex2ref_stock; python3 - <<P
import json;p='ex2ref_stock.json';j=json.load(open(p));j['work']='$B/ex2ref_stock';json.dump(j,open(p,'w'),indent=1)
P
fi
[ -s $B/ex2ref_stock/plan.json ] || $R matchto ex2ref_A.json ex2ref_stock.json > matchto_stock.log 2>&1
( ls $B/ex2ref_stock/ckpt >/dev/null 2>&1 && [ -n "$(ls $B/ex2ref_stock/ckpt)" ] || nice -n 15 $R ckpt ex2ref_stock.json > ex2ref_stock.ckpt.log 2>&1 )
$R build ex2ref_stock.json > ex2ref_stock.build.log 2>&1; $R run ex2ref_stock.json --par 2 > ex2ref_stock.run.log 2>&1
wait; echo DONE
