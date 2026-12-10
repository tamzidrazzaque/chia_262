#!/bin/bash
# chain.sh NAME EXE REFJSON MARKER MEVERY [IDS] [PROFILE_FROM]: (profile+markers | markers) -> matchto REF -> ckpt ->
#   build (plain + HPM stub) -> enqueue HPM-stub window sims (results in jobs/NAME/rtl-hpm). Runs inside the cq queue.
#   PROFILE_FROM = job name whose profile.json to reuse (same exe) -> only a markers pass.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; . $D/code/rvs/env.sh
NAME=$1; EXE=$2; REF=$3; MK=$4; ME=$5; IDS=${6:-}; PF=${7:-}
R=$D/code/rvs/rvsample.py; H=$D/code/rvs/rvs_hpm.py; cd $D/jobs
python3 -c "
import json,os
ref=json.load(open('$REF')); j=dict(name='$NAME',exe='$EXE',args=ref['args'],cwd=os.path.dirname('$EXE'),files=ref.get('files',[]))
json.dump(j,open('$NAME.json','w'),indent=1)"
MKS=$(echo $MK | tr ',' ' ')
if [ -n "$PF" ]; then mkdir -p $NAME; cp $PF/profile.json $NAME/; [ -f $NAME/markers/markers.txt ] || python3 $R markers $NAME.json --marker $MK --mevery $ME > $NAME.markers.log 2>&1
elif [ ! -f $NAME/profile.json ]; then python3 $R profile $NAME.json --interval 100000000 --marker $MK --mevery $ME > $NAME.profile.log 2>&1; fi
python3 $R matchto $REF $NAME.json > $NAME.matchto.log 2>&1 || { echo "matchto failed $NAME"; cat $NAME.matchto.log; exit 1; }
if [ -n "$IDS" ]; then python3 -c "
import json; p=json.load(open('$NAME/plan.json')); keep=set(int(x) for x in '$IDS'.split(','))
p['samples']=[s for s in p['samples'] if s['id'] in keep]; p['K']=len(p['samples']); json.dump(p,open('$NAME/plan.json','w'),indent=1)"; fi
python3 $R ckpt $NAME.json > $NAME.ckpt.log 2>&1
python3 $R build $NAME.json > $NAME.build.log 2>&1
python3 $H build $NAME.json > $NAME.hbuild.log 2>&1
for e in $NAME/elf-hpm/s*.elf; do s=$(basename $e .elf); $D/code/cqpush.sh -f "code/sim.sh $D/jobs/$e $D/jobs/$NAME/rtl-hpm/$s.log"; done
echo "chain $NAME queued $(ls $NAME/elf-hpm | wc -l) windows"
