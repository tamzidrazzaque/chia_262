#!/bin/bash
# chainref.sh NAME EXE "ARGS" MARKER MEVERY K W M SEED : new reference plan (profile+markers -> systematic matched plan
#   -> ckpt -> build plain + HPM) and enqueue its HPM-stub window sims.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; . $D/code/rvs/env.sh
NAME=$1; EXE=$2; ARGS=$3; MK=$4; ME=$5; K=$6; W=$7; M=$8; SEED=$9
R=$D/code/rvs/rvsample.py; H=$D/code/rvs/rvs_hpm.py; cd $D/jobs
python3 -c "
import json,os
json.dump(dict(name='$NAME',exe='$EXE',args='$ARGS'.split(),cwd=os.path.dirname('$EXE'),files=[]),open('$NAME.json','w'),indent=1)"
[ -f $NAME/profile.json ] || python3 $R profile $NAME.json --interval 100000000 --marker $MK --mevery $ME > $NAME.profile.log 2>&1
python3 $R plan $NAME.json --n $K --warm $W --len $M --seed $SEED > $NAME.plan.log 2>&1
python3 $R ckpt $NAME.json > $NAME.ckpt.log 2>&1
python3 $R build $NAME.json > $NAME.build.log 2>&1
python3 $H build $NAME.json > $NAME.hbuild.log 2>&1
for e in $NAME/elf-hpm/s*.elf; do s=$(basename $e .elf); $D/code/cqpush.sh -f "code/sim.sh $D/jobs/$e $D/jobs/$NAME/rtl-hpm/$s.log"; done
echo "chainref $NAME queued $(ls $NAME/elf-hpm | wc -l) windows"
