#!/bin/bash
# p6chain.sh NAME EXE REFJOB MARKERS MEVERY TEMPLATE_RUNDIR : sampled-RTL timing of EXE at the program points of REFJOB
#   (p5-combined chain2.sh recipe, read-only reference). Jobs live in the bulk scratchpad (work/jobs symlink); QEMU passes
#   hold work/locks/qemu0 (1 at a time); Verilator sims go through the FIFO work/locks (nslots=2).
set -u
NAME=$1; EXE=$2; REF=$3; MK=$4; ME=$5; TPL=$6
P=/scratch/trazzaque/SLICE/boom-research/p6-trip-unroll
J=$P/work/jobs; L=$P/work/locks; cd $J
export RVS_NM=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm
export RVS_QEMU=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4/build/qemu-riscv64
export RVS_PLUGIN=$P/work/rvs/code/qemu-plugin/librvckpt.so RVS_LOCKDIR=$L
export RVS_SPIKE_BIN=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/spike/bin/spike
R=$P/work/rvs/code/rvsample.py
qlock() { while true; do exec 8>$L/qemu0; if flock -n 8; then return; fi; exec 8>&-; sleep 20; done; }
dfok() { while [ $(df --output=avail -BG /scratch | tail -1 | tr -dc 0-9) -lt 40 ]; do echo "$(date) /scratch < 40G, waiting" >> $P/logs/chains.txt; sleep 600; done; }
CWD=$P/private/rd/$NAME
if [ ! -d $CWD ]; then mkdir -p $CWD; for f in $TPL/*; do b=$(basename $f); case $b in *_base.*|*.cmd|*.err|*.out|*.stdout|control) ;; *) cp -r $f $CWD/;; esac; done; fi
python3 - <<PY
import json
ref=json.load(open('$REF.json')); j=dict(ref); j.pop('work',None)
j['name']='$NAME'; j['exe']='$EXE'; j['cwd']='$CWD'
json.dump(j,open('$NAME.json','w'),indent=1)
PY
dfok
if [ ! -f $NAME/profile.json ]; then qlock; nice -n 15 python3 $R profile $NAME.json --interval 100000000 --marker $MK --mevery $ME > $NAME.profile.log 2>&1; exec 8>&-; fi
python3 $R matchto $REF.json $NAME.json > $NAME.matchto.log 2>&1 || { echo matchto failed; exit 1; }
if [ ! -f $NAME/ckpt.done ]; then qlock; nice -n 15 python3 $R ckpt $NAME.json > $NAME.ckpt.log 2>&1 && touch $NAME/ckpt.done; exec 8>&-; fi
nice -n 15 python3 $R build $NAME.json > $NAME.build.log 2>&1
python3 $R run $NAME.json --par 12 ${IDS:+--ids $IDS} > $NAME.run.log 2>&1
# preserve the small results on /scratch (bulk dir may be cleared): plan, profile, rtl logs
mkdir -p $P/results/samp/$NAME; cp -r $NAME/plan.json $NAME/profile.json $NAME/rtl $P/results/samp/$NAME/ 2>/dev/null
echo "$(date +%F' '%T) chain $NAME done" >> $P/logs/chains.txt
