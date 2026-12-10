#!/bin/bash
# Restartable sampled-RTL chain v2 for exchange2 REF (puzzle 6). Work dirs live under the bulk dir (/tmp fs) because /scratch is nearly full.
# stock (reference) | A | Slc at matched program points. [verilator-megaboom-rtl-sampled] / [qemu-icount]. Read-only use of p5-sampling code.
set -u
H=/scratch/trazzaque/SLICE/boom-research/p8-generalization
B=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p8-bulk/generalization
P5=/scratch/trazzaque/SLICE/boom-research/p5-sampling; P3=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling
export RVS_QEMU=$P3/qemu/qemu-9.2.4/build/qemu-riscv64 RVS_PLUGIN=$P5/code/qemu-plugin/librvckpt.so
export RVS_NM=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm
export RVS_SPIKE_BIN=$P3/spike/bin/spike RVS_LOCKDIR=$H/samp/locks
R="python3 $P5/code/rvsample.py"; cd $H/samp/jobs
MARK=${MARK:-update.6}; MEVERY=${MEVERY:-100}
ok() { python3 -c "import json,sys;d=json.load(open('$1'));sys.exit(0 if d.get('icount') else 1)" 2>/dev/null; }
prof() { ok $1/profile.json || nice -n 15 $R profile $1.json --interval 1000000000 --marker $MARK --mevery $MEVERY > $1.profile.log 2>&1; }
for l in A Slc; do prof ex2ref_$l & done
# stock profile may still be running from chain v1 (its work dir is samp/jobs/ex2ref_stock until moved)
if [ -d ex2ref_stock ] && [ ! -d $B/ex2ref_stock ]; then
  while pgrep -f "rvsample.py profile ex2ref_stock" >/dev/null; do sleep 30; done
  ok ex2ref_stock/profile.json || { echo "stock profile failed"; exit 2; }
  mv ex2ref_stock $B/ex2ref_stock
  python3 - <<P
import json;p='ex2ref_stock.json';j=json.load(open(p));j['work']='$B/ex2ref_stock';json.dump(j,open(p,'w'),indent=1)
P
fi
wait
for l in stock A Slc; do ok $B/ex2ref_$l/profile.json || { echo "profile $l failed"; exit 3; }; done
[ -s $B/ex2ref_stock/plan.json ] || $R matchplan ex2ref_stock.json ex2ref_A.json --n 12 --warm 600000 --len 200000 --seed 11 --tick 50000 --interp > matchplan.log 2>&1
[ -s $B/ex2ref_Slc/plan.json ] || $R matchto ex2ref_stock.json ex2ref_Slc.json > matchto_slc.log 2>&1
for l in stock A Slc; do ( ls $B/ex2ref_$l/ckpt >/dev/null 2>&1 && [ -n "$(ls $B/ex2ref_$l/ckpt)" ] || nice -n 15 $R ckpt ex2ref_$l.json > ex2ref_$l.ckpt.log 2>&1 ) & done; wait
for l in stock A Slc; do $R build ex2ref_$l.json > ex2ref_$l.build.log 2>&1; done
for l in stock A Slc; do ( $R run ex2ref_$l.json --par 2 > ex2ref_$l.run.log 2>&1 ) & done; wait
echo DONE
