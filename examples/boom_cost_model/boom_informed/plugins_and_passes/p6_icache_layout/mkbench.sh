#!/bin/bash
# mkbench.sh BENCH TAG : for a p6fs (-ffunction-sections) build: TEST-input rvfront profile (prof=1) -> hwplace profile -> secs ->
# layouts def/hot/c3/rand1/rand2/static + shift controls (c3, hot at +1424 B) -> relink -> TEST-input model run of each.
# Profile = TEST input; evaluation = TRAIN (no leakage). [model] Paths only, no SPEC material.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p6-icache-layout; H=$D/code/layout/hwplace.py
B=$1; T=$2; BD=$(ls -d $D/private/spec-out/p6fs/benchspec/CPU/$B/build/build_base_p6fs.0000); EX=$(ls $D/private/spec-out/p6fs/benchspec/CPU/$B/exe/*)
N=$(grep -oE -- '-o [^ ]+ *$' $BD/make.out 2>/dev/null | tail -1 | awk '{print $2}'); [ -z "$N" ] && N=$(basename ${EX%_base.p6fs})
O=$D/private/$T; mkdir -p $O $D/results/front_test
echo "$(date) $B exe-name $N"
cp $EX $O/fs_def
$D/code/frontb.sh $B test $O/fs_def $D/results/front_test/${T}_prof prof=1
nice -n 15 python3 $H profile $O/fs_def $D/results/front_test/${T}_prof.prof $D/results/prof_${T}_test.json
nice -n 15 python3 $H secs $BD $N $D/private/ord/secs_$T.json
mk() { n=$1; s=$2; shift 2; nice -n 15 python3 $H order $D/results/prof_${T}_test.json $s $O/$n.ord --secs $D/private/ord/secs_$T.json "$@" | tee $O/$n.orderlog
  np=$(sed -n 's/.*pads \([0-9]*\).*/\1/p' $O/$n.orderlog)
  if [ "$np" -gt 0 ]; then python3 $H padobj $np $O/$n.pad.o; nice -n 15 python3 $H link $BD $N $O/$n.ord $O/$n --pad-obj $O/$n.pad.o
  else nice -n 15 python3 $H link $BD $N $O/$n.ord $O/$n; fi; sha256sum $O/$n; }
mk hot hot; mk c3 c3; mk rand1 rand --seed 1; mk rand2 rand --seed 2; mk static static; mk c3_sh1424 c3 --shift 1424; mk hot_sh1424 hot --shift 1424
for n in fs_def hot c3 rand1 rand2 static c3_sh1424 hot_sh1424; do $D/code/frontb.sh $B test $O/$n $D/results/front_test/${T}_$n; done
python3 $D/code/summ.py $D/results/front_test/${T}_*[^f] 
echo "$(date) done $B"
