#!/bin/bash
# chainxz.sh A_NAME A_EXE B_NAME B_EXE : xz train (cmd 1) matched plan for two binaries (matchplan on lzma_mf_bt4_find,
#   mevery 1000, K=6, W=1M, M=200k, seed 5, interp) -> ckpt/build/HPM build both -> enqueue HPM-stub sims.
set -u
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; . $D/code/rvs/env.sh
R=$D/code/rvs/rvsample.py; H=$D/code/rvs/rvs_hpm.py; cd $D/jobs
ARGS="input.combined.xz 40 a841f68f38572a49d86226b7ff5baeb31bd19dc637a922a972b2e6d1257a890f6a544ecab967c313e370478c74f760eb229d4eef8a8d2836d233d3e9dd1430bf 6356684 -1 8"
for nm in "$1:$2" "$3:$4"; do n=${nm%%:*}; e=${nm#*:}
  python3 -c "
import json,os
json.dump(dict(name='$n',exe='$e',args='$ARGS'.split(),cwd=os.path.dirname('$e'),files=[]),open('$n.json','w'),indent=1)"
  [ -f $n/profile.json ] || python3 $R profile $n.json --interval 100000000 --marker lzma_mf_bt4_find --mevery 1000 > $n.profile.log 2>&1
done
python3 $R matchplan $1.json $3.json --n 4 --warm 1000000 --len 200000 --seed 5 --interp > $1.matchplan.log 2>&1
for n in $1 $3; do python3 $R ckpt $n.json > $n.ckpt.log 2>&1; python3 $R build $n.json > $n.build.log 2>&1; python3 $H build $n.json > $n.hbuild.log 2>&1
  for e in $n/elf-hpm/s*.elf; do s=$(basename $e .elf); $D/code/cqpush.sh -f "code/sim.sh $D/jobs/$e $D/jobs/$n/rtl-hpm/$s.log"; done; done
echo chainxz done
