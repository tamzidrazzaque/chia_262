#!/bin/bash
# rtljob.sh NAME EXE IDS [MARKER=update.6]: sampled-RTL job for one exchange2 binary, matched to the p3 stock plan (ex2s_ref).
#   profile+markers (QEMU, 1 core) -> matchto -> ckpt -> build plain+HPM-stub ELFs -> sims (ONE Verilator sim at a time, flock) -> results in jobs/NAME/rtl-hpm
#   Restartable: every step is skipped when its output exists. Labels: [verilator-megaboom-rtl-sampled]; N [qemu-icount].
set -u
D=/scratch/trazzaque/SLICE/boom-research/p10-ifconv; . $D/code/rvs/env.sh
MODE=${MODE:-all}; NAME=$1; EXE=$2; IDS=$3; MK=${4:-auto}; ME=1; REF=$D/jobs/refs/ex2s_ref.json
[ "$MK" = auto ] && MK=$($RVS_NM $EXE | awk '$3 ~ /^update\.[0-9]+$/ {print $3}' | head -1)
BULK=/tmp/claude-200366/-scratch-trazzaque/17a131c5-be9f-4f54-82d1-89cdef5a3d36/scratchpad/p10-bulk/ifconv
R=$D/code/rvs/rvsample.py; H=$D/code/rvs/rvs_hpm.py; cd $D/jobs
[ -e $D/jobs/$NAME ] || { mkdir -p $BULK/jobs/$NAME && ln -s $BULK/jobs/$NAME $D/jobs/$NAME; }
[ -f $NAME.json ] || python3 -c "
import json,os
ref=json.load(open('$REF')); j=dict(name='$NAME',exe='$EXE',args=ref['args'],cwd=os.path.dirname('$EXE'),files=ref.get('files',[]))
json.dump(j,open('$NAME.json','w'),indent=1)"
# the exe's cwd needs the puzzle file
[ -f $(dirname $EXE)/puzzles.txt ] || cp /home/eecs/trazzaque/spec2017-research/install/benchspec/CPU/548.exchange2_r/data/all/input/puzzles.txt $(dirname $EXE)/
[ -f $NAME/profile.json ] || $D/code/slot.sh $D/locks/qemu.lock ${NQ:-2} python3 $R profile $NAME.json --interval 100000000 --marker $MK --mevery $ME > $NAME.profile.log 2>&1
[ -f $NAME/profile.json ] || { echo "profile failed $NAME"; tail -5 $NAME.profile.log; exit 1; }
[ -f $NAME/plan.json ] || python3 $R matchto $REF $NAME.json > $NAME.matchto.log 2>&1 || { echo "matchto failed $NAME"; cat $NAME.matchto.log; exit 1; }
python3 - <<PY
import json; p=json.load(open('$NAME/plan.json')); keep=set(int(x) for x in '$IDS'.split(','))
if len(p['samples'])!=len(keep) or any(s['id'] not in keep for s in p['samples']):
    p['samples']=[s for s in p['samples'] if s['id'] in keep]; p['K']=len(p['samples']); json.dump(p,open('$NAME/plan.json','w'),indent=1)
PY
[ -d $NAME/ckpt ] || $D/code/slot.sh $D/locks/qemu.lock ${NQ:-2} python3 $R ckpt $NAME.json > $NAME.ckpt.log 2>&1
[ -d $NAME/elf ] || python3 $R build $NAME.json > $NAME.build.log 2>&1
[ -d $NAME/elf-hpm ] || python3 $H build $NAME.json > $NAME.hbuild.log 2>&1
mkdir -p $NAME/rtl-hpm
[ "$MODE" = prep ] && { echo "rtljob $NAME prepared $(date +%T)"; exit 0; }
for e in $NAME/elf-hpm/s*.elf; do s=$(basename $e .elf); L=$NAME/rtl-hpm/$s.log
  grep -q "RVS-END" $L 2>/dev/null && continue
  ( $D/code/slot.sh $D/locks/sim.lock ${NS:-5} bash -c "grep -q RVS-END $D/jobs/$L 2>/dev/null || $D/code/runsim.sh $D/jobs/$e $D/jobs/$L" ) &
done
wait
echo "rtljob $NAME done $(date +%T)"
